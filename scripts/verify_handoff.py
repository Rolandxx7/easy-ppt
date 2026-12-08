#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verify_handoff.py - verify a deck rendered by a native presentation tool
against outline.md, using python-pptx to read the actual .pptx.

Use after native generation. It compares the ordered visible text stream on each
slide with the approved manuscript and reports extra, missing, reordered, or changed
copy. Coverage percentage alone is not an equality check. It does not check visuals.

Usage:
  python verify_handoff.py 演示标题.pptx --outline outline.md
"""

import argparse
import os
import re
import sys

from pptx import Presentation

if sys.stdout.encoding and sys.stdout.encoding.lower().replace("-", "") != "utf8":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

_NOTE_PREFIX = re.compile(
    r"^(主标题|副标题|主文字|辅助文字|汇报人/日期|条目\d+|数据|图注|要点|标题|文字)：")


def normalize(text):
    text = re.sub(r"<br\s*/?>", "", text or "")
    text = text.replace("**", "").replace("`", "").replace("*", "")
    text = text.translate(str.maketrans("", "", "•▪◦‣∙"))
    text = re.sub(r"\s+", "", text)
    return text.translate(str.maketrans({
        "，": ",", "。": ".", "；": ";", "：": ":", "（": "(", "）": ")",
        "“": "\"", "”": "\"", "‘": "'", "’": "'", "、": ",",
    }))


def outline_items(path):
    with open(path, "r", encoding="utf-8") as f:
        content = f.read()
    chunks = re.split(r"^##\s+P(\d+)[^\n]*$", content, flags=re.M)
    result = {}
    for i in range(1, len(chunks), 2):
        page = int(chunks[i])
        items = []
        lines = chunks[i + 1].splitlines()
        if any(line.strip().startswith(("标题：", "导语：", "正文：")) for line in lines):
            field = None
            body_lines = []
            for raw in lines:
                line = raw.strip()
                if line.startswith("标题："):
                    value = line[len("标题："):].strip()
                    if value:
                        items.append(normalize(value))
                    field = None
                elif line.startswith("导语："):
                    value = line[len("导语："):].strip()
                    if value:
                        items.append(normalize(value))
                    field = None
                elif line.startswith("正文："):
                    field = "body"
                    value = line[len("正文："):].strip()
                    if value:
                        body_lines.append(value)
                elif field == "body" and line and line != "---":
                    body_lines.append(line)
            for body in body_lines:
                body = re.sub(r"^(?:[-*+]\s+|\d+[.)]\s+)", "", body).strip()
                if body.startswith("<") and body.endswith(">"):
                    continue
                if body.startswith("|"):
                    cells = [c.strip() for c in body.strip("|").split("|")]
                    items.extend(normalize(c) for c in cells if c and not set(c) <= set("-: "))
                else:
                    norm = normalize(body)
                    if norm:
                        items.append(norm)
            result[page] = items
            continue
        if lines:
            title = re.sub(r"\s*←\s*(?:结构|版式)：.*$", "", lines[0].strip())
            if title:
                items.append(normalize(title))
        for line in lines:
            line = line.strip()
            if not line.startswith("- "):
                continue
            body = line[2:].strip()
            if body.startswith(("备注", "讲者", "结构", "版式")):
                continue
            if "结构：" in body or "版式：" in body:
                body = re.sub(r"←\s*(?:结构|版式)：.*$", "", body).strip()
            if body.startswith("表格（列："):
                body = re.sub(r"^表格（列：(.*?)）[：:]?$", r"\1", body)
            if body.startswith("<") and body.endswith(">"):
                continue
            body = _NOTE_PREFIX.sub("", body)
            if body.startswith("|"):
                cells = [c.strip() for c in body.strip("|").split("|")]
                items.extend(normalize(c) for c in cells if c and not set(c) <= set("-: "))
            else:
                norm = normalize(body)
                if norm:
                    items.append(norm)
        result[page] = items
    return result


def slide_texts(path):
    prs = Presentation(path)
    pages = []
    limitations = []
    chart_pages = set()
    inventories = []

    def collect_shape(shape, parts, page_no, inventory):
        # Group shapes contain child shapes which are otherwise missed by the
        # top-level slide.shapes iterator.
        if getattr(shape, "shape_type", None) == 6 and hasattr(shape, "shapes"):
            inventory["groups"] += 1
            for child in shape.shapes:
                collect_shape(child, parts, page_no, inventory)
            return
        if getattr(shape, "has_text_frame", False):
            if shape.text_frame.text.strip():
                inventory["text_boxes"] += 1
            parts.append(shape.text_frame.text)
        if getattr(shape, "has_table", False):
            inventory["tables"] += 1
            for row in shape.table.rows:
                for cell in row.cells:
                    parts.append(cell.text)
        if getattr(shape, "has_chart", False):
            inventory["charts"] += 1
            chart_pages.add(page_no)
            limitations.append(
                "P%d 含原生图表；图表中的可见数据标签需结合渲染图人工核对" % page_no
            )
            try:
                chart = shape.chart
                if chart.has_title:
                    parts.append(chart.chart_title.text_frame.text)
                for axis_name in ("category_axis", "value_axis"):
                    axis = getattr(chart, axis_name, None)
                    if axis is not None and getattr(axis, "has_title", False):
                        parts.append(axis.axis_title.text_frame.text)
                for series in chart.series:
                    if series.name:
                        parts.append(str(series.name))
            except Exception as exc:
                limitations.append("P%d 图表文字无法自动提取：%s" % (page_no, exc))
        if getattr(shape, "shape_type", None) == 13:
            inventory["pictures"] += 1
    for slide in prs.slides:
        parts = []
        page_no = len(pages) + 1
        inventory = {"text_boxes": 0, "tables": 0, "charts": 0, "pictures": 0, "groups": 0}
        for shape in slide.shapes:
            collect_shape(shape, parts, page_no, inventory)
        pages.append(normalize("".join(parts)))
        inventories.append(inventory)
    return pages, limitations, chart_pages, inventories


def compare_stream(expected, actual):
    if expected == actual:
        return "内容顺序与文稿完全一致"
    if expected and expected in actual:
        return "PPT 含文稿之外的可见文字"
    if actual and actual in expected:
        return "PPT 缺少文稿中的可见文字"
    expected_numbers = re.findall(r"\d+(?:\.\d+)?%?", expected)
    actual_numbers = re.findall(r"\d+(?:\.\d+)?%?", actual)
    if expected_numbers != actual_numbers:
        return "数字或数值顺序不一致：文稿 %s；PPT %s" % (expected_numbers, actual_numbers)
    return "文字存在缺失、新增、重复、改写或顺序差异"


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("pptx", help="final PPTX, from native or local generation")
    ap.add_argument("--outline", required=True, help="outline.md (content source of truth)")
    ap.add_argument("--acknowledge-visual-review", action="store_true",
                    help="acknowledge chart-text limitations after inspecting rendered PPTX pages")
    args = ap.parse_args()

    if not os.path.isfile(args.pptx):
        print("ERROR: pptx not found: %s" % args.pptx, file=sys.stderr)
        return 2
    if not os.path.isfile(args.outline):
        print("ERROR: outline not found: %s" % args.outline, file=sys.stderr)
        return 2

    wanted = outline_items(args.outline)
    try:
        pages, limitations, chart_pages, inventories = slide_texts(args.pptx)
    except Exception as exc:
        print("ERROR: cannot read pptx: %s" % exc, file=sys.stderr)
        return 2

    problems = []
    if len(pages) != len(wanted):
        problems.append("页数不一致：outline %d 页，pptx %d 页" % (len(wanted), len(pages)))

    total = hit = 0
    for page, phrases in sorted(wanted.items()):
        if page in chart_pages:
            print("P%d: UNVERIFIED — native chart page; visually compare all page copy and labels" % page)
            continue
        found = 0
        screen = pages[page - 1] if page <= len(pages) else ""
        for phrase in phrases:
            total += 1
            if phrase and phrase in screen:
                found += 1
                hit += 1
            elif phrase:
                problems.append("P%d 文案未逐字呈现：%s" % (page, phrase[:50]))
        expected = normalize("".join(phrases))
        if expected != screen:
            problems.append("P%d %s" % (page, compare_stream(expected, screen)))
        print("P%d: %d/%d phrases" % (page, found, len(phrases)))
    for page, inventory in enumerate(inventories, 1):
        print("P%d editable objects: text=%d tables=%d charts=%d pictures=%d groups=%d" % (
            page, inventory["text_boxes"], inventory["tables"], inventory["charts"],
            inventory["pictures"], inventory["groups"]))
        if inventory["pictures"] and not (inventory["text_boxes"] or inventory["tables"] or inventory["charts"]):
            problems.append("P%d 只有图片对象；请确认该页不是被扁平化的整页截图" % page)

    coverage = 100.0 * hit / total if total else 100.0
    print("Slides: %d | outline: %d" % (len(pages), len(wanted)))
    coverage_label = "%.1f%%" % coverage if total else "n/a"
    print("Phrase coverage on text-extractable pages: %s (coverage is not an equality check)" % coverage_label)
    print("Exact ordered text: %s" % (
        "unverified" if limitations and not problems else "yes" if not problems else "no"))
    for problem in problems:
        print("DIFF:", problem)
    for limitation in limitations:
        print("UNVERIFIED:", limitation)
    if problems:
        print("RESULT: FAILED — %d text/page issue(s)" % len(problems))
    elif limitations and not args.acknowledge_visual_review:
        print("RESULT: INCOMPLETE — render the PPTX, inspect listed items, then rerun with --acknowledge-visual-review")
    else:
        print("RESULT: TEXT CHECK PASSED%s" % (
            "; visual limitations acknowledged after inspection" if limitations else ""))
    return 2 if problems or (limitations and not args.acknowledge_visual_review) else 0


if __name__ == "__main__":
    sys.exit(main())

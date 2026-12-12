#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verify_handoff.py - verify a deck rendered by a native presentation tool
against planned on-screen copy, using python-pptx to read the actual .pptx.

Use after native generation. It compares the ordered visible text stream on each
slide with render-plan.json (or legacy verbatim outline) and reports extra, missing, reordered, or changed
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

from content_contract import normalize, outline_items
from render_plan import load_plan, check_review
from validate_layout import check_deck
from visual_contract import check_graphics
from style_anchor import check_style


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
        return "内容顺序与文字契约一致"
    if expected and expected in actual:
        return "PPT 含文字契约之外的可见文字"
    if actual and actual in expected:
        return "PPT 缺少文字契约中的可见文字"
    expected_numbers = re.findall(r"\d+(?:\.\d+)?%?", expected)
    actual_numbers = re.findall(r"\d+(?:\.\d+)?%?", actual)
    if expected_numbers != actual_numbers:
        return "数字或数值顺序不一致：文稿 %s；PPT %s" % (expected_numbers, actual_numbers)
    return "文字存在缺失、新增、重复、改写或顺序差异"


def main():
    if '--deck' in sys.argv or '--contract' in sys.argv:
        from check_deck import main as native_main
        return native_main(sys.argv[1:])
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("pptx", help="final PPTX, from native or local generation")
    ap.add_argument("--outline", required=True, help="outline.md (content source of truth)")
    ap.add_argument("--acknowledge-visual-review", action="store_true",
                    help="acknowledge chart-text limitations after inspecting rendered PPTX pages")
    ap.add_argument("--plan", help="model-authored render-plan.json: expected on-screen copy")
    ap.add_argument("--style", help="confirmed style.md; required with --plan")
    ap.add_argument("--review", help="content-review.json recorded after inspecting actual PPTX renders")
    ap.add_argument("--layout", help="style-derived layout.json; required with --plan")
    ap.add_argument("--layout-report", help="save actual PPTX geometry measurements as JSON")
    ap.add_argument("--anchor", help="independent style-anchor.json frozen from the selected visual")
    ap.add_argument("--realization", help="style-realization.json for the checked editable pilot and reusable implementation")
    args = ap.parse_args()
    if args.layout and not (args.plan and args.style):
        ap.error("--layout requires --plan and --style")
    if args.review and not args.plan:
        ap.error("--review requires --plan")

    if not os.path.isfile(args.pptx):
        print("ERROR: pptx not found: %s" % args.pptx, file=sys.stderr)
        return 2
    if not os.path.isfile(args.outline):
        print("ERROR: outline not found: %s" % args.outline, file=sys.stderr)
        return 2

    plan_issues = []
    try:
        if args.plan:
            if not args.style:
                raise ValueError("--plan requires --style")
            wanted, plan_issues = load_plan(args.plan, args.outline, args.style)
            plan_issues.extend(check_review(args.review, args.plan, args.pptx, args.outline))
            print("Text contract: render-plan; semantic review is recorded model judgment, not automated proof")
        else:
            wanted = outline_items(args.outline)
            print("Text contract: legacy verbatim outline; use --plan for style-based expression")
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
        print("ERROR:", exc)
        return 2
    try:
        pages, limitations, chart_pages, inventories = slide_texts(args.pptx)
    except Exception as exc:
        print("ERROR: cannot read pptx: %s" % exc, file=sys.stderr)
        return 2

    problems = list(plan_issues)
    if args.plan:
        try:
            style_issues = check_style(args.anchor, args.realization, args.style, args.pptx, args.review)
            problems.extend(style_issues)
            print("Original selected sample: %s; aesthetic judgment still requires rendered comparison" % ('FAILED' if style_issues else 'CHECKED'))
        except Exception as exc:
            problems.append("原确认样板无法验证：" + str(exc))
        try:
            graphic_issues = check_graphics(args.pptx, args.plan)
            problems.extend(graphic_issues)
            print("Actual graphic objects/spatial encodings: %s; semantic reading still requires rendered review" % ('FAILED' if graphic_issues else 'CHECKED'))
        except Exception as exc:
            problems.append("主图实物无法验证：" + str(exc))
        if not args.layout:
            problems.append("缺少逐页布局规范（--layout）；尚未检查主体位置、尺度和间距")
        else:
            try:
                report = check_deck(args.pptx, args.layout, args.plan, args.style)
                problems.extend(report['issues'])
                if args.layout_report:
                    import json
                    from pathlib import Path
                    Path(args.layout_report).write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
                print("Layout geometry: %s; optical balance still needs actual rendered review" % (
                    'FAILED' if report['issues'] else 'PASSED'))
            except Exception as exc:
                problems.append("布局无法验证：" + str(exc))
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
                problems.append("P%d 上屏文案未逐字呈现计划内容：%s" % (page, phrase[:50]))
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
        print("RESULT: FAILED — %d content/layout/review issue(s)" % len(problems))
    elif limitations and not (args.review if args.plan else args.acknowledge_visual_review):
        print("RESULT: INCOMPLETE — render the PPTX, inspect listed items, then rerun with --acknowledge-visual-review")
    elif args.plan:
        print("RESULT: MECHANICAL CHECKS PASSED — model review recorded; semantic correctness is not automated")
    else:
        print("RESULT: TEXT CHECK PASSED%s" % (
            "; visual limitations acknowledged after inspection" if limitations else ""))
    return 2 if problems or (limitations and not (args.review if args.plan else args.acknowledge_visual_review)) else 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""validate_deck.py - pre-delivery checks for a constrained slide HTML deck.

Checks element overlap, estimated text overflow, canvas overflow, slide count, and
ordered copy equality against outline.md. The generated HTML preview is a layout
sketch; render the final PPTX to PNG for visual QA.

Usage:
  python validate_deck.py slides.html --outline outline.md --preview preview.html --strict
"""

import argparse
import html
import os
import re
import sys

from bs4 import BeautifulSoup, NavigableString, Tag

if sys.stdout.encoding and sys.stdout.encoding.lower().replace("-", "") != "utf8":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

CONTENT_TAGS = {"h1", "h2", "h3", "h4", "p", "ul", "div", "img", "table"}
DEFAULT_SIZE = {"h1": 56, "h2": 40, "h3": 32, "h4": 26, "p": 20, "ul": 20, "div": 18}


def attr(el, name, default=None, cast=int):
    value = el.get("data-" + name)
    if value is None or str(value).strip() == "":
        return default
    try:
        return cast(str(value).strip())
    except ValueError:
        return default


def inline_text(node):
    parts = []
    for child in node.children:
        if isinstance(child, NavigableString):
            parts.append(str(child))
        elif isinstance(child, Tag):
            if child.name == "br":
                parts.append("\n")
            else:
                parts.append(inline_text(child))
    return " ".join("".join(parts).split()) if not any(
        isinstance(c, Tag) and c.name == "br" for c in node.children
    ) else "".join(parts)


def est_height(text, size, width, spacing):
    usable = max(width - 16, 10)
    lines = 0
    for para in text.split("\n"):
        used, count = 0.0, 1
        for ch in para:
            cw = size * (0.55 if ord(ch) < 128 else 1.0)
            if used + cw > usable and used > 0:
                count += 1
                used = cw
            else:
                used += cw
        lines += count
    return max(lines, 1) * size * max(float(spacing or 1.25), 1.0) + 8


def parse_deck(path):
    with open(path, "r", encoding="utf-8") as f:
        soup = BeautifulSoup(f.read(), "html.parser")
    body = soup.body or soup
    canvas_w = attr(body, "w", 1280)
    canvas_h = attr(body, "h", 720)
    slides = []
    for sec in soup.find_all("section", class_="slide"):
        elements = []
        for el in sec.children:
            if not isinstance(el, Tag) or el.name not in CONTENT_TAGS:
                continue
            x = attr(el, "x", 0)
            y = attr(el, "y", 0)
            w = attr(el, "w", 0)
            h = attr(el, "h", None)
            size = attr(el, "size", 16 if el.name == "table" else DEFAULT_SIZE.get(el.name, 20))
            if el.name == "img":
                text = ""
            elif el.name == "table":
                text = "".join(inline_text(td) for td in el.find_all("td"))
            elif el.name == "ul":
                text = "".join(inline_text(li) for li in el.find_all("li"))
            else:
                text = inline_text(el)
            if h is None:
                h = int(est_height(text, size, w, attr(el, "line-spacing", 1.25, float)))
            elements.append({
                "tag": el.name, "node": el, "x": x, "y": y, "w": w, "h": h,
                "size": size, "text": text,
                "fill": el.get("data-fill", ""),
                "color": el.get("data-color", ""),
                "radius": attr(el, "radius", 0),
                "font": el.get("data-font", "Microsoft YaHei"),
                "line_spacing": attr(el, "line-spacing", None, float),
                "valign": el.get("data-valign", "middle" if el.name == "div" else "top"),
                "align": el.get("data-align", "center" if el.name in ("div", "table") else "left"),
                "bold": el.get("data-bold", "true" if el.name.startswith("h") else "false"),
            })
        slides.append({
            "node": sec,
            "bg": sec.get("data-bg", "#FFFFFF"),
            "notes": sec.get("data-notes", ""),
            "elements": elements,
        })
    return canvas_w, canvas_h, slides


def check_layout(canvas_w, canvas_h, slides):
    problems = []
    for idx, slide in enumerate(slides, 1):
        for el in slide["elements"]:
            if el["x"] < 0 or el["y"] < 0 or el["x"] + el["w"] > canvas_w or el["y"] + el["h"] > canvas_h:
                problems.append(("WARN", idx, "<%s> 超出画布：x=%d y=%d w=%d h=%d" % (
                    el["tag"], el["x"], el["y"], el["w"], el["h"])))
            if el["tag"] in ("p", "ul", "h1", "h2", "h3", "h4", "div") and el["text"]:
                needed = est_height(el["text"], el["size"], el["w"],
                                    attr(el["node"], "line-spacing", 1.25, float))
                if needed > el["h"] + 6:
                    problems.append(("WARN", idx, "<%s> 可能文字溢出：需约 %dpx，框高 %dpx" % (
                        el["tag"], needed, el["h"])))
        for i, a in enumerate(slide["elements"]):
            for b in slide["elements"][i + 1:]:
                if not a["text"] or not b["text"]:
                    continue
                if a["h"] <= 12 or b["h"] <= 12:
                    continue
                if a["w"] >= canvas_w * 0.9 and a["h"] >= canvas_h * 0.9:
                    continue
                ix = min(a["x"] + a["w"], b["x"] + b["w"]) - max(a["x"], b["x"])
                iy = min(a["y"] + a["h"], b["y"] + b["h"]) - max(a["y"], b["y"])
                if ix <= 0 or iy <= 0:
                    continue
                smaller = min(a["w"] * a["h"], b["w"] * b["h"])
                if ix * iy > smaller * 0.12:
                    problems.append(("WARN", idx, "<%s> 与 <%s> 重叠约 %.0f%%：" % (
                        a["tag"], b["tag"], 100.0 * ix * iy / smaller)))
    return problems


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


def check_coverage(slides, items):
    problems = []
    total = hit = 0
    for page, wanted in sorted(items.items()):
        if page > len(slides):
            problems.append(("ERROR", page, "outline 有 P%d，但 HTML 没有对应页" % page))
            total += len(wanted)
            continue
        screen = normalize("".join(e["text"] for e in slides[page - 1]["elements"]))
        for phrase in wanted:
            total += 1
            if phrase and phrase in screen:
                hit += 1
            elif phrase:
                problems.append(("WARN", page, "outline 文案未呈现：%s" % phrase[:40]))
        expected = normalize("".join(wanted))
        if expected != screen:
            if expected and expected in screen:
                detail = "HTML 含文稿之外的可见文案"
            elif screen and screen in expected:
                detail = "HTML 缺少文稿中的可见文案"
            else:
                expected_numbers = re.findall(r"\d+(?:\.\d+)?%?", expected)
                actual_numbers = re.findall(r"\d+(?:\.\d+)?%?", screen)
                detail = ("数字或数值顺序不一致" if expected_numbers != actual_numbers
                          else "文案有新增、缺失、重复、改写或顺序差异")
            problems.append(("WARN", page, detail))
    if len(items) != len(slides):
        problems.append(("WARN", 0, "页数不一致：outline %d 页，HTML %d 页" % (
            len(items), len(slides))))
    return problems, (100.0 * hit / total if total else 100.0)


def preview_html(canvas_w, canvas_h, slides):
    out = [
        "<!DOCTYPE html><html><head><meta charset='utf-8'>",
        "<title>Deck layout sketch</title><style>",
        "body{margin:0;padding:24px;background:#E2E8F0;font-family:'Microsoft YaHei',sans-serif}",
        ".notice{max-width:%dpx;margin:0 auto 16px;padding:10px 14px;background:#FFF7D6;color:#704F00;font:14px/1.5 sans-serif}" % canvas_w,
        ".tag{font:13px monospace;color:#475569;margin:18px auto 6px;max-width:%dpx}" % canvas_w,
        ".slide{position:relative;width:%dpx;height:%dpx;margin:0 auto 28px;overflow:hidden;" % (canvas_w, canvas_h),
        "box-shadow:0 8px 24px rgba(15,23,42,.18)}",
        ".el{position:absolute;box-sizing:border-box;white-space:pre-wrap;overflow:hidden}",
        "table{border-collapse:collapse;width:100%%;height:100%%;font-size:inherit}",
        "td{border:1px solid rgba(0,0,0,.12);padding:6px 10px;vertical-align:middle}",
        ".notes{max-width:%dpx;margin:-20px auto 12px;color:#64748B;font-size:13px}" % canvas_w,
        "</style></head><body>",
        "<div class='notice'>布局草图：用于查看坐标和粗略层级，不代表最终 PowerPoint 字体、行距和排版。请另行渲染最终 PPTX 验收。</div>",
    ]
    for idx, slide in enumerate(slides, 1):
        out.append("<div class='tag'>P%d</div>" % idx)
        out.append("<div class='slide' style='background:%s'>" % html.escape(slide["bg"]))
        for el in slide["elements"]:
            style = ["left:%dpx" % el["x"], "top:%dpx" % el["y"],
                     "width:%dpx" % el["w"], "height:%dpx" % el["h"]]
            if el["fill"]:
                style.append("background:%s" % html.escape(el["fill"]))
            if el["radius"]:
                style.append("border-radius:%dpx" % el["radius"])
            if el["color"]:
                style.append("color:%s" % html.escape(el["color"]))
            elif el["tag"] == "div" and el["fill"]:
                style.append("color:#FFFFFF")
            else:
                style.append("color:#333333")
            style.append("font-size:%dpx" % el["size"])
            style.append("font-family:%s" % html.escape(el["font"], quote=True))
            if el["line_spacing"] is not None:
                style.append("line-height:%s" % el["line_spacing"])
            style.append("font-weight:%s" % ("bold" if str(el["bold"]).lower() in ("true", "1") else "normal"))
            style.append("text-align:%s" % html.escape(el["align"]))
            style.append("padding:3px 5px")
            if el["tag"] == "div":
                style.extend(["display:flex", "align-items:center", "justify-content:center"])
            elif el["tag"] == "table":
                style.extend(["display:flex", "align-items:stretch", "justify-content:stretch"])
            else:
                valign = {"top": "flex-start", "middle": "center", "bottom": "flex-end"}.get(el["valign"], "flex-start")
                style.extend(["display:flex", "flex-direction:column", "justify-content:%s" % valign])
            attrs = "class='el' style='%s'" % ";".join(style)
            if el["tag"] == "img":
                src = el["node"].get("src", "")
                out.append("<img %s src='%s'>" % (attrs, html.escape(src, quote=True)))
            elif el["tag"] == "ul":
                bullet = "none" if str(el["node"].get("data-bullet", "disc")).lower() == "none" else "disc"
                lis = "".join("<li>%s</li>" % inline_html(li) for li in el["node"].find_all("li"))
                out.append("<div %s><ul style='margin:0;padding-left:1.4em;list-style:%s'>%s</ul></div>" % (attrs, bullet, lis))
            elif el["tag"] == "table":
                rows = el["node"].find_all("tr")
                widths = el["node"].get("data-col-widths", "")
                has_header = str(el["node"].get("data-header", "true")).lower() not in ("false", "0", "no")
                zebra = str(el["node"].get("data-zebra", "true")).lower() not in ("false", "0", "no")
                header_fill = html.escape(el["node"].get("data-header-fill", "#334155"))
                header_color = html.escape(el["node"].get("data-header-color", "#FFFFFF"))
                zebra_fill = html.escape(el["node"].get("data-zebra-fill", "#F1F5F9"))
                colgroup = ""
                if widths:
                    colgroup = "<colgroup>" + "".join(
                        "<col style='width:%s%%'>" % html.escape(c.strip()) for c in widths.split(",")
                    ) + "</colgroup>"
                tr_html = []
                for r, tr in enumerate(rows):
                    cells = []
                    for td in tr.find_all("td"):
                        cell_style = "font-family:%s;text-align:%s;vertical-align:middle" % (
                            html.escape(el["font"], quote=True),
                            html.escape(td.get("data-align", "center")))
                        if has_header and r == 0:
                            cell_style += ";background:%s;color:%s;font-weight:bold" % (header_fill, header_color)
                        elif zebra and r % 2 == 0:
                            cell_style += ";background:%s" % zebra_fill
                        else:
                            cell_style += ";color:%s" % (el["color"] or "#333333")
                        cells.append("<td style='%s'>%s</td>" % (cell_style, inline_html(td)))
                    tr_html.append("<tr>" + "".join(cells) + "</tr>")
                body = "".join(tr_html)
                out.append("<div %s><table style='font-size:%dpx'>%s%s</table></div>" % (attrs, el["size"], colgroup, body))
            else:
                out.append("<div %s>%s</div>" % (attrs, inline_html(el["node"]).replace("\n", "<br>")))
        out.append("</div>")
        if slide["notes"]:
            out.append("<div class='notes'>备注：%s</div>" % html.escape(slide["notes"]))
    out.append("</body></html>")
    return "\n".join(out)


def inline_html(node):
    parts = []
    for child in node.children:
        if isinstance(child, NavigableString):
            parts.append(html.escape(str(child)))
        elif isinstance(child, Tag):
            if child.name == "br":
                parts.append("<br>")
            elif child.name in ("b", "strong", "i", "em"):
                parts.append("<%s>%s</%s>" % (child.name, inline_html(child), child.name))
            elif child.name == "li":
                parts.append(inline_html(child))
            else:
                parts.append(inline_html(child))
    return "".join(parts)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("slides", help="slide HTML file")
    ap.add_argument("--outline", help="outline.md for text coverage check")
    ap.add_argument("--preview", help="write an HTML layout sketch, not a final PPTX rendering")
    ap.add_argument("--strict", action="store_true",
                    help="exit nonzero on any warning; required for delivery QA")
    args = ap.parse_args()

    if not os.path.isfile(args.slides):
        print("ERROR: slides file not found: %s" % args.slides, file=sys.stderr)
        return 2
    canvas_w, canvas_h, slides = parse_deck(args.slides)
    problems = check_layout(canvas_w, canvas_h, slides)
    coverage = 100.0
    if args.outline:
        if not os.path.isfile(args.outline):
            print("ERROR: outline not found: %s" % args.outline, file=sys.stderr)
            return 2
        coverage_problems, coverage = check_coverage(slides, outline_items(args.outline))
        problems.extend(coverage_problems)

    print("Slides: %d | Canvas: %dx%d" % (len(slides), canvas_w, canvas_h))
    for level, page, message in problems:
        print("%s [P%s] %s" % (level, page, message))
    errors = sum(1 for p in problems if p[0] == "ERROR")
    warns = sum(1 for p in problems if p[0] == "WARN")
    if args.outline:
        print("Phrase coverage: %.1f%% (coverage is not an equality check)" % coverage)
        exact = not any(any(word in p[2] for word in ("文案", "数字", "差异"))
                        for p in problems)
        print("Exact ordered copy: %s" % ("yes" if exact else "no"))
    print("RESULT: %d error(s), %d warning(s)" % (errors, warns))

    if args.preview:
        with open(args.preview, "w", encoding="utf-8") as f:
            f.write(preview_html(canvas_w, canvas_h, slides))
        print("Preview written:", args.preview)

    return 2 if errors or (args.strict and warns) else 0


if __name__ == "__main__":
    sys.exit(main())

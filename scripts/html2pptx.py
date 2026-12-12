#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""html2pptx - convert a constrained slide-HTML file into an editable .pptx.

The HTML must follow the schema defined in references/html-schema.md:

- <body data-w="1280" data-h="720"> (canvas size in px)
- one <section class="slide" data-bg="#RRGGBB" data-notes="..."> per slide
- flat children only: h1-h4, p, ul, div, img, table
- geometry: data-x / data-y / data-w in px (data-h px; optional for text,
  required for div/img/table)
- styling: data-color / data-fill / data-size / data-bold / data-align /
  data-valign / data-font / data-line-spacing / data-radius / data-bullet
- inline tags allowed inside text: <b> <strong> <i> <em> <br>

CSS (<style> blocks, style="..." attributes) is IGNORED and warned about.
Validation errors are collected and reported with slide number + element,
then the script exits non-zero without writing the output file.
"""

import argparse
import re
import math
import os
import sys
import tempfile
import urllib.request

from bs4 import BeautifulSoup, NavigableString, Tag

from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.ns import qn
from PIL import ImageColor

if sys.stdout.encoding and sys.stdout.encoding.lower().replace("-", "") != "utf8":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

VALID_TAGS = {"h1", "h2", "h3", "h4", "p", "ul", "div", "img", "table"}
TEXT_TAGS = {"h1", "h2", "h3", "h4", "p", "ul", "div"}

DEFAULT_FONT = "Microsoft YaHei"
DEFAULT_TEXT_COLOR = "#333333"
DEFAULT_BG = "#FFFFFF"

TAG_DEFAULT_SIZE = {"h1": 56, "h2": 40, "h3": 32, "h4": 26, "p": 20, "ul": 20, "div": 18}

ALIGN_MAP = {
    "left": PP_ALIGN.LEFT,
    "center": PP_ALIGN.CENTER,
    "right": PP_ALIGN.RIGHT,
    "justify": PP_ALIGN.JUSTIFY,
}
ANCHOR_MAP = {
    "top": MSO_ANCHOR.TOP,
    "middle": MSO_ANCHOR.MIDDLE,
    "bottom": MSO_ANCHOR.BOTTOM,
}


class SchemaError(Exception):
    pass


# ---------------------------------------------------------------- helpers

def px_to_in(px):
    return float(px) / 96.0


def parse_color(value, ctx):
    if value is None:
        return None
    v = value.strip()
    try:
        r, g, b = ImageColor.getrgb(v)
        return RGBColor(r, g, b)
    except Exception:
        raise SchemaError(f"{ctx}: invalid color '{value}' (use #RRGGBB)")


def get_int(el, attr, ctx, required=False, default=None):
    val = el.get("data-" + attr)
    if val is None or str(val).strip() == "":
        if required:
            raise SchemaError(f"{ctx}: missing required attribute data-{attr}")
        return default
    try:
        return int(float(str(val).strip()))
    except ValueError:
        raise SchemaError(f"{ctx}: data-{attr}='{val}' is not a number")


def get_float(el, attr, ctx, required=False, default=None):
    val = el.get("data-" + attr)
    if val is None or str(val).strip() == "":
        if required:
            raise SchemaError(f"{ctx}: missing required attribute data-{attr}")
        return default
    try:
        return float(str(val).strip())
    except ValueError:
        raise SchemaError(f"{ctx}: data-{attr}='{val}' is not a number")


def get_bool(el, attr, default=False):
    val = el.get(attr)
    if val is None:
        return default
    return str(val).strip().lower() in ("true", "1", "yes")


def ctx_name(el, slide_no):
    return f"slide {slide_no} <{el.name}>"


# ---------------------------------------------------------------- inline runs

INLINE_TAGS = {"b", "strong", "i", "em", "br"}
_WHITESPACE = " \t\r\n"


def collect_runs(node, bold=False, italic=False, ctx=""):
    """Flatten inline content into [(text, bold, italic)] runs."""
    runs = []
    for child in node.children:
        if isinstance(child, NavigableString):
            text = str(child)
            # collapse whitespace (newlines/tabs in source are formatting)
            text = " ".join(text.split())
            if text:
                runs.append((text, bold, italic))
        elif isinstance(child, Tag):
            if child.name in ("b", "strong"):
                runs.extend(collect_runs(child, True, italic, ctx))
            elif child.name in ("i", "em"):
                runs.extend(collect_runs(child, bold, True, ctx))
            elif child.name == "br":
                runs.append(("\n", bold, italic))
            else:
                raise SchemaError(
                    f"{ctx}: <{child.name}> inside <{node.name}> is not allowed "
                    f"(only text, <b>/<strong>, <i>/<em>, <br>)"
                )
    return runs


# ---------------------------------------------------------------- text metrics

def est_text_height(runs, font_px, box_w_px, line_spacing, ctx):
    """Estimate rendered text height (px) to warn about overflow."""
    usable = max(box_w_px - 16, 10)
    cjk_w = font_px
    ascii_w = font_px * 0.55
    lines = 0
    text = "".join(r[0] for r in runs)
    for para in text.split("\n"):
        width = 0.0
        line_count = 1
        for ch in para:
            cw = ascii_w if ord(ch) < 128 else cjk_w
            if width + cw > usable and width > 0:
                line_count += 1
                width = cw
            else:
                width += cw
        lines += line_count
    if lines == 0:
        lines = 1
    return lines * font_px * line_spacing + 8


# ---------------------------------------------------------------- font helpers

def set_run_font(run, name, size_pt, color, bold, italic):
    f = run.font
    f.size = Pt(size_pt)
    f.bold = bold
    f.italic = italic
    if color is not None:
        f.color.rgb = color
    f.name = name
    # East-Asian typeface so CJK text uses the same font (python-pptx only
    # sets the latin typeface via font.name)
    rPr = run._r.get_or_add_rPr()
    for tagname in ("a:ea", "a:cs"):
        el = rPr.find(qn(tagname))
        if el is None:
            el = rPr.makeelement(qn(tagname), {})
            rPr.append(el)
        el.set("typeface", name)


def fill_text_frame(tf, runs, ctx, font, size_px, color, align, anchor,
                    line_spacing, bold_default=False, bullet=None,
                    default_color=None):
    """Write runs into a text frame, splitting on explicit newlines."""
    tf.word_wrap = True
    if anchor is not None:
        tf.vertical_anchor = anchor
    tf.margin_left = Inches(0.05)
    tf.margin_right = Inches(0.05)
    tf.margin_top = Inches(0.03)
    tf.margin_bottom = Inches(0.03)

    if not runs:
        return
    # split into paragraphs on "\n" runs
    paragraphs = [[]]
    for text, b, i in runs:
        parts = text.split("\n")
        for j, part in enumerate(parts):
            if j > 0:
                paragraphs.append([])
            if part:
                paragraphs[-1].append((part, b, i))

    first = True
    for para_runs in paragraphs:
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        p.alignment = align if align is not None else PP_ALIGN.LEFT
        if line_spacing:
            p.line_spacing = line_spacing
        if bullet:
            # prefix bullet char to first run
            if para_runs:
                t0, b0, i0 = para_runs[0]
                para_runs = [(bullet + t0, b0, i0)] + list(para_runs[1:])
        if not para_runs:
            r = p.add_run()
            r.text = ""
            set_run_font(r, font, size_px * 0.75, color or default_color, bold_default, False)
            continue
        for text, b, i in para_runs:
            r = p.add_run()
            r.text = text
            set_run_font(r, font, size_px * 0.75, color, bold_default or b, i)


# ---------------------------------------------------------------- renderers

def render_textbox(el, slide, slide_no, W, H, warnings):
    ctx = ctx_name(el, slide_no)
    x = get_int(el, "x", ctx, required=True)
    y = get_int(el, "y", ctx, required=True)
    w = get_int(el, "w", ctx, required=True)
    h = get_int(el, "h", ctx, required=False)

    font = el.get("data-font", DEFAULT_FONT)
    size_px = get_int(el, "size", ctx, default=TAG_DEFAULT_SIZE.get(el.name, 20))
    color = parse_color(el.get("data-color", DEFAULT_TEXT_COLOR), ctx)
    align = ALIGN_MAP.get((el.get("data-align") or "left").lower(), PP_ALIGN.LEFT)
    anchor = ANCHOR_MAP.get((el.get("data-valign") or ("middle" if el.name == "div" else "top")).lower())
    line_spacing = get_float(el, "line-spacing", ctx, default=None)
    bold_default = {"h1": True, "h2": True, "h3": True, "h4": True}.get(el.name, False)
    if el.get("data-bold") is not None:
        bold_default = get_bool(el, "bold", default=bold_default)
    bullet = None
    if el.name == "ul":
        bullet = "• " if (el.get("data-bullet") or "disc").lower() != "none" else None

    runs = []
    if el.name == "ul":
        lis = [c for c in el.children if isinstance(c, Tag) and c.name == "li"]
        if not lis:
            raise SchemaError(f"{ctx}: <ul> must contain at least one <li>")
        for k, li in enumerate(lis):
            li_runs = collect_runs(li, ctx=ctx_name(li, slide_no))
            if not li_runs:
                raise SchemaError(f"{ctx}: empty <li>")
            if k > 0:
                runs.append(("\n", False, False))
            runs.extend(li_runs)
    else:
        runs = collect_runs(el, ctx=ctx)
        if not runs:
            raise SchemaError(f"{ctx}: element has no text content")

    est_h = est_text_height(runs, size_px, w, line_spacing or 1.4, ctx)
    box_h = h if h is not None else int(est_h) + 8
    if h is not None and est_h > h * 1.08:
        warnings.append(
            f"slide {slide_no} <{el.name}> at (x={x},y={y}): text may overflow "
            f"(est. {int(est_h)}px > box {h}px). Reduce data-size or shorten text."
        )
    if x + w > W + 2 or y + box_h > H + 2:
        warnings.append(
            f"slide {slide_no} <{el.name}> extends beyond canvas (x+w={x + w}, y+h={y + box_h})."
        )

    tb = slide.shapes.add_textbox(Inches(px_to_in(x)), Inches(px_to_in(y)),
                                  Inches(px_to_in(w)), Inches(px_to_in(box_h)))
    fill_text_frame(tb.text_frame, runs, ctx, font, size_px, color, align, anchor,
                    line_spacing, bold_default, bullet)


def render_div(el, slide, slide_no, W, H, warnings):
    ctx = ctx_name(el, slide_no)
    x = get_int(el, "x", ctx, required=True)
    y = get_int(el, "y", ctx, required=True)
    w = get_int(el, "w", ctx, required=True)
    h = get_int(el, "h", ctx, required=True)

    fill_color = parse_color(el.get("data-fill"), ctx)
    radius = get_int(el, "radius", ctx, default=0)
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if radius > 0 else MSO_SHAPE.RECTANGLE

    shape = slide.shapes.add_shape(shape_type, Inches(px_to_in(x)), Inches(px_to_in(y)),
                                   Inches(px_to_in(w)), Inches(px_to_in(h)))
    if radius > 0:
        try:
            shape.adjustments[0] = min(0.5, radius / float(min(w, h)))
        except Exception:
            pass
    if fill_color is not None:
        shape.fill.solid()
        shape.fill.fore_color.rgb = fill_color
    else:
        shape.fill.background()
    shape.line.fill.background()
    shape.shadow.inherit = False

    # optional text inside the div
    runs = collect_runs(el, ctx=ctx)
    if runs:
        font = el.get("data-font", DEFAULT_FONT)
        size_px = get_int(el, "size", ctx, default=TAG_DEFAULT_SIZE["div"])
        color = parse_color(el.get("data-color", DEFAULT_TEXT_COLOR), ctx)
        # text on a filled shape defaults to white for readability
        if el.get("data-color") is None and fill_color is not None:
            color = RGBColor(0xFF, 0xFF, 0xFF)
        align = ALIGN_MAP.get((el.get("data-align") or "center").lower(), PP_ALIGN.CENTER)
        anchor = ANCHOR_MAP.get((el.get("data-valign") or "middle").lower(), MSO_ANCHOR.MIDDLE)
        line_spacing = get_float(el, "line-spacing", ctx, default=None)
        bold = get_bool(el, "bold", default=False)
        est_h = est_text_height(runs, size_px, w, line_spacing or 1.4, ctx)
        if est_h > h * 1.1:
            warnings.append(
                f"slide {slide_no} <div> at (x={x},y={y}): text may overflow "
                f"(est. {int(est_h)}px > box {h}px)."
            )
        fill_text_frame(shape.text_frame, runs, ctx, font, size_px, color,
                        align, anchor, line_spacing, bold)


def render_img(el, slide, slide_no, W, H, warnings, base_dir):
    ctx = ctx_name(el, slide_no)
    x = get_int(el, "x", ctx, required=True)
    y = get_int(el, "y", ctx, required=True)
    w = get_int(el, "w", ctx, required=True)
    h = get_int(el, "h", ctx, required=True)
    src = (el.get("src") or el.get("data-src") or "").strip()
    if not src:
        raise SchemaError(f"{ctx}: missing required attribute src")

    path = None
    if src.lower().startswith(("http://", "https://")):
        tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".img")
        try:
            with urllib.request.urlopen(src, timeout=30) as resp:
                tmp.write(resp.read())
            tmp.close()
            path = tmp.name
        except Exception as e:
            raise SchemaError(f"{ctx}: failed to download image '{src}': {e}")
    else:
        candidate = src if os.path.isabs(src) else os.path.join(base_dir, src)
        if not os.path.exists(candidate):
            raise SchemaError(f"{ctx}: image file not found '{src}' (looked at {candidate})")
        path = candidate

    if x + w > W + 2 or y + h > H + 2:
        warnings.append(f"slide {slide_no} <img> extends beyond canvas.")
    slide.shapes.add_picture(path, Inches(px_to_in(x)), Inches(px_to_in(y)),
                             Inches(px_to_in(w)), Inches(px_to_in(h)))


def render_table(el, slide, slide_no, W, H, warnings):
    ctx = ctx_name(el, slide_no)
    x = get_int(el, "x", ctx, required=True)
    y = get_int(el, "y", ctx, required=True)
    w = get_int(el, "w", ctx, required=True)
    h = get_int(el, "h", ctx, required=True)

    trs = [c for c in el.children if isinstance(c, Tag) and c.name == "tr"]
    if not trs:
        raise SchemaError(f"{ctx}: <table> must contain <tr> rows")
    grid = []
    for tr in trs:
        cells = [c for c in tr.children if isinstance(c, Tag) and c.name in ("td", "th")]
        if not cells:
            raise SchemaError(f"{ctx}: <tr> has no <td>/<th> cells")
        grid.append(cells)
    ncols = len(grid[0])
    for i, row in enumerate(grid):
        if len(row) != ncols:
            raise SchemaError(
                f"{ctx}: row {i + 1} has {len(row)} cells, expected {ncols}; "
                "all rows must have the same number of cells"
            )

    gfx = slide.shapes.add_table(len(grid), ncols, Inches(px_to_in(x)),
                                 Inches(px_to_in(y)), Inches(px_to_in(w)),
                                 Inches(px_to_in(h)))
    tbl = gfx.table

    col_w = el.get("data-col-widths")
    if col_w:
        parts = [p for p in str(col_w).replace("，", ",").split(",") if p.strip()]
        if len(parts) != ncols:
            raise SchemaError(f"{ctx}: data-col-widths needs {ncols} values, got {len(parts)}")
        for i, p in enumerate(parts):
            tbl.columns[i].width = Inches(px_to_in(w * float(p) / 100.0))

    font = el.get("data-font", DEFAULT_FONT)
    size_px = get_int(el, "size", ctx, default=16)
    color = parse_color(el.get("data-color", DEFAULT_TEXT_COLOR), ctx)
    header_fill = parse_color(el.get("data-header-fill", "#334155"), ctx)
    header_color = parse_color(el.get("data-header-color", "#FFFFFF"), ctx)
    zebra_fill = parse_color(el.get("data-zebra-fill", "#F1F5F9"), ctx)
    has_header = get_bool(el, "header", default=True)
    zebra = get_bool(el, "zebra", default=True)

    for r, row in enumerate(grid):
        tbl.rows[r].height = Inches(px_to_in(h / float(len(grid))))
        for c, cell_el in enumerate(row):
            cell = tbl.cell(r, c)
            is_header = has_header and r == 0
            cell.fill.solid()
            if is_header:
                cell.fill.fore_color.rgb = header_fill
            elif zebra and (r % 2 == 0):
                cell.fill.fore_color.rgb = zebra_fill
            else:
                cell.fill.fore_color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
            cell.margin_left = Inches(0.06)
            cell.margin_right = Inches(0.06)
            cell.margin_top = Inches(0.03)
            cell.margin_bottom = Inches(0.03)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            runs = collect_runs(cell_el, ctx=f"slide {slide_no} cell r{r}c{c}")
            tf = cell.text_frame
            tf.word_wrap = True
            first = True
            if not runs:
                p = tf.paragraphs[0]
                r0 = p.add_run()
                r0.text = ""
                set_run_font(r0, font, size_px * 0.75,
                             header_color if is_header else color, is_header, False)
                continue
            for text, b, i in runs:
                for j, part in enumerate(text.split("\n")):
                    p = tf.paragraphs[0] if first else tf.add_paragraph()
                    first = False
                    p.alignment = ALIGN_MAP.get(
                        (cell_el.get("data-align") or "center").lower(), PP_ALIGN.CENTER)
                    r0 = p.add_run()
                    r0.text = part
                    set_run_font(r0, font, size_px * 0.75,
                                 header_color if is_header else color,
                                 is_header or b, i)


RENDERERS = {
    "h1": render_textbox, "h2": render_textbox, "h3": render_textbox,
    "h4": render_textbox, "p": render_textbox, "ul": render_textbox,
    "div": render_div, "img": render_img, "table": render_table,
}


# ---------------------------------------------------------------- main

def convert(html_path, pptx_path):
    with open(html_path, encoding="utf-8") as f:
        html = f.read()
    soup = BeautifulSoup(html, "html.parser")

    if soup.find("style") is not None or soup.find("link") is not None:
        print("WARNING: <style>/<link> found - CSS is ignored by the converter. "
              "Use data-* attributes only.", file=sys.stderr)

    body = soup.body
    if body is None:
        raise SchemaError("missing <body> element")
    W = get_int(body, "w", "<body>", default=1280)
    H = get_int(body, "h", "<body>", default=720)

    sections = soup.find_all("section", class_="slide")
    if not sections:
        raise SchemaError("no <section class=\"slide\"> elements found")

    prs = Presentation()
    prs.slide_width = Inches(px_to_in(W))
    prs.slide_height = Inches(px_to_in(H))
    blank = prs.slide_layouts[6]

    errors = []
    warnings = []
    base_dir = os.path.dirname(os.path.abspath(html_path))

    for idx, sec in enumerate(sections, 1):
        slide = prs.slides.add_slide(blank)
        bg = parse_color(sec.get("data-bg", DEFAULT_BG), f"slide {idx} data-bg")
        slide.background.fill.solid()
        slide.background.fill.fore_color.rgb = bg

        notes = sec.get("data-notes")
        if notes and str(notes).strip():
            slide.notes_slide.notes_text_frame.text = str(notes).strip()

        seen = 0
        object_names = set()
        for child in sec.children:
            if isinstance(child, NavigableString):
                if str(child).strip():
                    errors.append(
                        f"slide {idx}: bare text '{str(child).strip()[:30]}...' outside "
                        "any element is not allowed")
                continue
            if not isinstance(child, Tag):
                continue
            seen += 1
            # warn about CSS style attributes
            if child.get("style"):
                warnings.append(
                    f"slide {idx} <{child.name}>: style=\"...\" is ignored; "
                    "use data-* attributes")
            if child.name not in VALID_TAGS:
                errors.append(
                    f"slide {idx}: <{child.name}> is not a valid slide element "
                    f"(allowed: {sorted(VALID_TAGS)})")
                continue
            try:
                object_id = child.get("data-object-id")
                if object_id is not None:
                    object_id = str(object_id).strip()
                    if not re.fullmatch(r"[A-Za-z0-9_.:-]+", object_id) or object_id in object_names:
                        raise SchemaError(f"slide {idx}: data-object-id must be a unique ASCII identifier")
                    object_names.add(object_id)
                before = len(slide.shapes)
                if child.name == "img":
                    RENDERERS[child.name](child, slide, idx, W, H, warnings, base_dir)
                else:
                    RENDERERS[child.name](child, slide, idx, W, H, warnings)
                if object_id:
                    created = list(slide.shapes)[before:]
                    if len(created) != 1:
                        raise SchemaError(f"slide {idx}: named element must produce one editable object")
                    created[0].name = object_id
            except SchemaError as e:
                errors.append(str(e))
        if seen == 0:
            errors.append(f"slide {idx}: <section> has no child elements")

    if errors:
        print("VALIDATION FAILED - fix these and re-run:", file=sys.stderr)
        for e in errors:
            print(f"  - {e}", file=sys.stderr)
        if warnings:
            for w_ in warnings:
                print(f"  (warning) {w_}", file=sys.stderr)
        return 1

    prs.save(pptx_path)
    print(f"OK: {len(sections)} slides -> {pptx_path}")
    if warnings:
        print(f"{len(warnings)} warning(s):", file=sys.stderr)
        for w_ in warnings:
            print(f"  - {w_}", file=sys.stderr)
    return 0


def main():
    ap = argparse.ArgumentParser(description="Convert constrained slide-HTML to editable .pptx")
    ap.add_argument("input", help="slides.html file")
    ap.add_argument("output", nargs="?", help="output .pptx path (default: input name .pptx)")
    ap.add_argument("--open", action="store_true", help="open the .pptx after conversion (Windows)")
    args = ap.parse_args()

    out = args.output
    if not out:
        root, _ = os.path.splitext(args.input)
        out = root + ".pptx"

    try:
        code = convert(args.input, out)
    except SchemaError as e:
        print(f"VALIDATION FAILED: {e}", file=sys.stderr)
        return 1
    if code != 0:
        return code
    if args.open:
        try:
            os.startfile(out)  # Windows only
        except Exception:
            pass
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""extract_style.py - quantify the dominant colors of a reference template image.

Emits a markdown palette block to paste into style.md (Source B), so the hex
values come from pixel measurement instead of guesswork. Typography, spacing,
and decoration still need visual inspection - this script measures colors only.
"""

import argparse
import colorsys
import json
import os
import sys

from PIL import Image

if sys.stdout.encoding and sys.stdout.encoding.lower().replace("-", "") != "utf8":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass


def to_hex(rgb):
    return "#%02X%02X%02X" % tuple(rgb[:3])


def luminance(rgb):
    r, g, b = [v / 255.0 for v in rgb[:3]]
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def saturation(rgb):
    return colorsys.rgb_to_hsv(*[v / 255.0 for v in rgb[:3]])[1]


def hue(rgb):
    return colorsys.rgb_to_hsv(*[v / 255.0 for v in rgb[:3]])[0]


def hue_distance(a, b):
    d = abs(hue(a) - hue(b))
    return min(d, 1.0 - d)


def contrast(a, b):
    hi, lo = sorted((luminance(a), luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def quantized_colors(image, count, max_side):
    w, h = image.size
    scale = min(1.0, float(max_side) / max(w, h))
    small = image.resize((max(1, int(w * scale)), max(1, int(h * scale))))
    total = small.width * small.height
    q = small.quantize(colors=count)
    palette = q.getpalette() or []
    raw = q.getcolors(count) or []
    rows = []
    for hits, idx in raw:
        rgb = tuple(palette[idx * 3:idx * 3 + 3])
        rows.append({"rgb": rgb, "hex": to_hex(rgb), "share": hits / float(total)})
    rows.sort(key=lambda r: r["share"], reverse=True)
    return rows


def classify(rows):
    """Heuristic roles: background = most frequent extreme-luminance color."""
    light = [r for r in rows if luminance(r["rgb"]) > 0.82]
    dark = [r for r in rows if luminance(r["rgb"]) < 0.18]
    if light and (not dark or light[0]["share"] >= dark[0]["share"]):
        background = light[0]
        dark_text = [r for r in rows if luminance(r["rgb"]) < 0.35]
        text = dark_text[0] if dark_text else min(rows, key=lambda r: luminance(r["rgb"]))
        mode = "light"
    elif dark:
        background = dark[0]
        light_text = [r for r in rows if luminance(r["rgb"]) > 0.72]
        text = light_text[0] if light_text else max(rows, key=lambda r: luminance(r["rgb"]))
        mode = "dark"
    else:
        background = rows[0]
        text = max(rows, key=lambda r: contrast(r["rgb"], background["rgb"]))
        mode = "light" if luminance(background["rgb"]) > 0.5 else "dark"

    def pick(role, exclude, primary_rgb=None):
        pool = [r for r in rows if r["hex"] not in exclude and r["share"] >= 0.005]
        if role == "primary":
            pool = [r for r in pool if saturation(r["rgb"]) >= 0.18] or pool
        elif role == "accent":
            pool = [r for r in pool if saturation(r["rgb"]) >= 0.35] or pool
            # Prefer a hue clearly different from the primary color.
            pool.sort(key=lambda r: (-hue_distance(r["rgb"], primary_rgb), -r["share"]))
        return pool[0] if pool else rows[0]

    primary = pick("primary", {background["hex"], text["hex"]})
    accent = pick("accent", {background["hex"], text["hex"], primary["hex"]}, primary["rgb"])
    return {
        "mode": mode,
        "background": background,
        "text": text,
        "primary": primary,
        "accent": accent,
    }


def render_markdown(path, rows, roles):
    lines = ["## 从模板图提取的配色（%s）" % os.path.basename(path), ""]
    lines.append("- 底色类型：%s" % ("浅底" if roles["mode"] == "light" else "深底"))
    for label, key in (("背景色", "background"), ("正文色", "text"),
                       ("主色", "primary"), ("辅助色", "accent")):
        r = roles[key]
        lines.append("- %s：%s（占比 %.1f%%，对比度 %.1f:1）" % (
            label, r["hex"], r["share"] * 100,
            contrast(r["rgb"], roles["background"]["rgb"])))
    lines.append("- 调色板（按占比）：" + " · ".join(
        "%s %.0f%%" % (r["hex"], r["share"] * 100) for r in rows[:6]))
    lines.append("")
    lines.append("字体气质、字号比例、留白密度与装饰元素仍需看图判断；渐变、阴影、纹理请降级为纯色块或圆角块。")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("image", help="reference template image (png/jpg/webp/etc.)")
    ap.add_argument("-n", "--colors", type=int, default=12, help="quantized color count (default 12)")
    ap.add_argument("--max-side", type=int, default=320, help="resize long side before quantization")
    ap.add_argument("-o", "--output", help="write result to this file instead of stdout")
    ap.add_argument("--json", action="store_true", help="emit structured JSON instead of markdown")
    args = ap.parse_args()

    if not os.path.isfile(args.image):
        print("ERROR: image not found: %s" % args.image, file=sys.stderr)
        return 2
    try:
        image = Image.open(args.image)
        image.load()
    except Exception as exc:
        print("ERROR: cannot read image: %s" % exc, file=sys.stderr)
        return 2

    rows = quantized_colors(image, max(4, args.colors), args.max_side)
    roles = classify(rows)
    payload = {"image": args.image, "palette": rows, "roles": roles}
    if args.json:
        text = json.dumps(payload, ensure_ascii=False, indent=2)
    else:
        text = render_markdown(args.image, rows, roles)

    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(text + "\n")
        print("written:", args.output)
    else:
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())

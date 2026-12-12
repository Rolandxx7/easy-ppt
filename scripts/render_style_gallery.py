#!/usr/bin/env python3
"""List bundled directions or render selected reference cards as offline HTML.

Examples:
    python scripts/render_style_gallery.py --list
    python scripts/render_style_gallery.py --ids sample-journal sample-editorial --output choices.html
    python scripts/render_style_gallery.py --candidates candidates.json --output comparison.html
    python scripts/render_style_gallery.py --all --output all-directions.html
"""

import argparse
import base64
import hashlib
import html
import json
from pathlib import Path

from style_comparison import option_label, image_info, package_candidates, validate_style_selection


LIBRARY = Path(__file__).resolve().parents[1] / "assets" / "style-library"


def resource(root, relative):
    path = (root / relative).resolve()
    if root.resolve() not in path.parents or not path.is_file():
        raise ValueError("Missing or invalid library resource: " + relative)
    return path


def load_catalog(root=LIBRARY):
    entries = json.loads((root / "catalog.json").read_text(encoding="utf-8"))["entries"]
    ids = [entry["id"] for entry in entries]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate style IDs")
    for entry in entries:
        for key in ("image_path", "preview_path", "design_path", "license_path"):
            if entry.get(key):
                resource(root, entry[key])
    return entries


def verify_sources(root=LIBRARY):
    manifest = json.loads((root / "provenance.json").read_text(encoding="utf-8"))
    for entry in manifest["files"]:
        data = resource(root, entry["path"]).read_bytes()
        if hashlib.sha256(data).hexdigest() != entry["sha256"]:
            raise ValueError("Source checksum mismatch: " + entry["path"])
    return len(manifest["files"])


def select(entries, ids):
    by_id = {entry["id"]: entry for entry in entries}
    if len(ids) != len(set(ids)):
        raise ValueError("Do not repeat a style ID")
    unknown = [key for key in ids if key not in by_id]
    if unknown:
        raise ValueError("Unknown style IDs: " + ", ".join(unknown))
    return [by_id[key] for key in ids]


def image_data(data):
    if data.startswith(b"\xff\xd8\xff"):
        mime = "image/jpeg"
    elif data.startswith(b"\x89PNG\r\n\x1a\n"):
        mime = "image/png"
    elif data.startswith(b"RIFF") and data[8:12] == b"WEBP":
        mime = "image/webp"
    else:
        raise ValueError("Only PNG, JPEG and WebP candidate images are supported")
    return "data:" + mime + ";base64," + base64.b64encode(data).decode("ascii")


def load_candidates(manifest, require_ranking=False):
    manifest = Path(manifest).resolve()
    raw = json.loads(manifest.read_text(encoding="utf-8"))
    if not isinstance(raw, dict) or not raw.get("page"):
        raise ValueError("A shared approved page is required")
    content = raw.get("approved_content")
    if isinstance(content,str):
        valid_content=bool(content.strip())
    else:
        valid_content=isinstance(content,dict) and bool(content) and all(isinstance(v,str) for v in content.values()) and any(v.strip() for v in content.values())
    if not valid_content:
        raise ValueError("Shared approved_content must contain the actual approved page; lead is optional")
    candidates = raw.get("candidates")
    if not isinstance(candidates, list) or not 1 <= len(candidates) <= 3:
        raise ValueError("Provide one image per direction, with 1 to 3 directions")
    assessments = validate_style_selection(raw, required=require_ranking)
    kinds = {"pptx-render": "实际 PPTX 渲染", "html-sketch": "网页排版草图", "image-sketch": "图片风格草图"}
    entries = []
    image_hashes = set()
    for n, candidate in enumerate(candidates, 1):
        if not isinstance(candidate, dict) or not candidate.get("name") or not isinstance(candidate.get("image"), str):
            raise ValueError("Each direction needs a name and one image path")
        assessment = assessments.get(candidate.get("style_id"))
        kind = candidate.get("render_kind")
        if kind not in kinds:
            raise ValueError("render_kind must be pptx-render, html-sketch or image-sketch")
        data = (manifest.parent / candidate["image"]).resolve().read_bytes()
        image_data(data)
        image_info(data)  # Decode all bytes; reject corrupt or truncated candidates.
        digest = hashlib.sha256(data).hexdigest()
        if digest in image_hashes:
            raise ValueError("Directions must not reuse the identical candidate image")
        image_hashes.add(digest)
        entries.append({"id": "candidate-" + str(n), "name": str(candidate["name"]),
                        "kind": "current-page", "summary": str(candidate.get("summary", "")),
                        "best_for": str(candidate.get("differences", "")),
                        "_image_bytes": data, "_render_label": kinds[kind],
                        "_render_kind": kind, "_source_path": str((manifest.parent / candidate["image"]).resolve()),
                        "recommended": assessment["rank"] == 1 if assessment else candidate.get("recommended") is True,
                        "assessment": assessment, "_selection": raw.get("selection"),
                        "concept": candidate.get("concept"), "sample_review": candidate.get("sample_review")})
    return entries, str(raw["page"]), content


def render(entries, root=LIBRARY, page=None, approved_content=None, canvas=(16, 9)):
    cards = []
    current = page is not None
    for number, entry in enumerate(entries):
        esc = html.escape
        letter = option_label(number)
        data = entry.get("_image_bytes")
        if data is None and entry.get("image_path"):
            data = resource(root, entry["image_path"]).read_bytes()
        if data is not None:
            alt = letter + " · " + entry["name"] + ("：本次正文样板" if current else "：原作者参考，非你的内容")
            visual = ('<div class="slide-frame"><img alt="{}" src="{}"></div>'
                      '<button type="button" data-zoom aria-label="{}">放大查看</button>').format(
                          esc(alt, quote=True), image_data(data), esc("放大 " + letter + " · " + entry["name"], quote=True))
            label = entry.get("_render_label", "原作者参考图 · 含示例正文")
        else:
            visual = '<div class="recipe">文字风格方向<br><small>选定后，用你的正文制作可见样板</small></div>'
            label = "风格配方 · 暂无渲染图"
        badge = '<span class="badge">推荐</span>' if entry.get("recommended") else ''
        cards.append(
            '<article data-option="{}"><div class="caption"><h2>{} · {}</h2>{}</div>'
            '<p class="type">{}</p>{}<p class="summary">{}</p><p class="fit">{}</p>'
            '<details><summary>参考来源</summary><p>{}</p></details></article>'.format(
                letter, letter, esc(entry["name"]), badge, esc(label), visual,
                esc(entry.get("assessment", {}).get("reason", "") if entry.get("assessment") else entry.get("summary") or ""), esc(entry.get("best_for") or ""),
                esc(entry.get("source_repo", "本次正文候选"))))
    notices = []
    if not current:
        for license_file in sorted((root / "licenses").glob("*.txt")):
            notices.append("<pre>{}</pre>".format(html.escape(license_file.read_text(encoding="utf-8"))))
    client = Path(__file__).with_name("style_gallery_client.js").read_text(encoding="utf-8")
    actual = current and all(entry.get('_render_kind') == 'pptx-render' for entry in entries)
    intro = (("同一页已确认信息：" + page + "。以下为实际 PPTX 样板，比较构图、字体、图形表达、留白与配色；所有方向均生成可编辑 PPT。请在对话中选择或提出修改。") if actual else
             "同一页已确认信息：" + page + "。上屏文字可按方向提炼，独有信息和关键条件保持一致。每张都是完整页面；草图只用于效果预览。"
             if current else "这里展示的是原作者风格参考，不是你的 PPT 内容。示例中的人物、数字和图表不能作为你的事实或数据。选定后，再用你的正文做样板。")
    labels = "、".join(option_label(i) for i in range(len(entries)))
    reply = "请在对话中回复 " + labels + "，也可以说想如何组合或调整。此页面只提供预览，不会提交选择。"
    content_details = ""
    if approved_content:
        content_details = '<details><summary>查看共同使用的信息文稿</summary><pre>{}</pre></details>'.format(
            html.escape(approved_content if isinstance(approved_content,str) else '\n'.join({'title':'标题','lead':'导语','body':'内容'}.get(k,k)+'：'+v for k,v in approved_content.items() if v.strip())))
    layout = "compare" if len(entries) <= 3 else "catalog"
    return """<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>PPT 视觉方向对比</title><style>
*{box-sizing:border-box}body{margin:0;background:#f5f6f8;color:#1d2b3c;font:16px/1.6 system-ui,sans-serif}
header,main,footer{max-width:1800px;margin:auto;padding:28px}header p{max-width:1080px}
h1{font-size:28px;margin:0 0 12px;letter-spacing:-.02em}h2{font-size:18px;margin:0;overflow-wrap:anywhere}
p{overflow-wrap:anywhere}.type{font-size:12px;color:#66758a}.caption{display:flex;align-items:start;gap:8px;flex-wrap:wrap}
.badge{font-size:12px;background:#edf3ff;color:#2855a2;padding:2px 7px;border-radius:4px}
main{display:grid;gap:20px;padding-top:0}.catalog{grid-template-columns:repeat(auto-fit,minmax(min(100%,440px),1fr))}
.compare{grid-template-columns:repeat(""" + str(len(entries)) + """,minmax(0,1fr));align-items:start}
article{background:white;border:1px solid #dde3eb;border-radius:10px;padding:18px;min-width:0}
.slide-frame{width:100%;aspect-ratio:""" + str(canvas[0]) + "/" + str(canvas[1]) + """;background:#eef0f3;display:flex;align-items:center;justify-content:center}
.slide-frame img{width:100%;height:100%;object-fit:contain;display:block}
.recipe{padding:48px 24px;background:#f2f3f5;text-align:center}.recipe small,.fit,details{color:#596779}
.summary,.fit,footer{font-size:14px}pre{white-space:pre-wrap;overflow-wrap:anywhere}
button{font:inherit;cursor:pointer;padding:8px 12px;margin:12px 0 0;border:1px solid #d3dae4;border-radius:6px;background:white;color:#26364d}
.reply{font-weight:500}dialog{width:min(96vw,1800px);max-height:96vh;padding:18px;border:1px solid #aaa;border-radius:10px}dialog::backdrop{background:#000a}
#zoom-content img{display:block;width:100%;height:auto;max-height:78vh;object-fit:contain}
@media(max-width:900px){.compare{grid-template-columns:minmax(0,1fr)}header,main,footer{padding:20px}main{padding-top:0}}
@media(pointer:coarse){button{min-height:44px}}
</style></head><body><header><h1>同一页内容，不同视觉表达</h1><p>""" + html.escape(intro) + '</p><p class="reply">' + html.escape(reply) + """</p>
<p>也可以上传喜欢的 PPT、PDF、截图，发送链接，或直接描述偏好，不必局限于这些选项。</p>""" + content_details + '</header><main class="' + layout + '">' + "".join(cards) + """</main>
<dialog id="zoom" aria-label="完整候选图"><button type="button" id="close-zoom">关闭大图</button><div id="zoom-content"></div></dialog>
<footer><p>""" + html.escape(reply) + """</p><details><summary>开源来源与许可</summary>""" + "".join(notices) + "</details></footer><script>" + client + "</script></body></html>"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--list", action="store_true", help="list compact direction metadata")
    mode.add_argument("--ids", nargs="+", help="only these direction IDs, in this order")
    mode.add_argument("--candidates", type=Path, help="JSON: shared approved page and one rendered image per direction")
    mode.add_argument("--all", action="store_true", help="explicitly render the entire catalog")
    mode.add_argument("--check", action="store_true", help="verify resource paths and upstream checksums")
    parser.add_argument("--output", type=Path, help="output HTML (required for rendering)")
    parser.add_argument("--font", type=Path, help="optional CJK font for static overview labels")
    parser.add_argument("--require-ranking", action="store_true", help="require model-derived top-three styles and assessment evidence")
    args = parser.parse_args()
    if args.require_ranking and not args.candidates:
        parser.error("--require-ranking requires --candidates")
    try:
        entries = load_catalog()
        if args.check:
            print("Verified {} directions and {} source files".format(len(entries), verify_sources()))
        elif args.list:
            print(json.dumps([
                {key: entry.get(key) for key in ("id", "name", "kind", "summary", "formality", "density", "scheme")}
                for entry in entries
            ], ensure_ascii=False, indent=2))
        else:
            if not args.output:
                parser.error("--output is required for rendering")
            if args.candidates:
                selected, page, content = load_candidates(args.candidates, require_ranking=args.require_ranking)
                raw = json.loads(args.candidates.read_text(encoding="utf-8"))
                size = raw.get("canvas", {"width": 16, "height": 9})
                canvas = (float(size["width"]), float(size["height"]))
                if not all(0 < value < 100000 for value in canvas):
                    raise ValueError("canvas dimensions must be positive finite numbers")
                source = args.candidates.resolve()
                if source in {args.output.resolve(), args.output.with_suffix('.choices.json').resolve(), args.output.with_suffix('.png').resolve()}:
                    raise ValueError("Output would overwrite candidate manifest")
                package = package_candidates(selected, args.output, page, canvas, args.font)
                document = render(selected, page=page, approved_content=content, canvas=canvas)
                print("Overview: " + str(args.output.parent / package['overview']))
                print("Choices: " + str(args.output.with_suffix('.choices.json')))
                print(package['reply_prompt'])
            else:
                selected = entries if args.all else select(entries, args.ids)
                document = render(selected)
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(document, encoding="utf-8")
            print("Wrote {} ({} directions)".format(args.output, len(selected)))
    except (OSError, ValueError, KeyError, TypeError, AttributeError, ImportError) as exc:
        parser.exit(2, "ERROR: {}\n".format(exc))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

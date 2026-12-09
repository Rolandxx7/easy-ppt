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


def load_candidates(manifest):
    manifest = Path(manifest).resolve()
    raw = json.loads(manifest.read_text(encoding="utf-8"))
    if not isinstance(raw, dict) or not raw.get("page"):
        raise ValueError("A shared approved page is required")
    content = raw.get("approved_content")
    if not isinstance(content, dict) or not all(isinstance(content.get(k), str) and content[k].strip()
                                               for k in ("title", "lead", "body")):
        raise ValueError("Shared approved_content must include title, lead and body")
    candidates = raw.get("candidates")
    if not isinstance(candidates, list) or not 1 <= len(candidates) <= 3:
        raise ValueError("Provide one image per direction, with 1 to 3 directions")
    kinds = {"pptx-render": "实际 PPTX 渲染", "html-sketch": "网页排版草图", "image-sketch": "图片风格草图"}
    entries = []
    image_hashes = set()
    for n, candidate in enumerate(candidates, 1):
        if not isinstance(candidate, dict) or not candidate.get("name") or not isinstance(candidate.get("image"), str):
            raise ValueError("Each direction needs a name and one image path")
        kind = candidate.get("render_kind")
        if kind not in kinds:
            raise ValueError("render_kind must be pptx-render, html-sketch or image-sketch")
        data = (manifest.parent / candidate["image"]).resolve().read_bytes()
        image_data(data)  # Check supported media before writing any output.
        digest = hashlib.sha256(data).hexdigest()
        if digest in image_hashes:
            raise ValueError("Directions must not reuse the identical candidate image")
        image_hashes.add(digest)
        entries.append({"id": "candidate-" + str(n), "name": str(candidate["name"]),
                        "kind": "current-page", "summary": str(candidate.get("summary", "")),
                        "best_for": str(candidate.get("differences", "")),
                        "_image_bytes": data, "_render_label": kinds[kind]})
    return entries, str(raw["page"]), content


def render(entries, root=LIBRARY, page=None, approved_content=None):
    cards = []
    current = page is not None
    for number, entry in enumerate(entries, 1):
        esc = html.escape
        data = entry.get("_image_bytes")
        if data is None and entry.get("image_path"):
            data = resource(root, entry["image_path"]).read_bytes()
        if data is not None:
            alt = entry["name"] + ("：同一页正文的视觉候选" if current else "：原作者示例图，非你的内容")
            visual = '<img alt="{}" src="{}"><button type="button" data-zoom>放大查看</button>'.format(
                esc(alt, quote=True), image_data(data))
            label = entry.get("_render_label", "原作者参考图 · 含示例正文")
        else:
            visual = '<div class="recipe">文字风格方向<br><small>选定后，用你的正文制作可见样板</small></div>'
            label = "风格配方 · 暂无渲染图"
        message = ('我选择“' + entry["name"] + '”这版正文样板作为视觉方向，请据此整理风格规范。'
                   if current else '我喜欢“' + entry["name"] + '”这个方向，请用已确认的正文制作样板。')
        source = entry.get("source_repo", "本次正文候选")
        cards.append(
            '<article><h2>{}. {}</h2><p class="type">{}</p>{}'
            '<p>{}</p><p class="fit">{}</p>'
            '<button type="button" data-choose data-reply="{}">选择并复制回复</button>'
            '<details><summary>参考来源</summary><p>{}</p></details></article>'.format(
                number, esc(entry["name"]), esc(label), visual,
                esc(entry.get("summary") or ""), esc(entry.get("best_for") or ""),
                esc(message, quote=True), esc(source)))
    notices = []
    if not current:
        for license_file in sorted((root / "licenses").glob("*.txt")):
            notices.append("<pre>{}</pre>".format(html.escape(license_file.read_text(encoding="utf-8"))))
    client = Path(__file__).with_name("style_gallery_client.js").read_text(encoding="utf-8")
    intro = ("各方向表达同一页已确认的信息：" + page + "。上屏文字可按方向提炼，独有信息和关键条件保持一致。每个方向只展示一张候选图，不是整套 PPT。网页或图片草图尚不能证明最终 PPT 的排版和可编辑性。"
             if current else "这里展示的是原作者风格参考，不是你的 PPT 内容。示例中的人物、故事、数字与图表不能作为你的事实或数据。选定方向后，再用你已确认的正文做实际样板。")
    content_details = ""
    if approved_content:
        content_details = '<details><summary>查看本次共同使用的正文</summary><pre>{}</pre></details>'.format(
            html.escape("标题：{title}\n导语：{lead}\n正文：\n{body}".format(**approved_content)))
    layout = "compare" if len(entries) <= 3 else "catalog"
    return """<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>PPT 视觉方向对比</title><style>
*{box-sizing:border-box}body{margin:0;background:#f5f5f3;color:#202a32;font:16px/1.6 system-ui,sans-serif}
header,main,footer,.selection{max-width:1800px;margin:auto;padding:24px}header p{max-width:1080px}
h1{font-size:30px;margin:0 0 12px}h2{font-size:22px;margin:0}.type{font-size:13px;color:#596875}
main{display:grid;gap:20px;padding-top:0}.catalog{grid-template-columns:repeat(auto-fit,minmax(min(100%,440px),1fr))}
.compare{grid-template-columns:repeat(""" + str(len(entries)) + """,minmax(0,1fr));align-items:start}
article{background:white;border:1px solid #ddd;border-radius:10px;padding:18px;min-width:0}
article.selected{outline:3px solid #236447}img{width:100%;height:auto;display:block;border:1px solid #eee}
.recipe{padding:48px 24px;background:#f2f3f5;text-align:center}.recipe small,.fit,details{color:#53616d}
.fit{font-size:14px}footer{font-size:13px}pre{white-space:pre-wrap;overflow-wrap:anywhere}
button{font:inherit;cursor:pointer;padding:9px 14px;margin:8px 6px 8px 0;border:1px solid #75887c;border-radius:5px;background:#fff;color:#203f2f}
[data-choose]{background:#203f2f;color:#fff}button:focus-visible,textarea:focus-visible{outline:3px solid #487dbe}
textarea{width:100%;min-height:90px;font:inherit;padding:12px;border:1px solid #aab4ac;background:#fff}
dialog{width:min(96vw,1800px);max-height:96vh;padding:18px;border:1px solid #aaa;border-radius:8px}dialog::backdrop{background:#000a}
#zoom-content img{width:100%;max-height:82vh;object-fit:contain;border:0}
@media(max-width:900px){.compare{grid-auto-flow:column;grid-auto-columns:85vw;grid-template-columns:none;overflow-x:auto;scroll-snap-type:x proximity}.compare article{scroll-snap-align:start}}
</style></head><body><header><h1>PPT 视觉方向对比</h1><p>""" + html.escape(intro) + """</p>
<p>可以选一个方向，也可以上传喜欢的 PPT、PDF、截图，发送链接，或直接描述想要的感觉。不必局限于这些选项。</p>""" + content_details + '</header><main class="' + layout + '">' + "".join(cards) + """</main>
<section class="selection" aria-label="选择回复"><p id="selection-status" role="status">点击“选择并复制回复”，再回到对话粘贴发送；选择不会自动提交。</p>
<textarea id="selection-reply" readonly aria-label="可复制的选择回复"></textarea></section>
<dialog id="zoom" aria-label="放大候选图"><button type="button" id="close-zoom">关闭</button><div id="zoom-content"></div></dialog>
<footer>选中方向后，还可以调整图文主次、留白与信息密度。原作者示例图不是本次正文样板。实际生成后仍需逐页验收最终 PPTX。
<details><summary>开源来源与许可</summary>""" + "".join(notices) + "</details></footer><script>" + client + "</script></body></html>"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--list", action="store_true", help="list compact direction metadata")
    mode.add_argument("--ids", nargs="+", help="only these direction IDs, in this order")
    mode.add_argument("--candidates", type=Path, help="JSON: shared approved page and one rendered image per direction")
    mode.add_argument("--all", action="store_true", help="explicitly render the entire catalog")
    mode.add_argument("--check", action="store_true", help="verify resource paths and upstream checksums")
    parser.add_argument("--output", type=Path, help="output HTML (required for rendering)")
    args = parser.parse_args()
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
                selected, page, content = load_candidates(args.candidates)
                document = render(selected, page=page, approved_content=content)
            else:
                selected = entries if args.all else select(entries, args.ids)
                document = render(selected)
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(document, encoding="utf-8")
            print("Wrote {} ({} directions)".format(args.output, len(selected)))
    except (OSError, ValueError, KeyError) as exc:
        parser.exit(2, "ERROR: {}\n".format(exc))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

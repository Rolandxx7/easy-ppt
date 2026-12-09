#!/usr/bin/env python3
"""List bundled directions or render selected reference cards as offline HTML.

Examples:
    python scripts/render_style_gallery.py --list
    python scripts/render_style_gallery.py --ids sample-journal sample-editorial --output choices.html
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


def render(entries, root=LIBRARY):
    cards = []
    for number, entry in enumerate(entries, 1):
        esc = html.escape
        if entry.get("image_path"):
            data = resource(root, entry["image_path"]).read_bytes()
            if not data.startswith(b"\xff\xd8\xff"):
                raise ValueError("Expected JPEG sample: " + entry["id"])
            encoded = base64.b64encode(data).decode("ascii")
            visual = '<img alt="{}的原作者示例图，非你的内容" src="data:image/jpeg;base64,{}">'.format(
                esc(entry["name"], quote=True), encoded
            )
            label = "参考图 · 含示例正文"
        else:
            visual = '<div class="recipe">文字风格方向<br><small>选定后，用你的正文制作可见样板</small></div>'
            label = "风格配方 · 暂无渲染图"
        cards.append(
            '<article><h2>{}. {}</h2><p class="type">{}</p>{}'
            '<p>{}</p><p class="fit">{}</p>'
            '<details><summary>参考来源</summary><p>{} · MIT</p></details></article>'.format(
                number, esc(entry["name"]), label, visual,
                esc(entry.get("summary") or ""), esc(entry.get("best_for") or ""),
                esc(entry["source_repo"]),
            )
        )
    notices = []
    for license_file in sorted((root / "licenses").glob("*.txt")):
        notices.append("<pre>{}</pre>".format(html.escape(license_file.read_text(encoding="utf-8"))))
    return """<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>PPT 视觉方向参考</title><style>
*{box-sizing:border-box}body{margin:0;background:#f5f5f3;color:#202a32;font:16px/1.6 system-ui,sans-serif}
header,main,footer{max-width:1500px;margin:auto;padding:24px}header p{max-width:920px}
h1{font-size:30px;margin:0 0 12px}h2{font-size:22px;margin:0}.type{font-size:13px;color:#596875}
main{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,500px),1fr));gap:24px;padding-top:0}
article{background:white;border:1px solid #ddd;border-radius:10px;padding:22px;min-width:0}
img{width:100%;height:auto;display:block;border:1px solid #eee}.recipe{padding:48px 24px;background:#f2f3f5;text-align:center}
.recipe small,.fit,details{color:#53616d}.fit{font-size:14px}footer{font-size:13px}pre{white-space:pre-wrap;overflow-wrap:anywhere}
</style></head><body><header><h1>PPT 视觉方向参考</h1>
<p>这里展示的是风格参考，不是你的 PPT 内容。示例中的人物、故事、数字与图表仅用于展示排版，不能作为你的事实或数据。选定方向后，再用你已确认的正文做实际样板。</p>
<p>可以在对话中告诉我喜欢哪种，也可以上传喜欢的 PPT、PDF、截图，发送链接，或直接描述想要的感觉。不必局限于这些选项。</p>
</header><main>""" + "".join(cards) + """</main><footer>选中方向后，还可以调整图文主次、留白与信息密度。原作者示例图仅供视觉参考，不代表最终 PPT 的可编辑性或还原度。<details><summary>开源来源与许可</summary>""" + "".join(notices) + "</details></footer></body></html>"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--list", action="store_true", help="list compact direction metadata")
    mode.add_argument("--ids", nargs="+", help="only these direction IDs, in this order")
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

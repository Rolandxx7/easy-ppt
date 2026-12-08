#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Render the three-field outline.md as an editable, self-contained review page.

Usage:
    python scripts/render_outline_review.py <topic>/outline.md
    python scripts/render_outline_review.py <topic>/outline.md -o <topic>/outline-review.html

The HTML lets the user edit title, lead, and body in the browser and download the
revised manuscript as outline.md. It uses only Python's standard library.
"""

import argparse
import hashlib
import html
import json
import re
import sys
from pathlib import Path


PAGE_RE = re.compile(r"^##\s+(P\d+)\s*$")
FIELD_RE = re.compile(r"^(标题|导语|正文)：(.*)$")
FIELDS = {"标题": "title", "导语": "lead", "正文": "body"}


def parse_outline(text):
    title = "逐页文稿"
    pages = []
    current = None
    active = None

    def finish_page():
        if current is None:
            return
        for key in ("title", "lead", "body"):
            current[key] = "\n".join(current[key]).strip()
            if not current[key]:
                raise ValueError("{} 缺少必填字段：{}".format(current["id"], key))
        pages.append(current.copy())

    for line_no, line in enumerate(text.splitlines(), 1):
        page_match = PAGE_RE.match(line.strip())
        if page_match:
            finish_page()
            current = {"id": page_match.group(1), "title": [], "lead": [], "body": []}
            active = None
            continue

        if current is None:
            if line.startswith("# "):
                title = line[2:].strip() or title
            continue

        field_match = FIELD_RE.match(line)
        if field_match:
            label, value = field_match.groups()
            active = FIELDS[label]
            if value.strip():
                current[active].append(value.strip())
            continue

        if line.strip() == "---":
            continue
        if active == "body":
            current[active].append(line.rstrip())
        elif line.strip():
            raise ValueError(
                "第 {} 行：正文之前只能出现标题、导语、正文三个字段。".format(line_no)
            )

    finish_page()
    if not pages:
        raise ValueError("没有找到页面。每页请使用 ## P1、## P2 等标题。")
    return title, pages


def render_html(deck_title, pages, source_path):
    escaped_title = html.escape(deck_title)
    snapshot = json.dumps([deck_title, pages], ensure_ascii=False, sort_keys=True)
    digest = hashlib.sha256(snapshot.encode("utf-8")).hexdigest()[:16]
    cards = []
    for index, page in enumerate(pages, 1):
        title = html.escape(page["title"])
        lead = html.escape(page["lead"])
        body = html.escape(page["body"])
        cards.append(
            '<article class="slide-card" data-page="{}">'
            '<div class="page-index">第 {} 页 <span>{}</span></div>'
            '<label class="field-title">标题'
            '<textarea data-field="title" rows="2" spellcheck="false">{}</textarea>'
            '</label>'
            '<label class="field-lead">导语'
            '<textarea data-field="lead" rows="2" spellcheck="false">{}</textarea>'
            '</label>'
            '<label class="field-body">正文'
            '<textarea data-field="body" rows="5" spellcheck="false">{}</textarea>'
            '</label>'
            '</article>'.format(page["id"], index, page["id"], title, lead, body)
        )

    page_markup = "\n".join(cards)
    title_json = json.dumps(deck_title, ensure_ascii=False).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    return """<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}｜逐页文稿审阅</title>
<style>
:root {{ color-scheme: light; --ink:#172b4d; --muted:#65758b; --line:#d9e1eb; --accent:#1765c1; }}
* {{ box-sizing:border-box; }}
body {{ margin:0; background:#f3f6fa; color:var(--ink); font:16px/1.55 -apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif; }}
header {{ position:sticky; top:0; z-index:2; padding:16px max(20px,calc((100vw - 1000px)/2)); background:#fff; border-bottom:1px solid var(--line); display:flex; gap:16px; align-items:center; justify-content:space-between; }}
h1 {{ margin:0; font-size:20px; }}
.actions {{ display:flex; gap:10px; align-items:center; }}
button {{ border:0; border-radius:8px; padding:10px 15px; background:var(--accent); color:#fff; font-size:14px; font-weight:650; cursor:pointer; }}
.hint {{ max-width:1000px; margin:18px auto 8px; padding:0 20px; color:var(--muted); font-size:14px; }}
main {{ max-width:1000px; margin:0 auto; padding:8px 20px 56px; }}
.slide-card {{ margin:16px 0 24px; padding:24px 30px 28px; background:#fff; border:1px solid var(--line); border-radius:14px; box-shadow:0 5px 20px #1831530c; }}
.page-index {{ margin-bottom:16px; color:var(--muted); font-size:13px; font-weight:650; letter-spacing:.04em; }}
.page-index span {{ margin-left:8px; color:#95a3b5; }}
label {{ display:block; margin-top:14px; color:var(--muted); font-size:12px; font-weight:700; letter-spacing:.08em; text-transform:uppercase; }}
textarea {{ display:block; width:100%; margin-top:6px; padding:8px 10px; border:1px solid transparent; border-radius:7px; background:#fff; color:var(--ink); font:inherit; letter-spacing:normal; text-transform:none; resize:vertical; }}
textarea:hover,textarea:focus {{ border-color:#b9cce2; outline:none; background:#fbfdff; }}
.field-title textarea {{ font-size:25px; font-weight:750; line-height:1.35; }}
.field-lead textarea {{ font-size:17px; color:#39516c; }}
.field-body textarea {{ min-height:150px; white-space:pre-wrap; }}
#status {{ color:var(--muted); font-size:12px; }}
@media(max-width:650px) {{ header {{ align-items:flex-start; flex-direction:column; }} .slide-card {{ padding:18px; }} }}
@media print {{ header {{ position:static; }} .actions,.hint {{ display:none; }} body {{ background:#fff; }} .slide-card {{ box-shadow:none; break-inside:avoid; }} }}
</style>
</head>
<body>
<header><h1>{title}｜逐页文稿</h1><div class="actions"><span id="status">可直接编辑；修改会保存在当前浏览器</span><button id="download">下载修改稿</button></div></header>
<p class="hint">看看每页要放的文字是否合适：标题是这一页讲什么，导语是一句话重点，正文是具体内容。想调整的地方直接在对话里告诉我即可；也可以在这里修改后下载，把修改稿发回对话。内容确定后，我们再一起选 PPT 的样子。</p>
<main>{cards}</main>
<script>
const storageKey = "ppt-outline-review-{digest}";
const original = {title_json};
const slides = Array.from(document.querySelectorAll(".slide-card"));
function currentData() {{
  return slides.map(card => ({{
    id: card.dataset.page,
    title: card.querySelector('[data-field="title"]').value.trim(),
    lead: card.querySelector('[data-field="lead"]').value.trim(),
    body: card.querySelector('[data-field="body"]').value.replace(/\\r\\n/g,"\\n").trim()
  }}));
}}
try {{
  const saved = JSON.parse(localStorage.getItem(storageKey) || "null");
  if (saved && saved.length === slides.length) saved.forEach((p,i) => {{
    for (const key of ["title","lead","body"]) slides[i].querySelector('[data-field="'+key+'"]').value = p[key];
  }});
}} catch (_) {{}}
slides.forEach(card => card.addEventListener("input", () => {{
  try {{ localStorage.setItem(storageKey, JSON.stringify(currentData())); }} catch (_) {{}}
  document.getElementById("status").textContent = "修改已保存在当前浏览器";
}}));
document.getElementById("download").addEventListener("click", () => {{
  const lines = ["# " + original, ""];
  currentData().forEach((p,i) => {{
    lines.push("## " + p.id, "标题：" + p.title, "导语：" + p.lead, "正文：", p.body, "");
    if (i < slides.length - 1) lines.push("---", "");
  }});
  const blob = new Blob([lines.join("\\n")], {{type:"text/markdown;charset=utf-8"}});
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a"); a.href=url; a.download="outline.md"; a.click();
  URL.revokeObjectURL(url);
}});
</script>
</body>
</html>""".format(title=escaped_title, cards=page_markup, digest=digest, title_json=title_json)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("outline", help="three-field outline.md")
    parser.add_argument("-o", "--output", help="review HTML path (default: next to outline.md)")
    args = parser.parse_args()
    source = Path(args.outline)
    if not source.is_file():
        print("ERROR: outline not found: {}".format(source), file=sys.stderr)
        return 2
    try:
        title, pages = parse_outline(source.read_text(encoding="utf-8"))
        output = Path(args.output) if args.output else source.with_name("outline-review.html")
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(render_html(title, pages, str(source.resolve())), encoding="utf-8")
    except (OSError, ValueError) as exc:
        print("ERROR: {}".format(exc), file=sys.stderr)
        return 2
    print("Wrote {} ({} slides)".format(output, len(pages)))
    return 0


if __name__ == "__main__":
    sys.exit(main())

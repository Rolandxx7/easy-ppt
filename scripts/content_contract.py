"""Shared three-field / legacy outline parsing and text normalization (standard library only)."""

import re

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


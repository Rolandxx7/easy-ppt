"""One Markdown design source; JSON remains a compatible internal input.

Markdown prose records rationale for visual review. Explicit fenced blocks carry
the executable global style and pages; arbitrary prose is never silently treated
as an executable layout. No separately maintained content.json is required.
"""
import copy
import json
import re
from pathlib import Path

from .contract import read_json, write_json

BLOCK = re.compile(r'^```(easy-ppt-deck|easy-ppt-style|easy-ppt-page)[ \t]*\r?\n(.*?)^```[ \t]*$', re.M | re.S)


def _blocks(text):
    result = []
    for match in BLOCK.finditer(text):
        try:
            value = json.loads(match[2])
        except json.JSONDecodeError as exc:
            raise ValueError(match[1] + ' JSON 无效：' + str(exc)) from exc
        if not isinstance(value, dict):
            raise ValueError(match[1] + ' 须为 JSON 对象')
        result.append((match, value))
    return result


def style_config(value, base):
    if not isinstance(value, str):
        return copy.deepcopy(value)
    text = (Path(base) / value).read_text(encoding='utf-8-sig')
    styles = [v for m, v in _blocks(text) if m[1] == 'easy-ppt-style']
    if len(styles) != 1:
        raise ValueError('style.md 必须含且仅含一个 easy-ppt-style JSON 块')
    return styles[0]


def read_input(path):
    path = Path(path)
    if path.suffix.lower() not in ('.md', '.markdown'):
        return read_json(path)
    blocks = _blocks(path.read_text(encoding='utf-8-sig'))
    metadata = [v for m, v in blocks if m[1] == 'easy-ppt-deck']
    styles = [v for m, v in blocks if m[1] == 'easy-ppt-style']
    pages = [v for m, v in blocks if m[1] == 'easy-ppt-page']
    if len(metadata) != 1 or len(styles) != 1 or not pages:
        raise ValueError('完整 style.md 需要一个 easy-ppt-deck、一个 easy-ppt-style，以及逐页 easy-ppt-page；旧风格文件仍可由 JSON 引用')
    raw = copy.deepcopy(metadata[0])
    if raw.get('version') != 3 or 'pages' in raw or 'style' in raw:
        raise ValueError('easy-ppt-deck 使用 version:3；style 与 pages 只在各自代码块维护')
    ids = [p.get('id') for p in pages]
    if any(not isinstance(pid, str) or not re.fullmatch(r'P[1-9]\d*', pid) for pid in ids) or len(set(ids)) != len(ids):
        raise ValueError('easy-ppt-page 的 id 须有效且不重复')
    raw.update(style=styles[0], pages=pages)
    return raw


def _fence(kind, value):
    return '```' + kind + '\n' + json.dumps(value, ensure_ascii=False, indent=2) + '\n```'


def render_document(raw, base, introduction=None):
    metadata = {k: v for k, v in raw.items() if k not in ('style', 'pages')}
    style = style_config(raw.get('style', {'language': 'editorial', 'density': 'comfortable'}), base)
    parts = [introduction or '# 本稿设计规范\n\n记录实际确认的全局文字方案；模型据此自主逐页设计，并用最终 PPTX 的实际渲染核对。',
             '## 项目绑定\n\n' + _fence('easy-ppt-deck', metadata),
             '## 全局视觉参数\n\n' + _fence('easy-ppt-style', style)]
    for page in raw['pages']:
        parts.append('## ' + page['id'] + '\n\n' + _fence('easy-ppt-page', page))
    return '\n\n'.join(parts) + '\n'


def write_input(path, raw, introduction=None):
    """Update executable blocks in place, retaining the model's design rationale."""
    path = Path(path)
    if path.suffix.lower() not in ('.md', '.markdown'):
        write_json(path, raw)
        return
    if not path.exists():
        text = render_document(raw, path.parent, introduction)
    else:
        text = path.read_text(encoding='utf-8-sig')
        previous = read_input(path)
        if [p['id'] for p in previous['pages']] != [p['id'] for p in raw['pages']]:
            raise ValueError('页面安排已变化，请明确编辑 style.md 的逐页章节后再更新；不覆盖已有设计说明')
        pages = {p['id']: p for p in raw['pages']}
        replacements = []
        for match, value in _blocks(text):
            kind = match[1]
            if kind == 'easy-ppt-deck':
                value = {k: v for k, v in raw.items() if k not in ('style', 'pages')}
            elif kind == 'easy-ppt-style':
                value = style_config(raw['style'], path.parent)
            else:
                value = pages[value['id']]
            replacements.append((match.start(), match.end(), _fence(kind, value)))
        for start, end, replacement in reversed(replacements):
            text = text[:start] + replacement + text[end:]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8')

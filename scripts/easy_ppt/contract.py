"""Read manuscript units without rewriting punctuation or spacing."""
import hashlib
import json
import re
from pathlib import Path


def digest(value):
    raw = value if isinstance(value, bytes) else json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode('utf-8')
    return hashlib.sha256(raw).hexdigest()


def read_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def write_json(path, value):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def source_units(path):
    """Flexible page manuscript; legacy title/lead/body labels remain supported.

    A title may be in ## P1 Heading or 标题：. Unlabelled paragraphs, bullets and
    table rows are body units. Leads are optional; no empty field is synthesized.
    ``配图：`` is an image brief for the host, not on-screen copy: it is stored as
    ``P1.image`` and never becomes a body unit.
    """
    text = Path(path).read_text(encoding='utf-8-sig')
    units, page, field, body = {}, None, None, 0
    for line in text.splitlines():
        m = re.match(r'^##\s+P(\d+)\b\s*(.*)$', line)
        if m:
            page, field, body = 'P' + m[1], 'body', 0
            heading=m[2].strip()
            if heading:
                units[page+'.title']=heading
            continue
        if not page:
            continue
        m = re.match(r'^\s*(?:\*\*)?(标题|导语|正文|配图)(?:\*\*)?\s*[：:]\s*(.*)$', line)
        if m:
            field = {'标题': 'title', '导语': 'lead', '正文': 'body', '配图': 'image'}[m[1]]
            line = m[2]
        else:
            field='body'
        line = re.sub(r'^\s*[-*]\s+', '', line).strip()
        if re.fullmatch(r'[-*_]{3,}', line) or re.fullmatch(r'\|?\s*:?-{3,}.*', line):
            continue
        if line:
            if field == 'body':
                body += 1
                key = '%s.body.%d' % (page, body)
            else:
                key = '%s.%s' % (page, field)
            if key in units:
                raise ValueError('重复文稿字段: ' + key)
            units[key] = line
    if not units:
        raise ValueError('文稿需按 ## P1、## P2 分页；标题与导语均可按内容省略')
    return units

def numbers(text):
    return set(re.findall(r'(?<![\dA-Za-z_.])[-+]?\d+(?:[.,]\d+)*(?:%|％)?', text))


def check_coverage(page, units, visible):
    pid = page['id']
    # Image briefs are instructions to the host, not information that must appear on screen.
    expected = {k for k in units if k.split('.')[0] == pid and not k.endswith('.image')}
    refs = set()
    def walk(x):
        if isinstance(x, dict):
            for key, value in x.items():
                if key=='design' or key.startswith('_'):continue  # Intent metadata is not on-screen information.
                if key == 'source':
                    if not isinstance(value, list):
                        raise ValueError(pid + ': source 必须为数组')
                    refs.update(value)
                else:
                    walk(value)
        elif isinstance(x, list):
            for item in x:
                walk(item)
    walk(page)
    refs.update(k for k in (pid + '.title', pid + '.lead') if k in units)
    if refs != expected:
        raise ValueError('%s: 来源映射缺失 %s / 越页或未知 %s' % (pid, sorted(expected - refs), sorted(refs - expected)))
    missing = numbers('\n'.join(units[k] for k in expected)) - numbers(visible)
    if missing:
        raise ValueError(pid + ': 上屏内容缺少原稿数值 ' + ', '.join(sorted(missing)))
    for phrase in page.get('protected', []):
        if phrase not in '\n'.join(units[k] for k in expected) or phrase not in visible:
            raise ValueError(pid + ': 逐字保留短语发生变化: ' + phrase)

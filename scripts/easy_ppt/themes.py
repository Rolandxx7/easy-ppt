"""Executable tokens; semantic layouts are independent of theme."""
import os
import re
import struct
from importlib.metadata import version
import subprocess
from pathlib import Path
from .process import run_tool
from .contract import read_json, digest

ROOT = Path(__file__).resolve().parents[2]


def _families_in_font_file(path):
    """Family names (name IDs 1 and 16) from a TrueType/OpenType file's name table.

    Only the header, the table directory and the name table are read, so scanning a
    system font folder stays cheap. Collections (.ttc) report their first face, which is
    the regular family PowerPoint addresses by name.
    """
    with open(path, 'rb') as handle:
        head = handle.read(12)
        if len(head) < 12:
            return set()
        offset = struct.unpack('>I', head[4:8])[0] if head[:4] in (b'ttcf', b'OTTC') else 0
        handle.seek(offset)
        if handle.read(4) != head[:4]:
            return set()
        count = struct.unpack('>H', handle.read(2))[0]
        handle.seek(offset + 12)  # skip searchRange/entrySelector/rangeShift
        directory = handle.read(16 * count)
        for i in range(count):
            tag, _, start, length = struct.unpack('>4sIII', directory[16 * i:16 * i + 16])
            if tag != b'name':
                continue
            handle.seek(offset + start)
            table = handle.read(length)
            # name table header: format(u16), count(u16), stringOffset(u16)
            records, string_offset = struct.unpack('>HH', table[2:6])
            out = set()
            for j in range(records):
                platform, _, _, name_id, size, pos = struct.unpack('>HHHHHH', table[6 + 12 * j:18 + 12 * j])
                if name_id not in (1, 16) or platform != 3 or size > 256:
                    continue
                try:
                    value = table[string_offset + pos:string_offset + pos + size].decode('utf-16-be').strip()
                except UnicodeDecodeError:
                    continue
                if value and not value.startswith('@'):  # @-prefixed faces are vertical-only
                    out.add(value)
            return out
    return set()


def _font_file_families(directories):
    names = set()
    for directory in directories:
        try:
            entries = sorted(os.scandir(directory), key=lambda e: e.name)
        except OSError:
            continue
        for entry in entries:
            if entry.name.lower().endswith(('.ttf', '.ttc', '.otf')) and entry.is_file():
                try:
                    names.update(_families_in_font_file(entry.path))
                except (OSError, ValueError, struct.error):
                    continue
    return names


def available_fonts():
    names = set()
    try:
        result = run_tool(['fc-list', '--format=%{family}\n'], text=True, timeout=8)
        for line in result.stdout.splitlines():
            names.update(line.split(','))
    except (OSError, subprocess.SubprocessError):
        pass
    # Fontconfig on macOS often omits system fonts; these are shipped system faces.
    if Path('/System/Library/Fonts/STHeiti Light.ttc').exists():
        names.add('Heiti SC')
    if Path('/System/Library/Fonts/Supplemental/Songti.ttc').exists():
        names.add('Songti SC')
    if os.name == 'nt':
        # There is no fc-list here, and naming only YaHei used to make every deck
        # single-font: read the installed font files themselves instead.
        windir = Path(os.environ.get('WINDIR', 'C:/Windows'))
        folders = [windir / 'Fonts']
        local = os.environ.get('LOCALAPPDATA')
        if local:
            folders.append(Path(local) / 'Microsoft' / 'Windows' / 'Fonts')
        names.update(_font_file_families(folders))
        if (windir / 'Fonts/msyh.ttc').exists():
            names.add('Microsoft YaHei')
    return names


def load_theme(spec):
    if isinstance(spec, str):
        spec = {'id': spec}
    if not isinstance(spec, dict) or set(spec) - {'id', 'overrides'}:
        raise ValueError('theme 仅接受 id 与 overrides')
    name = spec.get('id', 'journal')
    if name not in ('journal', 'drafting', 'poster'):
        raise ValueError('未知主题: ' + name)
    result = read_json(ROOT / 'assets/themes' / (name + '.json'))
    overrides = spec.get('overrides', {})
    if set(overrides) - (set(result) | {'font'}):
        raise ValueError('未知主题 token: ' + ', '.join(set(overrides) - (set(result) | {'font'})))
    result.update(overrides)
    for key in ('background', 'ink', 'muted', 'accent', 'panel', 'rule'):
        if not isinstance(result[key], str) or len(result[key]) != 6 or any(c not in '0123456789abcdefABCDEF' for c in result[key]):
            raise ValueError('颜色须为六位十六进制: ' + key)
    for key in ('title_px', 'body_px', 'label_px', 'cover_size_px'):
        if not isinstance(result[key], (int, float)) or isinstance(result[key], bool) or not 18 <= result[key] <= 88:
            raise ValueError('字号 token 超出可读范围: ' + key)
    if any(type(result[k]) is not bool for k in ('title_bold', 'header_rule')):
        raise ValueError('title_bold/header_rule 须为布尔值')
    if type(result['rule_px']) not in (int, float) or not 0.5 <= result['rule_px'] <= 8:
        raise ValueError('rule_px 须为 0.5–8')
    names = available_fonts()
    candidates = result.pop('font_candidates')
    requested = result.get('font')
    if requested and requested not in names:
        raise ValueError('指定字体未检测到，先选择并说明实际可用替代字体: ' + requested)
    chosen = requested or next((n for n in candidates if n in names), None)
    if not chosen:
        raise ValueError('未检测到候选中文字体；请在 theme.overrides.font 指定已安装字体')
    result['font'] = chosen
    result['font_resolution'] = {'requested': requested, 'chosen': chosen, 'candidates': candidates}
    return result


def runtime_hash():
    paths = sorted((ROOT / 'scripts/easy_ppt').glob('*.py')) + sorted((ROOT / 'scripts/vendor').glob('*.py'))
    return digest({'code': {str(p.relative_to(ROOT)): digest(p.read_bytes()) for p in paths},
                   'dependencies': {name: version(name) for name in ('python-pptx', 'Pillow')}})


# Family-name fragments of faces that ship Chinese glyphs. A display face chosen for
# its numerals or Latin (Bahnschrift, Arial Black, Barlow) has no Chinese glyphs; if it
# is also written as the East Asian typeface, PowerPoint silently substitutes a default
# CJK face and the deck loses its chosen Chinese font on exactly its most visible text.
CJK_FONT_HINTS = ('yahei', 'hei', 'song', 'sun', 'kai', 'fang', 'dengxian', 'ming', 'cjk', 'source han', 'pingfang',
                  'hiragino', 'ms gothic', 'yu gothic', 'yugothic', 'malgun', 'meiryo', 'gulim', 'dotum', 'misans',
                  'mi sans', 'harmonyos', '黑', '宋', '楷', '仿', '等线', '思源', '方正')
_CJK_TEXT = re.compile('[\u3000-\u303f\u3400-\u9fff\uf900-\ufaff\uff00-\uffef]')


def covers_cjk(name):
    lowered = str(name or '').lower()
    return any(hint in lowered for hint in CJK_FONT_HINTS)


def ea_font_for(font, text, fallback):
    """East Asian typeface for a run: ``fallback`` when ``font`` has no Chinese glyphs."""
    if fallback and fallback != font and covers_cjk(fallback) and not covers_cjk(font) and _CJK_TEXT.search(str(text)):
        return fallback
    return None

"""Executable tokens; semantic layouts are independent of theme."""
import os
from importlib.metadata import version
import subprocess
from pathlib import Path
from .process import run_tool
from .contract import read_json, digest

ROOT = Path(__file__).resolve().parents[2]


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
    if os.name == 'nt' and Path(os.environ.get('WINDIR', 'C:/Windows'), 'Fonts/msyh.ttc').exists():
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

"""Executable visual languages adapted from pinned slide-maker manifests."""
import re
from pathlib import Path
from .contract import read_json, digest
from .themes import ROOT, load_theme, available_fonts
from .document import style_config
from vendor.slide_maker_contrast import _contrast

LIBRARY=ROOT/'assets/design-library/slide-maker'
LANGUAGES={'editorial':('editorial','journal','杂志排版：衬线焦点、开放分栏、引语与大图'),
           'blueprint':('drafting','drafting','技术图纸：线序、对齐轨道、步骤与责任分区'),
           'signal':('poster','poster','重点海报：大字与数字、非对称主次、克制色面')}


def load_style(value,base):
    value=style_config(value,base)
    if not isinstance(value,dict) or set(value)-{'language','density','ground','overrides','process_view','page_defaults','roles','motif'}:
        raise ValueError('style 仅接受 language/density/ground/overrides/process_view/page_defaults/roles/motif')
    if 'motif' in value:
        from .visual_discipline import normalize_motif
        try: normalize_motif(value['motif'])
        except ValueError as exc: raise ValueError('style.motif: '+str(exc))
    language=value.get('language','editorial')
    if language not in LANGUAGES:raise ValueError('未知视觉语言: '+str(language))
    if value.get('density','comfortable') not in ('comfortable','dense'):raise ValueError('density 仅为 comfortable/dense')
    upstream,base_theme,_=LANGUAGES[language]
    manifest=read_json(LIBRARY/(upstream+'.json'))
    ground=value.get('ground','light')
    if ground not in manifest['grounds']:raise ValueError('该语言不支持 ground='+ground)
    source=manifest['grounds'][ground];palette=source['palette'];typ=manifest['type']
    overrides=value.get('overrides',{})
    allowed={'background','ink','muted','accent','panel','rule','title_px','body_px','label_px','rule_px','font','display_font','series'}
    if not isinstance(overrides,dict) or set(overrides)-allowed:raise ValueError('style.overrides 含未知 token')
    tokens={'background':palette['ground'],'ink':palette['ink'],'muted':palette['mute'],
            'accent':palette['text_accents'][0],'panel':palette['panel'],'rule':source['roles']['rule'],
            'title_px':min(48,max(38,typ['title'][0]*.8)),
            'body_px':25 if value.get('density')!='dense' else 23,
            'label_px':29 if language!='signal' else 33,'header_rule':language=='blueprint','title_bold':bool(typ['title'][2])}
    tokens.update({k:v for k,v in overrides.items() if k not in ('display_font','series')})
    theme=load_theme({'id':base_theme,'overrides':tokens})
    names=available_fonts()
    def face(kind):
        candidates=(['Songti SC','Noto Serif CJK SC'] if kind=='serif' else [])+['Microsoft YaHei','Heiti SC','Noto Sans CJK SC','WenQuanYi Zen Hei']
        return next((x for x in candidates if x in names),theme['font'])
    if 'font' not in overrides:theme['font']=face(manifest['look']['ea']['body'])
    theme['display_font']=overrides.get('display_font') or overrides.get('font') or face(manifest['look']['ea']['display'])
    if theme['display_font'] not in names:raise ValueError('显示字体未安装: '+theme['display_font'])
    theme['font_resolution']['chosen']=theme['font'];theme['font_resolution']['display']=theme['display_font']
    theme['series']=overrides.get('series',source['roles']['series'])
    if not isinstance(theme['series'],list) or not 1<=len(theme['series'])<=8 or any(not isinstance(c,str) or not re.fullmatch('[A-Fa-f0-9]{6}',c) for c in theme['series']):raise ValueError('series 须为1–8个六位颜色')
    if _contrast(theme['ink'],theme['background'])<4.5 or _contrast(theme['muted'],theme['background'])<4.5:raise ValueError('正文/辅助文字与背景对比不足4.5，请调整 style token')
    if _contrast(theme['accent'],theme['background'])<3:raise ValueError('强调色与背景对比不足3，请调整 style token')
    theme['secondary']=theme['series'][1%len(theme['series'])]
    theme['on_accent']=max(('FFFFFF',theme['ink'],'141414'),key=lambda c:_contrast(c,theme['accent']))
    theme['surface_ink']=max(('FFFFFF',theme['ink']),key=lambda c:_contrast(c,theme['panel']))
    design={'language':language,'density':value.get('density','comfortable'),'skin':manifest['skin'],
            'source':{'manifest':upstream,'manifest_sha256':digest((LIBRARY/(upstream+'.json')).read_bytes()),
                      'layout_sha256':digest((LIBRARY/'image-layouts.json').read_bytes())},'style_sha256':digest({'language':language,'density':value.get('density','comfortable'),'ground':ground,'overrides':overrides})}
    if 'process_view' in value:
        if value['process_view'] not in ('auto', 'outcome'):
            raise ValueError('process_view 仅接受 auto/outcome')
        if value['process_view'] == 'outcome':
            design['process_view'] = 'outcome'
            design['style_sha256'] = digest([design['style_sha256'], 'outcome'])
    theme['design']=design
    from .page_style import validate_tokens,ROLES
    defaults=validate_tokens(value.get('page_defaults',{}),'page_defaults')
    roles=value.get('roles',{})
    if not isinstance(roles,dict) or set(roles)-ROLES:raise ValueError('roles 仅接受 cover/content/section/ending')
    theme['page_style_config']={'defaults':defaults,'roles':{k:validate_tokens(v,'roles.'+k) for k,v in roles.items()}}
    design['style_sha256']=digest([design['style_sha256'],theme['page_style_config']])
    return theme


def style_document(language):
    import json
    if language not in LANGUAGES:raise ValueError('未知视觉语言')
    return '# 本次视觉方案\n\n'+LANGUAGES[language][2]+'。依据本稿选用，标题和导语按需；图形对应实际关系，不能为布局改事实。\n\n```easy-ppt-style\n'+json.dumps({'language':language,'density':'comfortable'},ensure_ascii=False,indent=2)+'\n```\n\n此 JSON 块是唯一执行参数；上方文字解释方向。具体参考、文字全局方案与实际选择由智能体补充；样板仅在用户明确要求时制作。\n'

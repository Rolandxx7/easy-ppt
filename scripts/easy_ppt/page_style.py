"""Resolve global -> role -> explicit page styles before layout and writing."""
import copy
import math
import re
from .themes import available_fonts
from vendor.slide_maker_contrast import _contrast

COLORS={'background','ink','muted','accent','panel','rule'}
SIZES={'title_px':(18,160),'body_px':(18,48),'label_px':(18,80),'lead_px':(18,48),
       'footer_px':(12,28),'footer_height':(24,120),'title_gap':(0,80),'lead_gap':(0,80)}
TOKENS=COLORS|set(SIZES)|{'font','display_font','margins','footer','header_rule','title_bold'}
ROLES={'cover','content','section','ending'}

def validate_tokens(value, context='page_style', component=False):
    allowed=TOKENS if not component else COLORS|{'font','display_font','body_px','label_px','title_px','title_bold'}
    if not isinstance(value,dict) or set(value)-allowed:raise ValueError(context+': 未知样式参数')
    for key,val in value.items():
        if key in COLORS and (not isinstance(val,str) or not re.fullmatch('[A-Fa-f0-9]{6}',val)):
            raise ValueError(context+'.'+key+': 须为六位 HEX')
        if key in SIZES:
            lo,hi=SIZES[key]
            if type(val) not in (int,float) or not math.isfinite(val) or not lo<=val<=hi:
                raise ValueError(context+'.'+key+': 超出有效范围')
        if key in ('footer','header_rule','title_bold') and type(val) is not bool:raise ValueError(context+'.'+key+': 须为布尔值')
        if key=='margins' and (not isinstance(val,list) or len(val)!=4 or any(type(v) not in (int,float) or not math.isfinite(v) or not 0<=v<=320 for v in val)):
            raise ValueError(context+': margins 按上、右、下、左提供四个0–320px数值')
        if key in ('font','display_font') and (not isinstance(val,str) or val not in available_fonts()):
            raise ValueError(context+': 字体未安装 '+str(val))
    return copy.deepcopy(value)

def finish(style, context):
    for key in ('ink','muted'):
        if _contrast(style[key],style['background'])<4.5:raise ValueError(context+': '+key+' 与本页背景对比不足4.5')
    if _contrast(style['accent'],style['background'])<3:raise ValueError(context+': 强调色与本页背景对比不足3')
    style['on_accent']=max(('FFFFFF',style['ink'],'141414'),key=lambda c:_contrast(c,style['accent']))
    style['surface_ink']=max(('FFFFFF',style['ink']),key=lambda c:_contrast(c,style['panel']))
    style.setdefault('display_font',style['font'])
    return style

def resolve_page_style(theme,page):
    result=copy.deepcopy(theme); config=result.pop('page_style_config',{})
    language=result.get('design',{}).get('language','editorial')
    result.update(margins=[44,64,66,64],footer=True,footer_px=19 if language=='signal' else 18 if language=='blueprint' else 16,footer_height=40,title_gap=16,lead_px=24,lead_gap=22)
    result.update(validate_tokens(config.get('defaults',{}),'全局页面参数'))
    role=page.get('role','cover' if page.get('composition')=='auto-cover' else 'content')
    if role not in ROLES:raise ValueError(page['id']+': 未知页面角色 '+str(role))
    if role in ('cover','section','ending'):
        result.update(title_px=76 if language=='signal' else 58,lead_px=29)
        if page.get('composition')=='auto-cover':
            if language=='editorial':
                from .design_style import LIBRARY
                from .contract import read_json
                l,t,w,h=read_json(LIBRARY/'image-layouts.json')['editorial']['cover']['land']['col_noimg']
                margins=[t*720,(1-l-w)*1280,66,l*1280]
            else:margins=[142,172,66,88] if language=='blueprint' else [118,96,66,64]
            if page.get('design',{}).get('layout')=='cover-center':margins[1]=margins[3]=64
            result['margins']=margins
    result.update(validate_tokens(config.get('roles',{}).get(role,{}),'角色 '+role))
    result.update(validate_tokens(page.get('page_style',{}),page['id']+'.page_style'))
    result['page_role']=role
    return finish(result,page['id'])

def component_style(style,overrides):
    result=copy.deepcopy(style); result.update(validate_tokens(overrides,'组件样式',component=True))
    return finish(result,'组件样式')

def frame_area(style):
    top,right,bottom,left=style.get('margins',[44,64,66,64])
    end=720-bottom
    if style.get('footer',True):end=min(end,720-style.get('footer_height',40)-26)
    if 1280-left-right<=0 or end-top<=0:raise ValueError('本页边距与页脚未留下有效区域')
    return left,top,1280-left-right,end-top


def body_area(style,title='',lead=''):
    """Measured page frame, shared by drawing and source-based region checks."""
    from .design import height
    x,y,w,h=frame_area(style);bottom=y+h
    if title:y+=height(title,w-12,style['title_px'])+style.get('title_gap',16)
    if lead:y+=height(lead,w-4,style.get('lead_px',24))+style.get('lead_gap',22)
    else:y+=18
    if style.get('header_rule',False):y+=26
    if bottom-y<32:raise ValueError('标题与边距未给正文留下有效空间')
    return x,y,w,bottom-y

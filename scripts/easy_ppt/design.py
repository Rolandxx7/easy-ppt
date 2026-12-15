"""Content-driven native design library with measured layout selection.

The language adapter consumes pinned upstream palette/type/skin and image-layout
fractions. Relationship layouts remain explicit and never change the facts to fit.
"""
import math
from .contract import read_json
from .design_style import LIBRARY
from .visuals import shape,icon,tint

KINDS=('cover','claim','points','pairs','steps','cycle','alternatives','merge','routes','chart','table','evidence','metrics','timeline','diagram','compose','canvas')
COMPOSITIONS={'auto-'+k: {'cover':'cover','claim':'statement','points':'parallel','pairs':'comparison','steps':'process',
 'cycle':'feedback','alternatives':'choice','merge':'merge','routes':'routes','chart':'chart','table':'table',
 'evidence':'image_text','metrics':'parallel','timeline':'process','diagram':'diagram','compose':'composition','canvas':'canvas'}[k] for k in KINDS}


def height(text,w,size):
    from .layout import estimated_lines
    return estimated_lines(text,max(1,w-4),size)*size*1.22+6 if text else 0


def text(s,ident,value,x,y,w,size=None,color='ink',bold=False,role='body',h=None,align=None):
    size=size or s.theme['body_px'];h=h or height(value,w,size)
    if not value:return 0
    node=s.text(ident,str(value),x,y,w,h,size,color,bold,**({'align':align} if align else {}))
    if role=='display':
        from .themes import ea_font_for
        node['font']=s.theme['display_font']
        node['ea_font']=ea_font_for(node['font'],value,s.theme['font'])
    return h


def need(s,item,w,icon_space=None,label_size=None):
    if icon_space is None:icon_space=48 if item.get('icon') else 0
    return icon_space+height(item.get('label',''),w,label_size or s.theme['label_px'])+(12 if item.get('detail') else 0)+height(item.get('detail',''),w,s.theme['body_px'])


def block(s,ident,item,x,y,w,h,label_color='ink',mark=None,icon_space=None,label_size=None):
    if mark is None:mark=item.get('icon')
    if icon_space is None:icon_space=48 if mark else 0
    required=need(s,item,w,icon_space,label_size)
    if required>h+.01:raise ValueError(s.page['id']+'.'+ident+': 内容超过可读空间；保留事实并提炼 label/detail，或选择合适关系；不会吞字或缩小字号')
    if mark:
        icon(s,ident+'.icon',mark,x,y,32)
    y+=icon_space
    used=text(s,ident+'.label',item.get('label',''),x,y,w,label_size or s.theme['label_px'],label_color,True)
    y+=used+(12 if item.get('detail') else 0)
    text(s,ident+'.detail',item.get('detail',''),x,y,w)


def furniture(s,kind):
    if not s.theme.get('footer',True):return
    from .page_style import frame_area
    top,right,bottom,left=s.theme.get('margins',[44,64,66,64])
    w=1280-left-right;y=720-s.theme.get('footer_height',40)
    language=s.theme['design']['language'];size=s.theme.get('footer_px',16)
    if language=='blueprint':
        _,fy,_,fh=frame_area(s.theme);rx=max(0,left-28)
        shape(s,'furniture.rail',rx,fy,3,fh+4,s.theme['rule'],None,form='rect')
        for i,ry in enumerate((fy,fy+fh+4)):shape(s,'furniture.register'+str(i),rx,ry,22,2,s.theme['rule'],None,form='rect')
        text(s,'furniture.page',s.page['id'],1280-right-88,y+8,88,size,'muted',align='right')
    elif language=='signal':
        shape(s,'furniture.page-block',1280-right-56,y-10,56,36,s.theme['accent'],None,form='rect')
        text(s,'furniture.page',s.page['id'][1:],1280-right-52,y-6,48,size,s.theme['on_accent'],True,align='center')
    else:
        shape(s,'furniture.footer-rule',left,y,w,1,s.theme['rule'],None,form='rect')
        text(s,'furniture.page',s.page['id'][1:],1280-right-64,y+8,64,size,'muted',align='right')


def header(s,title,lead):
    from .page_style import frame_area
    x,y,w,h=frame_area(s.theme);bottom=y+h
    if title:
        size=s.theme['title_px'];th=height(title,w-12,size)
        text(s,'title',title,x,y,w,size,'ink',s.theme['title_bold'],role='display')
        y+=th+s.theme.get('title_gap',16)
    if lead:y+=text(s,'lead',lead,x+2,y,w-4,s.theme.get('lead_px',24),'muted')+s.theme.get('lead_gap',22)
    else:y+=18
    if s.theme.get('header_rule',False):
        shape(s,'header-rule',x,y,w,1,s.theme['rule'],None,form='rect');y+=26
    if bottom-y<32:raise ValueError(s.page['id']+': 标题与边距未给正文留下有效空间')
    from .page_style import body_area
    expected=body_area(s.theme,title,lead)
    return expected[1],expected[3]


def object_illustration(s,ident,kind,x,y,w,h):
    from .visuals import artifact
    from vendor.slide_maker_contrast import _contrast
    original=s.theme
    language=original['design']['language']
    paper=original['panel'] if language=='signal' else original['background'] if language=='blueprint' else 'FFFFFF'
    ink=original['ink'] if _contrast(original['ink'],paper)>=4.5 else '192437'
    if _contrast(ink,paper)<4.5:ink='FFFFFF'
    accent=original['accent'] if _contrast(original['accent'],paper)>=3 else original['background']
    if _contrast(accent,paper)<3:accent=ink
    muted=original['muted'] if _contrast(original['muted'],paper)>=4.5 else ink
    s.theme=dict(original,ink=ink,muted=muted,accent=accent)
    start=len(s.nodes)
    try:artifact(s,ident,kind,x,y,w,h)
    finally:s.theme=original
    prefix=s.page['id']+'.'+ident
    s.nodes[start:]=[n for n in s.nodes[start:] if not n['id'].startswith(prefix+'.dot') and n['id']!=prefix+'.bar']
    for node in s.nodes[start:]:
        if kind == 'style-sheet' and node['id'] == prefix+'.rule':
            node['box'][1] = max(node['box'][1], y+194)
        if node['id']==prefix+'.paper':
            node.update(fill=paper,form='rect' if language!='signal' else 'rounded',line=original['rule'])



def points(s,content,area):
    selected=s.page.get('design',{}).get('layout') if s.page.get('composition')=='auto-points' else None
    if selected in ('focus-left','focus-right'):return focus_points(s,content,area,selected)
    if any(i.get('visual') for i in content):
        if not 2<=len(content)<=3 or not all(i.get('visual') for i in content):raise ValueError(s.page['id']+': 对象示意需2–3个实际对象，不能混入未指定对象的条目')
        x,y,w,h=area;gap=48;cw=(w-gap*(len(content)-1))/len(content)
        for i,item in enumerate(content):
            xx=x+i*(cw+gap)
            object_illustration(s,'object%d'%i,item['visual'],xx,y,cw,228)
            block(s,'item%d'%i,item,xx,y+254,cw,h-254)
        return 'actual-object-gallery'
    x,y,w,h=area;n=len(content);lang=s.theme['design']['language'];gap=36
    icon_space=48 if any(item.get('icon') for item in content) else 0
    from .design_risks import choose_points
    chosen,comparison=choose_points(content,area,s.theme,lambda item,width,space:need(s,item,width,space),selected)
    s.design_decision.setdefault('comparisons',[]).append(comparison)
    if chosen is None:raise ValueError(s.page['id']+': '+('指定的 '+selected+' 构图无法容纳内容，不会静默改选；' if selected else '并列内容的所有候选均无法容纳；')+'请提炼重复表达，保留事实或按授权调整页数')
    cols,rows,cw,ch=(chosen[k] for k in ('columns','rows','width','height'))
    actual_h=max(need(s,item,cw-(52 if cols==1 and icon_space else 0),0 if cols==1 else icon_space)+18 for item in content)
    # Upstream _points_led places the measured ink block 40% into spare room.
    y+=max(0,h-(rows*actual_h+26*(rows-1)))*.4
    ch=actual_h
    for i,item in enumerate(content):
        xx=x+(i%cols)*(cw+gap);yy=y+(i//cols)*(ch+26)
        if lang=='editorial':shape(s,'item%d.rule'%i,xx,yy,cw,1.2,s.theme['rule'],None,form='rect')
        elif lang=='signal' and i==0:shape(s,'item%d.rule'%i,xx,yy,min(cw,88),5,s.theme['accent'],None,form='rect')
        if cols==1 and icon_space:
            if item.get('icon'):icon(s,'item%d.icon'%i,item['icon'],xx,yy+14,32)
            block(s,'item%d'%i,item,xx+52,yy+14,cw-52,ch-18,mark=False,icon_space=0)
        else:block(s,'item%d'%i,item,xx,yy+14,cw,ch-18,icon_space=icon_space)
    return 'columns-%d'%cols


def focus_points(s,content,area,layout):
    x,y,w,h=area;index=s.page['design']['focus']-1;gap=64
    fw=(w-gap)*.60;sw=w-gap-fw
    fx=x if layout=='focus-left' else x+sw+gap
    sx=x+fw+gap if layout=='focus-left' else x
    primary=content[index];size=max(43,s.theme['label_px']*1.35)
    illustrated=all(item.get('visual') for item in content)
    ph=224 if illustrated else 0
    required=need(s,primary,fw,label_size=size)+ph+(26 if ph else 0)
    if required>h:raise ValueError(s.page['id']+': 焦点内容无法按完整字号呈现；请提炼或选择其他构图')
    yy=y+(h-required)/2
    if illustrated:
        object_illustration(s,'object%d'%index,primary['visual'],fx,yy,fw,ph);yy+=ph+26
    block(s,'item%d'%index,primary,fx,yy,fw,h-(yy-y),label_color='accent',label_size=size)
    others=[(i,item) for i,item in enumerate(content) if i!=index]
    rh=(h-28*(len(others)-1))/len(others)
    for row,(i,item) in enumerate(others):
        yy=y+row*(rh+28);tx,tw=sx,sw
        if illustrated:
            if rh<214:raise ValueError(s.page['id']+': 次级对象示意没有足够空间，请改用 artifacts 构图或减少重复说明')
            pw=min(220,sw*.52)
            object_illustration(s,'object%d'%i,item['visual'],sx,yy+(rh-214)/2,pw,214)
            tx,tw=sx+pw+24,sw-pw-24
        hh=need(s,item,tw)
        block(s,'item%d'%i,item,tx,yy+max(0,rh-hh)/2,tw,rh)
    return layout


def points_with_notes(s,content,notes,area):
    """Keep page-wide qualifications subordinate to peer content, without dropping them."""
    if not notes:return points(s,content,area)
    x,y,w,h=area;size=min(19,s.theme['body_px']*.8);rows=[]
    for item in notes:
        label,detail=item.get('label',''),item.get('detail','')
        value=label+('：' if label and detail else '')+detail
        iw=32 if item.get('icon') else 0
        hh=max(24 if iw else 0,height(value,w-iw,size))
        rows.append((item,value,iw,hh))
    note_h=sum(row[3] for row in rows)+12*(len(rows)-1)
    main_h=h-note_h-28
    if main_h<180:raise ValueError(s.page['id']+': 补充说明占用过多，请保留必要条件并提炼重复表达')
    layout=points(s,content,(x,y,w,main_h))
    yy=y+h-note_h
    for i,(item,value,iw,hh) in enumerate(rows):
        if iw:icon(s,'note%d.icon'%i,item['icon'],x,yy,24)
        text(s,'note%d'%i,value,x+iw,yy,w-iw,size,'muted')
        yy+=hh+12
    return layout


def outcome_steps(s, content, area):
    """Make the final deliverable the focal point, retaining all preceding steps."""
    x, y, w, h = area
    prior, result = content[:-1], content[-1]
    illustrated = any(item.get('visual') for item in content)
    if illustrated and not all(item.get('visual') for item in content):
        raise ValueError(s.page['id'] + ': 请为各步骤指定实际产物，或统一使用文字步骤')
    left_w, gutter = w * .46, 76
    right_x, right_w = x + left_w + gutter, w - left_w - gutter
    row_h = (h - 28 * (len(prior) - 1)) / len(prior)
    for i, item in enumerate(prior):
        row_y = y + i * (row_h + 28)
        label_x, label_w = x, left_w
        if illustrated:
            if row_h < 214:
                raise ValueError(s.page['id'] + ': 产物图与说明无法清晰并排，请换用顺序构图')
            pic_w = left_w * .49
            object_illustration(s, 'object%d' % i, item['visual'],
                                x, row_y + (row_h - 214) / 2, pic_w, 214)
            label_x, label_w = x + pic_w + 20, left_w - pic_w - 20
        label_h = need(s, item, label_w)
        block(s, 'step%d' % i, item, label_x, row_y + max(0, row_h-label_h)/2, label_w, row_h)
        if i+1 < len(prior):
            arrow_x = x + (left_w * .245 if illustrated else 16)
            s.edge('step%d' % i, 'step%d' % (i+1), arrow_x, row_y+row_h,
                   arrow_x, row_y+row_h+25)
    result_id = 'step%d' % len(prior)
    size = max(44, s.theme['label_px'])
    label, detail = result.get('label', ''), result.get('detail', '')
    label_h = height(label, right_w, size)
    detail_h = height(detail, right_w, s.theme['body_px'])
    caption_h = label_h + (14 if detail else 0) + detail_h
    icon_h = 48 if result.get('icon') else 0
    caption_h += icon_h
    picture_h = min(312, h-caption_h-24) if illustrated else 0
    if caption_h > h or (illustrated and picture_h < 214):
        raise ValueError(s.page['id'] + ': 结果区无法容纳完整产物与说明，请用顺序构图')
    group_h = caption_h + (picture_h+24 if illustrated else 0)
    top = y + (h-group_h)/2
    if illustrated:
        object_illustration(s, 'object%d' % len(prior), result['visual'], right_x, top, right_w, picture_h)
        top += picture_h + 24
    if icon_h:
        icon(s,result_id+'.icon',result['icon'],right_x,top,32)
        top += icon_h
    text(s, result_id+'.label', label, right_x, top, right_w, size, 'ink', True, role='display')
    text(s, result_id+'.detail', detail, right_x, top+label_h+14, right_w)
    last_y = y + h - row_h/2
    s.edge('step%d' % (len(prior)-1), result_id, x+left_w+8, last_y, right_x-10, y+h/2)
    return 'outcome-focus'


def steps(s,content,area,cycle=False,timeline=False):
    selected=s.page.get('design',{}).get('layout')
    if (not cycle and not timeline and 2 <= len(content) <= 3
            and (selected=='outcome' or (selected is None and s.theme['design'].get('process_view') == 'outcome'))):
        return outcome_steps(s,content,area)
    x,y,w,h=area;n=len(content);lang=s.theme['design']['language'];reserve=70 if cycle else 0;hh=h-reserve
    if any(i.get('visual') for i in content):
        if not 2<=n<=3 or not all(i.get('visual') for i in content):raise ValueError(s.page['id']+': 对象流程需要2–3个明确产物')
        gap=52;cw=(w-gap*(n-1))/n
        for i,item in enumerate(content):
            xx=x+i*(cw+gap)
            object_illustration(s,'object%d'%i,item['visual'],xx,y,cw,224)
            block(s,'step%d'%i,item,xx,y+250,cw,hh-250)
            if i<n-1:s.edge('step%d'%i,'step%d'%(i+1),xx+cw+6,y+112,xx+cw+gap-6,y+112)
        if cycle:
            by=y+h-28;last=x+(n-1)*(cw+gap)+cw/2;first=x+cw/2
            s.line('return-down',last,y+hh,last,by);s.line('return-across',last,by,first,by)
            s.edge('step%d'%(n-1),'step0',first,by,first,y+hh,'return-up')
            text(s,'feedback-label',s.page.get('return_label','修正后复检'),x+80,by-30,w-160,21,'muted',align='center')
        return 'actual-object-flow'
    horizontal=selected=='horizontal' if selected in ('horizontal','vertical') else n<=4 and lang!='editorial'
    gap=44;cw=(w-gap*(n-1))/n
    if horizontal and not all(need(s,i,cw)+86<=hh for i in content):
        if selected=='horizontal':raise ValueError(s.page['id']+': 指定 horizontal 无法容纳步骤，不会静默改成纵向')
        horizontal=False
    if cycle and not horizontal:x+=20;w-=20
    if horizontal:
        for i,item in enumerate(content):
            xx=x+i*(cw+gap)
            shape(s,'step%d.marker'%i,xx,y+12,44,44,None,s.theme['accent'],1.5,form='ellipse')
            text(s,'step%d.number'%i,str(i+1),xx+4,y+16,36,25,'accent',True,align='center')
            block(s,'step%d'%i,item,xx,y+86,cw,hh-86,mark=item.get('icon'))
            if i<n-1:s.edge('step%d'%i,'step%d'%(i+1),xx+cw+6,y+34,xx+cw+gap-6,y+34)
        first=(x+22,y+hh);last=(x+(n-1)*(cw+gap)+22,y+hh)
    else:
        rh=hh/n
        for i,item in enumerate(content):
            yy=y+i*rh
            shape(s,'step%d.marker'%i,x+8,yy+9,38,38,None,s.theme['accent'],1.5,form='ellipse')
            text(s,'step%d.number'%i,str(i+1),x+10,yy+13,34,22,'accent',True,align='center')
            label_w=280 if timeline else min(320,w*.30)
            iw=48 if item.get('icon') else 0
            lh=max(32 if iw else 0,height(item.get('label',''),label_w-iw,s.theme['label_px']))
            if lh>rh-12 or height(item.get('detail',''),w-label_w-100,s.theme['body_px'])>rh-12:raise ValueError(s.page['id']+': 步骤说明过密，请提炼步骤短标签和必要解释')
            if iw:icon(s,'step%d.icon'%i,item['icon'],x+74,yy+12,32)
            text(s,'step%d.label'%i,item.get('label',''),x+74+iw,yy+8,label_w-iw,s.theme['label_px'],'ink',True)
            text(s,'step%d.detail'%i,item.get('detail',''),x+label_w+100,yy+8,w-label_w-100)
            if i<n-1:s.edge('step%d'%i,'step%d'%(i+1),x+27,yy+50,x+27,yy+rh+2)
        first=(x-10,y+24);last=(x-10,y+(n-1)*rh+24)
    if cycle:
        if horizontal:
            by=y+h-28
            s.line('return-down',last[0],last[1],last[0],by)
            s.line('return-across',last[0],by,first[0],by)
            s.edge('step%d'%(n-1),'step0',first[0],by,first[0],first[1],'return-up')
        else:
            xx=x-16
            s.line('return-across',last[0]+8,last[1],xx,last[1])
            s.line('return-up',xx,last[1],xx,first[1])
            s.edge('step%d'%(n-1),'step0',xx,first[1],first[0]+8,first[1],'return-entry')
        text(s,'feedback-label',s.page.get('return_label','修正后复检'),x+80,y+h-height(s.page.get('return_label','修正后复检'),w-160,21),w-160,21,'muted',align='center')
    return 'horizontal' if horizontal else 'vertical'


def balanced_cover_width(value,width,size,max_width):
    # Keep the approved string unchanged; adjust its container to avoid a one-word
    # or one-character final line. Never shrink type or insert source text breaks.
    advance=sum(1 if ord(c)>255 else .55 for c in value)*size
    lines=max(1,math.ceil(advance/max(1,width-4)))
    if lines>1 and advance-(lines-1)*(width-4)<max(2*size,.20*width):
        if advance+8<=max_width:return advance+8
        return min(width,advance/lines*1.06+4)
    return width


def cover(s,title,lead,page):
    from .page_style import frame_area
    x,y,w,h=frame_area(s.theme);bottom=y+h
    size=s.theme['title_px'];centered=page.get('design',{}).get('layout')=='cover-center'
    lang=s.theme['design']['language']
    if y>=40:
        if lang=='signal':shape(s,'cover.field',x+w-310,y-58 if y>=58 else 0,310,50,s.theme['accent'],None,form='rect')
        else:shape(s,'cover.rule',x,y-36,w if lang=='blueprint' else min(124,w),1.5 if lang=='blueprint' else 3,s.theme['rule'] if lang=='blueprint' else s.theme['accent'],None,form='rect')
    if not centered:w=balanced_cover_width(title,w,size,w)
    th=text(s,'title',title,x,y,w,size,'ink',s.theme['title_bold'],role='display',align='center' if centered else None);y+=th+28
    if lead:y+=text(s,'lead',lead,x,y,w,s.theme.get('lead_px',29),'muted',align='center' if centered else None)+20
    for i,item in enumerate(page.get('items',[])):
        used=need(s,item,w)
        if y+used>bottom:raise ValueError(s.page['id']+': 封面内容超过页面区域')
        block(s,'cover-note%d'%i,item,x,y,w,used+1);y+=used+18
    return 'cover-'+s.theme['design']['language']


def chart_node(s,chart,box):
    data={k:v for k,v in chart.items() if k in ('type','categories','series','source')}
    cats,series=data.get('categories'),data.get('series')
    if not isinstance(cats,list) or not cats or any(not isinstance(c,str) for c in cats) or not isinstance(series,list) or not series:raise ValueError(s.page['id']+': chart 需要 categories 和 series')
    if data.get('type','bar') not in ('bar','column','line'):raise ValueError('图表类型仅支持 bar/column/line')
    if any(not isinstance(z,dict) or set(z)-{'name','values'} or not isinstance(z.get('name'),str) or not isinstance(z.get('values'),list) or len(z['values'])!=len(cats) or any(type(v) not in (int,float) or not math.isfinite(v) for v in z['values']) for z in series):raise ValueError(s.page['id']+': 图表数据长度、名称或数值无效')
    s.add('chart','chart',*box,data=data,font=s.theme['font'],size=s.theme['body_px'],color=s.theme['ink'],accent=s.theme['accent'],series_colors=s.theme['series'],background=s.theme['background'],show_legend=True)
    return data


def draw(s,page,title,lead,base):
    from .page_style import frame_area
    kind=page['composition'][5:]
    s.design_decision={'language':s.theme['design']['language'],'content':kind}
    if kind=='canvas' and page['canvas']['frame']=='page':
        from .canvas import draw_canvas
        page['_canvas_area']=(0,0,1280,720)
        # An authored full page used to return before furniture(), so every model-designed
        # content page lost the page number/footer that component pages get. Draw it first so it
        # sits behind authored objects. Cover/section/ending pages never take it (component
        # covers paint over theirs); a content page may opt out with design.footer=false.
        design=page.get('design') if isinstance(page.get('design'),dict) else {}
        if design.get('footer',True) and page.get('role','content') not in ('cover','section','ending'):furniture(s,kind)
        s.design_decision['layout']=draw_canvas(s,page['canvas'],page['_canvas_area'],base);return
    furniture(s,kind)
    if kind=='cover':
        s.design_decision['layout']=cover(s,title,lead,page);return
    y,h=header(s,title,lead)
    x,_,w,_=frame_area(s.theme)
    draw_body(s,page,(x,y,w,h),base,title,lead)


def draw_body(s,page,area,base,title='',lead=''):
    kind=page['composition'][5:];selected=page.get('design',{}).get('layout')
    if not hasattr(s,'design_decision'):s.design_decision={}
    s.design_decision.update(language=s.theme['design']['language'],content=kind)
    if selected:s.design_decision['requested_layout']=selected
    x,y,w,h=area
    content=page.get('items',[])
    if kind=='canvas':
        from .canvas import draw_canvas
        page['_canvas_area']=area
        s.design_decision['layout']=draw_canvas(s,page['canvas'],area,base)
    elif kind=='compose':
        from .regions import draw_compose
        s.design_decision['layout']=draw_compose(s,page['compose'],area,base)
    elif kind=='evidence':
        from .composition import split_regions
        lang=s.theme['design']['language'];source='soft' if lang=='blueprint' else 'editorial'
        lay=read_json(LIBRARY/'image-layouts.json')[source]['image_text']['land']
        weights=[lay['image'][2],lay['col'][2]]
        if selected=='image-right':weights.reverse()
        areas=split_regions(area,2,weights=weights,gap=32)
        picture,copy=(areas[1],areas[0]) if selected=='image-right' else areas
        node=s.add('image','evidence',*picture,path=str((base/page['image']['path']).resolve()))
        if page['image'].get('origin'):node['origin']=page['image']['origin']
        tx,ty,tw,th=copy
        for i,item in enumerate(content):
            hh=need(s,item,tw)
            if ty+hh>copy[1]+th:raise ValueError(s.page['id']+': 图文组件解释超过分配区域')
            block(s,'evidence-note%d'%i,item,tx,ty,tw,hh+1);ty+=hh+20
        s.design_decision['layout']='image-right' if selected=='image-right' else 'image-left'
    elif kind=='diagram':
        from .composition import draw_diagram
        s.design_decision['layout']=draw_diagram(s,page['graph'],area)
    elif kind=='points':s.design_decision['layout']=points_with_notes(s,content,page.get('notes',[]),area)
    elif kind in ('steps','cycle','timeline'):s.design_decision['layout']=steps(s,content,area,kind=='cycle',kind=='timeline')
    elif kind=='claim':
        first=content[0];size=52 if s.theme['design']['language']=='signal' else 43
        if first.get('icon'):
            icon(s,'statement.icon',first['icon'],x,y+26,32);y+=48
        hh=height(first.get('label',''),w-72,size)
        text(s,'statement',first.get('label',''),x,y+26,w-72,size,'accent',True,role='display')
        yy=y+26+hh+26
        if first.get('detail'):yy+=text(s,'statement.detail',first['detail'],x+4,yy,w-92,27,'muted')+26
        if content[1:]:points(s,content[1:],(x+4,yy,w-4,y+h-yy))
        s.design_decision['layout']='claim-with-support'
    elif kind=='pairs':
        rh=h/len(content)
        for i,item in enumerate(content):
            yy=y+i*rh;left,right=item['left'],item['right'];iw=48 if item.get('icon') else 0
            if max(height(left,w*466/1152-iw,26),height(right,w*508/1152,27))>rh-20:raise ValueError(s.page['id']+': 对比条目过密，请保留成对信息并提炼')
            if iw:icon(s,'pair%d.icon'%i,item['icon'],x+8,yy+14,32)
            text(s,'pair%d.left'%i,left,x+8+iw,yy+14,w*466/1152-iw,26,'muted')
            s.edge('left%d'%i,'right%d'%i,x+w*500/1152,yy+rh/2,x+w*556/1152,yy+rh/2)
            text(s,'pair%d.right'%i,right,x+w*612/1152,yy+14,w*532/1152,27,'ink',True)
            if i:shape(s,'pair%d.rule'%i,x+8,yy,w-16,1,s.theme['rule'],None,form='rect')
        s.design_decision['layout']='paired-open-rows'
    elif kind=='metrics':
        n=len(content);gap=40;cw=(w-gap*(n-1))/n
        for i,item in enumerate(content):
            xx=x+i*(cw+gap);value=item['value']+item.get('unit','');size=72 if n<=3 else 58
            if height(value,cw,size)>size*1.3+6:raise ValueError(s.page['id']+': 指标数值过长，不自动截断或改变单位')
            text(s,'metric%d.value'%i,value,xx,y+38,cw,size,'accent',True,role='display')
            block(s,'metric%d'%i,item,xx,y+164,cw,h-164)
        s.design_decision['layout']='value-led-band'
    elif kind=='chart':
        notes=page.get('items',[]);cw=w*804/1152 if notes else w
        unit=page['chart'].get('unit','')
        show_unit=bool(unit and unit not in title+' '+lead)
        extra=34 if show_unit else 0
        chart_node(s,page['chart'],(x,y+12+extra,cw,h-42-extra))
        if show_unit:text(s,'chart-unit','单位：'+unit,x+4,y,min(w-4,480),19,'muted')
        if notes:points(s,notes,(x+w*856/1152,y+20,w*296/1152,h-26))
        s.design_decision['layout']='native-chart-and-evidence' if notes else 'native-chart'
    elif kind=='table':
        rows=page['table'].get('rows');notes=page.get('items',[])
        if not isinstance(rows,list) or not rows or not rows[0] or any(not isinstance(r,list) or len(r)!=len(rows[0]) for r in rows) or len(rows)>12:raise ValueError(s.page['id']+': 表格需要等长行，最多12行')
        if len(notes)>1:raise ValueError(s.page['id']+': 表格页最多一条合并说明')
        caption_h=need(s,notes[0],w-12) if notes else 0
        reserved=caption_h+22 if notes else 0;th=h-reserved;cw=w/len(rows[0]);rh=th/len(rows)
        if any(height(str(v),cw-20,s.theme['body_px'])+12>rh for row in rows for v in row):raise ValueError(s.page['id']+': 表格单元格溢出，不能通过缩小字号容纳')
        s.add('table','table',x,y,w,th,rows=rows,font=s.theme['font'],size=s.theme['body_px'],color=s.theme['ink'],fill=s.theme['panel'],header_color=s.theme['surface_ink'],background=s.theme['background'])
        for i,item in enumerate(notes):
            if i:raise ValueError(s.page['id']+': 表格页最多一条合并说明')
            block(s,'table-note',item,x+4,y+th+16,w-12,caption_h+1)
        s.design_decision['layout']='native-table-with-caption'
    elif kind in ('merge','routes'):
        if kind=='merge' and selected=='converge-down':
            inputs=page['inputs'];n=len(inputs);gap=40;cw=(w-gap*(n-1))/n
            output=page['output'];oy=y+h*.62;ow=w*640/1152;ox=x+(w-ow)/2
            for i,item in enumerate(inputs):
                xx=x+i*(cw+gap)
                block(s,'input%d'%i,item,xx,y,cw,h*.42)
                s.edge('input%d'%i,'output',xx+cw/2,y+h*.45,ox+ow/2,oy-18)
            block(s,'output',output,ox,oy,ow,y+h-oy,label_color='accent')
            s.design_decision['layout']='converge-down';return
        inputs=page['inputs'] if kind=='merge' else page['paths'];output=page['output'] if kind=='merge' else page['artifact']
        right=page.get('check');ih=(h-(64 if right else 0))/len(inputs);middle_x=x+w*(620 if not right else 478)/1152;outw=w*(500 if not right else 284)/1152
        for i,item in enumerate(inputs):
            yy=y+i*ih
            block(s,'input%d'%i,item,x+4,yy+14,w*354/1152,ih-22)
            s.edge('input%d'%i,'output',x+w*382/1152,yy+ih/2,middle_x-28,y+h/2-24)
        output_h=need(s,output,outw,48 if output.get('icon') else 0)
        block(s,'output',output,middle_x,y+h/2-60,outw,max(output_h,150),label_color='accent',mark=output.get('icon'))
        if right:
            s.edge('output','check',middle_x+outw+6,y+h/2-24,x+w*830/1152,y+h/2-24)
            block(s,'check',right,x+w*864/1152,y+h/2-60,w*276/1152,180,mark=right.get('icon'))
            by=y+h-24
            s.line('return-down',x+w*996/1152,y+h/2+142,x+w*996/1152,by);s.line('return-across',x+w*996/1152,by,x+w*586/1152,by)
            s.edge('check','output',x+w*586/1152,by,x+w*586/1152,y+h/2+142,'return-up')
            text(s,'return-label',page.get('return_label','修正后复检'),x+w*640/1152,by-30,w*414/1152,21,'muted',align='center')
        s.design_decision['layout']='converge-and-check' if right else 'converge-to-output'
    elif kind=='alternatives':
        if selected=='focus-previews':
            from .composition import draw_focus_previews
            s.design_decision['layout']=draw_focus_previews(s,page,area,base);return
        options=page['options'];n=len(options);gap=40;cw=(w-gap*(n-1))/n
        caption_w=w*900/1152
        decision_h=need(s,page['decision'],caption_w,label_size=28)
        result_h=need(s,page['result'],caption_w,label_size=23) if page.get('result') else 0
        reference_text=[' '.join(item.get(k,'') for k in ('label','detail')).strip() for item in page.get('inputs',[])]
        reference_h=sum(height(value,w-62,19)+10 for value in reference_text)
        decision_y=y+h-decision_h-(result_h+12 if result_h else 0)-reference_h-6
        for i,item in enumerate(options):
            xx=x+i*(cw+gap);yy=y
            if item.get('image'):
                available=decision_y-y-44-20-26-need(s,item,cw,48 if item.get('icon') else 0)
                ph=min(190,cw*9/16,available)
                if ph<96:raise ValueError(s.page['id']+': 候选预览和说明没有足够空间，请精简标题或重复说明')
                s.add('image','option%d.preview'%i,xx,yy,cw,ph,path=str((base/item['image']).resolve()));yy+=ph+20
            text(s,'option%d.mark'%i,chr(65+i),xx,yy,42,27,'accent',True);yy+=44
            block(s,'option%d'%i,item,xx,yy,cw,decision_y-yy-26,mark=item.get('icon'))
            s.edge('option%d'%i,'decision',xx+cw/2,decision_y-26,x+w/2,decision_y-2,'option%d.edge'%i)
        text(s,'decision',page['decision']['label'],x+w*126/1152,decision_y+6,w*900/1152,28,'accent',True,align='center')
        label_h=height(page['decision']['label'],caption_w,28)
        if page['decision'].get('detail'):text(s,'decision.detail',page['decision']['detail'],x+w*126/1152,decision_y+6+label_h+12,caption_w,color='muted',align='center')
        yy=decision_y+6+decision_h
        if page.get('result'):
            result=page['result'];yy+=12
            lh=text(s,'result',result.get('label',''),x+w*126/1152,yy,caption_w,23,'muted',align='center')
            if result.get('detail'):text(s,'result.detail',result['detail'],x+w*126/1152,yy+lh+12,caption_w,color='muted',align='center')
            yy+=result_h
        for i,value in enumerate(reference_text):
            yy+=10;yy+=text(s,'reference-input'+(str(i) if i else ''),value,x+4,yy,w-62,19,'muted')
        s.design_decision['layout']='actual-options-with-decision'
    else:raise ValueError('未知设计构图: '+kind)

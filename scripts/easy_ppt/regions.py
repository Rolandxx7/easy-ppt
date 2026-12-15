"""Nested measured regions; components share the native Scene/backend.

Uses upstream weighted columns and content-height vstack. No absolute coordinates
are accepted in author input. Layout is completed before any object is drawn.
"""
import copy
import math
import re
from pathlib import Path
from PIL import Image
from .composition import split_regions
from .page_style import component_style,validate_tokens
from vendor.slide_maker_geometry import vstack

KINDS={'text','image','claim','points','pairs','steps','cycle','timeline','diagram','chart','table','metrics','merge','routes','alternatives','evidence','canvas'}
DEFAULTS={'claim':'claim','points':'stack','pairs':'rows','steps':'vertical','cycle':'horizontal',
          'timeline':'vertical','diagram':'layered-down','chart':'chart','table':'table','metrics':'metrics',
          'merge':'converge-right','routes':'converge-check','alternatives':'options','evidence':'image-left'}

def normalize_compose(value,pid,units):
    from .planning import bind,resolve_content,check_origin
    if not isinstance(value,dict) or set(value)!={'components','regions'}:raise ValueError(pid+': compose 需要 components 与 regions')
    raw=value['components']
    if not isinstance(raw,dict) or not 1<=len(raw)<=24:raise ValueError(pid+': components 需要1–24个组件')
    components={}
    for ident,item in raw.items():
        context=pid+'.components.'+str(ident)
        if not isinstance(ident,str) or not re.fullmatch('[a-z][a-z0-9_-]*',ident):raise ValueError(context+': 组件 ID 无效')
        if not isinstance(item,dict) or set(item)-{'kind','content','layout','focus','notes','style','feedback'} or item.get('kind') not in KINDS or 'content' not in item:
            raise ValueError(context+': 需要已支持的 kind/content，可选 layout/focus/notes/style/feedback')
        kind=item['kind'];data=item['content']
        if 'feedback' in item and kind not in ('cycle','routes'):raise ValueError(context+': feedback 仅用于真实闭环')
        style=validate_tokens(item.get('style',{}),context+'.style',component=True)
        if kind in ('text','image') and set(item)&{'layout','focus','notes'}:raise ValueError(context+': text/image 不接受布局或流程参数')
        if kind=='canvas':
            from .canvas import normalize_canvas
            if set(item)&{'layout','focus','notes','feedback'}:raise ValueError(context+': authored canvas owns its objects, no template parameters')
            canvas=normalize_canvas(data,pid,units,component=True)
            refs=list(dict.fromkeys(ref for v in canvas['objects'] for ref in v['source']))
            page={'id':pid,'composition':'auto-canvas','canvas':canvas,'design':{'message':'Authored regional picture','layout':'authored','visual':{'kind':'authored','source':refs}}}
        elif kind=='text':
            values=data if isinstance(data,list) else [data]
            if not 1<=len(values)<=8:raise ValueError(context+': 文字组件需要1–8项')
            content=[]
            for v in values:
                bound=bind(v,pid,units)
                if set(bound)-{'source','label','detail'}:raise ValueError(context+': 文字组件仅接受文字与来源')
                if not isinstance(v,dict) or 'text' in v:
                    body=v['text'] if isinstance(v,dict) else '\n'.join(units[r] for r in bound['source'])
                    bound.update(label='',detail=body)
                content.append(bound)
            page={'id':pid,'composition':'auto-text','items':content,
                  'design':{'message':'必要文字说明','layout':'text','visual':{'kind':'text','basis':'以文字保留说明与条件'}}}
        elif kind=='image':
            if not isinstance(data,dict) or set(data)-{'ref','refs','path','origin','label','detail','text'} or not isinstance(data.get('path'),str):raise ValueError(context+': image 需要 ref/path 和可选图注')
            image=bind(data,pid,units,('path','origin'));check_origin(image.get('origin'),context+'.origin')
            page={'id':pid,'composition':'auto-evidence','image':image,'items':[],
                  'design':{'message':'实际图片与必要图注','layout':'image','visual':{'kind':'image','source':image['source']}}}
        else:
            layout=item.get('layout',DEFAULTS[kind])
            if kind in ('points','steps','cycle','timeline') and isinstance(data,list) and any(isinstance(v,dict) and v.get('visual') for v in data) and 'layout' not in item:layout='artifacts'
            if kind=='alternatives' and isinstance(data,dict) and all(v.get('image') for v in data.get('options',[])) and 'layout' not in item:layout='previews'
            vk='text' if kind in ('points','claim','metrics') and layout!='artifacts' else 'image' if kind=='evidence' else 'chart' if kind=='chart' else 'table' if kind=='table' else 'artifacts' if layout in ('artifacts','outcome') and isinstance(data,list) and all(v.get('visual') for v in data) else 'previews' if layout in ('previews','focus-previews') else 'diagram'
            # Source numbers in chart values are not source IDs; keep references
            # to explicit ref/refs, except shorthand arrays of source IDs.
            def explicit_refs(x):
                if isinstance(x,dict):
                    direct=x.get('refs',[x['ref']] if 'ref' in x else [])
                    return list(direct)+[r for k,v in x.items() if k not in ('ref','refs') and isinstance(v,(dict,list)) for r in explicit_refs(v)]
                if isinstance(x,list):return [r for v in x if isinstance(v,(dict,list)) for r in explicit_refs(v)]
                return []
            source=explicit_refs(data.get('image',{})) if kind=='evidence' else explicit_refs(data.get('options',[])) if vk=='previews' else explicit_refs(data)
            if isinstance(data,list):source += [v for v in data if type(v) is int or isinstance(v,str)]
            source=list(dict.fromkeys(source))
            visual={'kind':vk,'basis':'本组件以文字表达判断与必要说明'} if vk=='text' else {'kind':vk,'refs':source}
            design={'message':'保持本组件的信息关系','layout':layout,'visual':visual}
            if 'focus' in item:design['focus']=item['focus']
            child={'id':pid,kind:data,'design':design}
            if item.get('notes'):child['notes']=item['notes']
            if 'feedback' in item:child['feedback']=item['feedback']
            page=resolve_content({'version':3,'outline':'outline.md','pages':[child]},units)['pages'][0]
        components[ident]={'kind':kind,'page':page,'style':style}
    seen=[]
    def visit(node,path,depth=0):
        if depth>8 or not isinstance(node,dict):raise ValueError(path+': 区域树无效或嵌套超过8层')
        typ=node.get('type')
        if typ=='component':
            if set(node)!={'type','component'} or node.get('component') not in components:raise ValueError(path+': 引用了不存在的组件')
            seen.append(node['component']);return copy.deepcopy(node)
        if typ not in ('row','column') or set(node)-{'type','children','weights','gap','sizing','fit','align'}:raise ValueError(path+': 仅支持 row/column/component')
        children=node.get('children')
        if not isinstance(children,list) or not 1<=len(children)<=12:raise ValueError(path+': 容器需要1–12个子区域')
        gap=node.get('gap',24)
        if type(gap) not in (int,float) or not math.isfinite(gap) or not 0<=gap<=120:raise ValueError(path+': gap 须为0–120px')
        weights=node.get('weights',[1]*len(children))
        if not isinstance(weights,list) or len(weights)!=len(children) or any(type(w) not in (int,float) or not math.isfinite(w) or w<=0 for w in weights):raise ValueError(path+': 权重需要对应每个子区域的有限正数')
        sizing=node.get('sizing','weighted')
        if sizing not in ('weighted','content') or (typ=='row' and sizing!='weighted'):raise ValueError(path+': 仅 column 支持按内容高度分配')
        if sizing=='content' and 'weights' in node:raise ValueError(path+': 内容高度分配不同时接受权重')
        if node.get('fit','strict') not in ('strict','min-content') or node.get('align','top') not in ('top','center','justify'):raise ValueError(path+': fit/align 参数无效')
        if 'align' in node and (typ!='column' or sizing!='content'):raise ValueError(path+': align 只用于内容高度竖排')
        if sizing=='content' and 'fit' in node:raise ValueError(path+': 内容高度分配不接受 fit')
        result=copy.deepcopy(node);result['gap']=gap
        result['children']=[visit(v,path+'/'+str(i),depth+1) for i,v in enumerate(children)]
        return result
    tree=visit(value['regions'],pid+'.body')
    if len(seen)!=len(set(seen)):raise ValueError(pid+': 同一组件不能引用两次；需要重复内容时显式定义新实例')
    if set(seen)!=set(components):raise ValueError(pid+': 存在未安排区域的组件 '+','.join(sorted(set(components)-set(seen))))
    return {'components':components,'regions':tree}

def _render(component,area,style,scene,base):
    from .design import draw_body,block,need
    page=scene.page;kind=component['kind'];x,y,w,h=area
    if kind=='text':
        for i,item in enumerate(page['items']):
            hh=need(scene,item,w)
            block(scene,'text%d'%i,item,x,y,w,hh+1);y+=hh+12
    elif kind=='image':
        image=page['image'];caption={k:image.get(k,'') for k in ('label','detail')}
        ch=need(scene,caption,w) if any(caption.values()) else 0
        ph=h-ch-(16 if ch else 0)
        if ph<64:raise ValueError('图片区域至少需要64px高度')
        node=scene.add('image','evidence',x,y,w,ph,path=str((base/image['path']).resolve()))
        if image.get('origin'):node['origin']=image['origin']
        if ch:block(scene,'caption',caption,x,y+ph+16,w,ch+1)
    else:draw_body(scene,page,area,base)

def measure(component,available_width,style,*,base=Path('.'),path='component'):
    """Measure using the same renderer and font roles; never write a PPTX here."""
    from .layout import Scene
    kind=component['kind'];minimum_width=80 if kind=='text' else 160 if kind=='image' else 180
    if available_width<minimum_width:raise ValueError(f'{path}: 可用宽度 {available_width:.0f}px，组件至少需要 {minimum_width}px')
    active=component_style(style,component.get('style',{}));page=copy.deepcopy(component['page'])
    if kind=='text':
        from .design import need
        dummy=Scene(page,active);required=sum(need(dummy,v,available_width) for v in page['items'])+12*(len(page['items'])-1)+1
        return {'min_width':minimum_width,'min_height':required,'height':required}
    if kind=='image':
        from .design import need
        image=page['image']
        try:
            with Image.open(base/image['path']) as im:iw,ih=im.size
        except OSError as exc:raise ValueError(path+': 无法读取实际图片 '+image['path']) from exc
        dummy=Scene(page,active);caption={k:image.get(k,'') for k in ('label','detail')}
        ch=need(dummy,caption,available_width)+17 if any(caption.values()) else 0
        return {'min_width':minimum_width,'min_height':64+ch,'height':max(64,available_width*ih/iw)+ch}
    def fits(h):
        test=Scene(copy.deepcopy(page),active,bounds=(0,0,available_width,h))
        _render(component,(0,0,available_width,h),active,test,base)
        issues=region_issues((0,0,available_width,h),test.nodes,tolerance=.01)
        if issues:raise ValueError(issues[0])
    try:fits(8192)
    except (ValueError,OSError) as exc:raise ValueError(path+': 组件在当前宽度无法执行：'+str(exc)) from exc
    lo,hi=1.,8192.
    for _ in range(15):
        mid=(lo+hi)/2
        try:fits(mid);hi=mid
        except ValueError:lo=mid
    required=math.ceil(hi)+2
    if kind=='chart':required=max(required,active['body_px']*8)
    return {'min_width':minimum_width,'min_height':required,'height':required}

def draw(component,assigned_area,style,scene,*,base=Path('.'),component_id='main',region_path='body'):
    from .layout import Scene
    active=component_style(style,component.get('style',{}));page=copy.deepcopy(component['page'])
    page['id']=scene.page['id']+'.components.'+component_id
    child=Scene(page,active,bounds=assigned_area)
    if 'background' in component.get('style',{}):
        from .visuals import shape
        shape(child,'component-background',*assigned_area,active['background'],None,form='rect')
    try:_render(component,assigned_area,active,child,base)
    except ValueError as exc:raise ValueError(region_path+' ['+component_id+']: '+str(exc)) from exc
    issues=region_issues(assigned_area,child.nodes)
    if issues:raise ValueError(region_path+' ['+component_id+']: '+issues[0])
    for node in child.nodes:node.update(component=component_id,region=region_path)
    for edge in child.edges:
        edge['from']=page['id']+'.'+edge['from'];edge['to']=page['id']+'.'+edge['to']
    scene.nodes.extend(child.nodes);scene.edges.extend(child.edges)
    return child

def region_issues(area,nodes,tolerance=2):
    x,y,w,h=area;issues=[]
    for node in nodes:
        xx,yy,ww,hh=node['box']
        if node['kind']=='line':xx,yy,ww,hh=min(xx,xx+ww),min(yy,yy+hh),abs(ww),abs(hh)
        if xx<x-tolerance or yy<y-tolerance or xx+ww>x+w+tolerance or yy+hh>y+h+tolerance:
            issues.append('对象超出所属区域 '+node['id'])
    return issues

def _weights(total,gap,weights,minimums,fit,path):
    available=total-gap*(len(weights)-1)
    if available<=0:raise ValueError(path+': 间距未留下有效空间')
    if fit=='strict':return weights
    if sum(minimums)>available:raise ValueError(f'{path}: 可用空间 {available:.0f}px，最小需求 {sum(minimums):.0f}px')
    sizes=[0.]*len(weights);pending=set(range(len(weights)));remaining=available
    while pending:
        denom=sum(weights[i] for i in pending)
        fixed=[i for i in pending if remaining*weights[i]/denom<minimums[i]]
        if not fixed:
            for i in pending:sizes[i]=remaining*weights[i]/denom
            break
        for i in fixed:sizes[i]=minimums[i];remaining-=minimums[i];pending.remove(i)
    return sizes

def plan_regions(compose,area,style,base,path='body'):
    cache={};components=compose['components']
    def cm(ident,w,path):
        key=(ident,round(w,5))
        if key not in cache:cache[key]=measure(components[ident],w,style,base=base,path=path+' ['+ident+']')
        return cache[key]
    def min_width(node):
        if node['type']=='component':
            kind=components[node['component']]['kind'];return 80 if kind=='text' else 160 if kind=='image' else 180
        widths=[min_width(k) for k in node['children']]
        return sum(widths)+node.get('gap',24)*(len(widths)-1) if node['type']=='row' else max(widths)
    def tree_measure(node,w,path):
        if node['type']=='component':return cm(node['component'],w,path)
        kids=node['children'];gap=node.get('gap',24);weights=node.get('weights',[1]*len(kids))
        if node['type']=='row':
            adjusted=_weights(w,gap,weights,[min_width(k) for k in kids],node.get('fit','strict'),path)
            rects=split_regions((0,0,w,1),len(kids),weights=adjusted,gap=gap)
            rows=[tree_measure(k,r[2],path+'/'+str(i)) for i,(k,r) in enumerate(zip(kids,rects))]
            return {'min_width':sum(r['min_width'] for r in rows)+gap*(len(kids)-1),
                    'min_height':max(r['min_height'] for r in rows),'height':max(r['height'] for r in rows)}
        rows=[tree_measure(k,w,path+'/'+str(i)) for i,k in enumerate(kids)]
        if node.get('sizing','weighted')=='content':
            return {'min_width':max(r['min_width'] for r in rows),'min_height':sum(r['min_height'] for r in rows)+gap*(len(kids)-1),'height':sum(r['height'] for r in rows)+gap*(len(kids)-1)}
        if node.get('fit')=='min-content':
            return {'min_width':max(r['min_width'] for r in rows),'min_height':sum(r['min_height'] for r in rows)+gap*(len(kids)-1),'height':sum(r['height'] for r in rows)+gap*(len(kids)-1)}
        fraction=[v/sum(weights) for v in weights]
        return {'min_width':max(r['min_width'] for r in rows),'min_height':max(r['min_height']/f for r,f in zip(rows,fraction))+gap*(len(kids)-1),'height':max(r['height']/f for r,f in zip(rows,fraction))+gap*(len(kids)-1)}
    placed=[]
    def allocate(node,box,path):
        x,y,w,h=box
        if node['type']=='component':
            ident=node['component'];need=cm(ident,w,path)
            if h+1<need['min_height']:raise ValueError(f'{path} [{ident}]: 可用高度 {h:.0f}px，当前内容需要 {need["min_height"]:.0f}px')
            placed.append({'path':path,'component':ident,'box':[round(v,3) for v in box],'measured':need});return
        kids=node['children'];gap=node.get('gap',24);weights=node.get('weights',[1]*len(kids))
        if node['type']=='column' and node.get('sizing','weighted')=='content':
            heights=[tree_measure(k,w,path+'/'+str(i))['height'] for i,k in enumerate(kids)]
            used=0
            for i,hh in enumerate(heights):
                if used+hh>h+1:raise ValueError(f'{path}/{i}: 可用高度 {max(0,h-used):.0f}px，当前内容需要 {hh:.0f}px')
                used+=hh+gap
            rects=vstack(None,x/96,y/96,w/96,[(hh/96,lambda *_:None) for hh in heights],gap=gap/96,bottom=(y+h)/96,anchor=node.get('align','top'))
            rects=[tuple(v*96 for v in r) for r in rects]
        else:
            if node['type']=='column':mins=[tree_measure(k,w,path+'/'+str(i))['min_height'] for i,k in enumerate(kids)]
            else:mins=[min_width(k) for k in kids]
            adjusted=_weights(h if node['type']=='column' else w,gap,weights,mins,node.get('fit','strict'),path)
            rects=split_regions(box,len(kids),vertical=node['type']=='column',weights=adjusted,gap=gap)
        for i,(kid,rect) in enumerate(zip(kids,rects)):allocate(kid,rect,path+'/'+str(i))
    allocate(compose['regions'],area,path)
    return placed

def draw_compose(scene,compose,area,base):
    placed=plan_regions(compose,area,scene.theme,base,scene.page['id']+'.body');scene.regions=placed
    for row in placed:
        draw(compose['components'][row['component']],row['box'],scene.theme,scene,base=base,component_id=row['component'],region_path=row['path'])
    return 'regions'


def compose_issues(page,nodes):
    """Check source-declared regions against actual native objects, not a redraw."""
    from .page_design import geometry_issues
    from .page_style import body_area
    style=page['_page_style'];pid=page['id'];issues=[]
    try:
        placed=plan_regions(page['compose'],page.get('_body_area') or body_area(style,page.get('title',''),page.get('lead','')),style,Path(page.get('_base_dir','.')),pid+'.body')
    except (ValueError,OSError) as exc:return [pid+': 无法核验区域 '+str(exc)]
    prefixes=[]
    for row in placed:
        ident=row['component'];prefix=pid+'.components.'+ident+'.';prefixes.append(prefix)
        actual=[n for n in nodes if n['id'].startswith(prefix)]
        if not actual:issues.append(row['path']+' ['+ident+']: 组件实际对象缺失');continue
        issues.extend(row['path']+' ['+ident+']: '+issue for issue in region_issues(row['box'],actual))
        child=page['compose']['components'][ident];cp=copy.deepcopy(child['page']);cp['id']=prefix[:-1]
        if child['kind']=='canvas':cp['_canvas_area']=row['box']
        if child['kind'] not in ('text','image'):issues.extend(geometry_issues(cp,actual))
        if child['kind']=='text':
            by_name={n['id']:n for n in actual}
            for i,item in enumerate(cp['items']):
                for key in ('label','detail'):
                    name=prefix+'text'+str(i)+'.'+key
                    if item.get(key) and by_name.get(name,{}).get('kind')!='text':issues.append(name+': 文字组件内容对象缺失')
        elif child['kind']=='image' and not any(n['id']==prefix+'evidence' and n['kind']=='image' for n in actual):issues.append(prefix+'evidence: 实际图片缺失')
        if any(n['id'].startswith(prefix+'furniture.') or n['id'] in (prefix+'title',prefix+'lead') for n in actual):issues.append(prefix+'组件重复生成页面标题或页脚')
    if any('.components.' in n['id'] and not any(n['id'].startswith(p) for p in prefixes) for n in nodes):issues.append(pid+': 出现未声明的组件对象')
    return issues

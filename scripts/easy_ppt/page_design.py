"""Executable page intent and checks independent of the layout generator.

The model chooses supported compositions; this module never draws or infers a
contract from the finished file. Geometry checks measure declared relationships,
not whether a second invocation of the generator reproduces the same mistake.
"""
import copy

LAYOUTS={
    'cover':('cover-left','cover-center'), 'claim':('claim',),
    'points':('columns','grid','stack','focus-left','focus-right','artifacts'),
    'pairs':('rows',), 'steps':('horizontal','vertical','outcome','artifacts'),
    'cycle':('horizontal','vertical','artifacts'), 'timeline':('horizontal','vertical','artifacts'),
    'alternatives':('options','previews','focus-previews'), 'merge':('converge-right','converge-down'),
    'routes':('converge-check',), 'metrics':('metrics',), 'chart':('chart',),
    'table':('table',), 'evidence':('image-left','image-right'), 'diagram':('layered-down','layered-right'), 'compose':('regions',), 'canvas':('authored',),
}
VISUALS={'text','diagram','artifacts','previews','chart','table','image','composite','authored'}


def complete(design):
    return isinstance(design,dict) and {'message','layout','visual'}<=set(design) and design.get('status')!='pending'


def page_kind(page):
    return page['composition'][5:]


def normalize_design(value,page,units):
    pid=page['id'];kind=page_kind(page)
    if value=={'status':'pending'}:return copy.deepcopy(value)
    allowed={'message','layout','focus','visual','carrier','anchor','footer','repeat_basis'}
    if not isinstance(value,dict) or set(value)-allowed:
        raise ValueError(pid+': design 仅接受 '+'/'.join(sorted(allowed))+'；用 --catalog 查看可执行构图')
    if 'carrier' in value and value['carrier'] not in ('graphic','text'):
        raise ValueError(pid+': design.carrier 仅接受 graphic/text；声明本页由图形还是文字承担表达')
    if 'anchor' in value and not (isinstance(value['anchor'],str) and value['anchor'].strip()):
        raise ValueError(pid+': design.anchor 须为画面中承担视觉重心的对象 id')
    if 'footer' in value and type(value['footer']) is not bool:
        raise ValueError(pid+': design.footer 须为布尔值；内容页默认自动带页脚与页码')
    if 'repeat_basis' in value and not (isinstance(value['repeat_basis'],str) and value['repeat_basis'].strip()):
        raise ValueError(pid+': design.repeat_basis 须说明本页为何与前一页共用相同构图')
    if not isinstance(value.get('message'),str) or not value['message'].strip():
        raise ValueError(pid+': design.message 需要说明本页要传达什么')
    layout=value.get('layout')
    if layout not in LAYOUTS[kind]:
        raise ValueError(pid+': 不支持 design.layout='+repr(layout)+'；'+kind+' 可用 '+', '.join(LAYOUTS[kind]))
    result=copy.deepcopy(value);items=page.get('items',[])
    if layout in ('focus-left','focus-right'):
        focus=value.get('focus')
        if type(focus) is not int or not 1<=focus<=len(items):
            raise ValueError(pid+': 主次构图须用 focus 指定本页第几项为重点（从1开始）')
    elif layout=='outcome':
        if not 2<=len(items)<=3:raise ValueError(pid+': outcome 需要2–3个实际步骤')
        if 'focus' in value and value['focus']!=len(items):raise ValueError(pid+': outcome 的焦点须为末步产物')
        result['focus']=len(items)
    elif layout=='focus-previews':
        if type(value.get('focus')) is not int or not 1<=value['focus']<=len(page.get('options',[])):
            raise ValueError(pid+': focus-previews 用 focus 指定要放大的真实选项')
    elif kind=='diagram':
        if 'focus' in value and (type(value['focus']) is not int or not 1<=value['focus']<=len(page['graph']['nodes'])):
            raise ValueError(pid+': diagram.focus 须指向实际节点序号')
    elif 'focus' in value:raise ValueError(pid+': 当前构图不消费 focus，请选择 focus-left/focus-right/outcome')
    illustrated=any(i.get('visual') for i in items)
    if layout=='artifacts' and (not 2<=len(items)<=3 or not all(i.get('visual') for i in items)):
        raise ValueError(pid+': artifacts 构图需要2–3项实际对象示意')
    if illustrated and kind in ('points','steps','cycle','timeline') and layout not in ('artifacts','focus-left','focus-right','outcome'):
        raise ValueError(pid+': 已指定对象示意，请使用 artifacts 或支持对象的主次构图，不能忽略 design.layout')
    visual=value.get('visual')
    if not isinstance(visual,dict) or set(visual)-{'kind','ref','refs','basis'} or visual.get('kind') not in VISUALS:
        raise ValueError(pid+': design.visual 需要有效 kind，以及 ref/refs 或文字表达的 basis')
    vk=visual['kind']
    compatible={'diagram':{'steps','cycle','timeline','pairs','merge','routes','alternatives','diagram'},
                'artifacts':{'points','steps','cycle','timeline'},'previews':{'alternatives'},
                'chart':{'chart'},'table':{'table'},'image':{'evidence'},'composite':{'compose'},'authored':{'canvas'}}
    if vk!='text' and kind not in compatible[vk]:
        raise ValueError(pid+': '+kind+' 不能兑现 '+vk+' 主视觉；请选择真实内容关系或文字依据')
    if vk=='text':
        if kind in ('chart','table','evidence','diagram','compose','canvas') or layout in ('artifacts','previews','focus-previews') or illustrated:
            raise ValueError(pid+': 当前内容已有明确视觉载体，不能用 text 绕过对象检查')
        if not isinstance(visual.get('basis'),str) or not visual['basis'].strip():
            raise ValueError(pid+': 文字表达须提供 design.visual.basis，说明本页为何以文字承载')
    elif 'basis' in visual:raise ValueError(pid+': basis 只用于文字表达；图形须绑定实际来源')
    if vk=='artifacts' and not (illustrated and all(i.get('visual') for i in items)):
        raise ValueError(pid+': artifacts 主视觉没有实际对象示意')
    if vk=='previews' or layout in ('previews','focus-previews'):
        if vk!='previews' or not all(i.get('image') for i in page.get('options',[])):
            raise ValueError(pid+': previews 需要每个真实选项的实际图片，不能用文字占位')
    if vk=='diagram' and (layout=='previews' or (illustrated and layout=='artifacts')):
        raise ValueError(pid+': 请按实际载体声明 previews/artifacts，不能把对象展示冒充关系图')
    if 'ref' in visual and 'refs' in visual:raise ValueError(pid+': visual 的 ref/refs 只填一种')
    refs=visual.get('refs',[visual['ref']] if 'ref' in visual else [])
    if not isinstance(refs,list):raise ValueError(pid+': design.visual.refs 须为数组')
    source=[]
    for ref in refs:
        ref=pid+'.body.'+str(ref) if type(ref) is int and ref>0 else ref
        if not isinstance(ref,str) or ref not in units or not ref.startswith(pid+'.') or ref in source:
            raise ValueError(pid+': 主视觉来源无效、重复或越页 '+repr(ref))
        source.append(ref)
    if vk!='text' and not source:raise ValueError(pid+': 主视觉须用 ref/refs 绑定本页原稿')
    def represented(value):
        if isinstance(value,dict):return set(value.get('source',[])) | set().union(*(represented(v) for k,v in value.items() if k not in ('source','design')))
        if isinstance(value,list):return set().union(*(represented(v) for v in value))
        return set()
    carrier=page.get('image') if vk=='image' else page.get('options') if vk=='previews' else {k:v for k,v in page.items() if k not in ('notes','design')}
    bound=represented(carrier)
    if vk=='text' and page.get('title',units.get(pid+'.title')):bound.add(pid+'.title')
    if not set(source)<=bound:raise ValueError(pid+': 主视觉来源不属于实际绑定的主体对象；不能用设计说明代替信息上屏')
    if value.get('carrier')=='graphic' and vk=='text':
        raise ValueError(pid+': carrier=graphic 与 visual.kind=text 冲突；图形承载须绑定真实 path/icon/chart/table/image')
    result['visual']={k:v for k,v in visual.items() if k not in ('ref','refs')}
    result['visual']['source']=source
    return result


def require_designs(raw,ids=None):
    if raw.get('version')!=3:return
    missing=[p['id'] for p in raw['pages'] if (ids is None or p['id'] in ids) and not complete(p.get('design'))]
    if missing:raise ValueError('逐页设计尚未完成：'+', '.join(missing)+'；补齐 design 的表达目标、可执行构图与视觉载体，再生成正式稿')


def main_prefixes(page):
    kind=page_kind(page);n=len(page.get('items',[]))
    if kind in ('points','metrics'):return [('item' if kind=='points' else 'metric')+str(i) for i in range(n)]
    if kind in ('steps','cycle','timeline'):return ['step'+str(i) for i in range(n)]
    if kind=='merge':return ['input'+str(i) for i in range(len(page['inputs']))]+['output']
    if kind=='routes':return ['input'+str(i) for i in range(len(page['paths']))]+['output','check']
    if kind=='alternatives':return ['option'+str(i) for i in range(len(page['options']))]+['decision']
    if kind=='diagram':return ['graph.node.'+n['id'] for n in page['graph']['nodes']]
    return []


def graphic_contract(page,number):
    """Bindings are derived from chosen components, never from observed output."""
    d=page['design'];kind=page_kind(page);vk=d['visual']['kind'];pid=page['id']
    if vk=='authored':
        from .canvas import TYPES
        return {'page':number,'required_types':{pid+'.canvas.'+v['id']:{'icon':'vector','path':'vector','connector':'line'}.get(v['type'],v['type']) for v in page['canvas']['objects']}}
    if vk=='composite':
        return {'page':number,'components':{ident:graphic_contract(dict(c['page'],id=pid+'.components.'+ident),number) for ident,c in page['compose']['components'].items()}}
    if vk=='text':return {'page':number,'visual':{'exception':{'type':'no-supported-relation','basis':d['visual']['basis']}}}
    names=[];relations=[];types={}
    def add(name,typ=None):
        if name not in names:names.append(name)
        if typ:types[name]=typ
        return 'name:'+pid+'.'+name
    def rel(mode,members):relations.append({'type':mode,'members':members})
    prefixes=main_prefixes(page)
    if vk=='diagram':
        if kind=='diagram':
            for node in page['graph']['nodes']:
                add('graph.node.'+node['id']+'.box','shape')
                add('graph.node.'+node['id']+'.label','text')
                if node.get('detail'):add('graph.node.'+node['id']+'.detail','text')
            for edge in page['graph']['edges']:
                add('graph.edge.'+edge['from']+'.'+edge['to'],'line')
                rel('top-to-bottom' if d['layout']=='layered-down' else 'left-to-right',
                    ['name:'+pid+'.graph.node.'+i+'.label' for i in (edge['from'],edge['to'])])
            for i,note in enumerate(page['graph'].get('annotations',[])):
                for suffix,typ in (('marker','shape'),('number','text'),('note.label','text')):add('graph.annotation.'+str(i)+'.'+suffix,typ)
                if note.get('detail'):add('graph.annotation.'+str(i)+'.note.detail','text')
            if page['graph'].get('caption'):
                for key in ('label','detail'):
                    if page['graph']['caption'].get(key):add('graph.caption.'+key,'text')
        elif kind=='pairs':
            for i in range(len(page['items'])):
                left=add('pair%d.left'%i,'text');right=add('pair%d.right'%i,'text')
                add('edge-left%d-right%d'%(i,i),'line');rel('left-to-right',[left,right])
        else:
            labels={p:add(p+('.label' if p!='decision' else ''),'text') for p in prefixes}
            if kind in ('steps','cycle','timeline'):
                for a,b in zip(prefixes,prefixes[1:]):add('edge-'+a+'-'+b,'line')
                if d['layout']=='outcome':
                    for p in prefixes[:-1]:rel('left-to-right',[labels[p],labels[prefixes[-1]]])
                else:rel('left-to-right' if d['layout']=='horizontal' else 'top-to-bottom',[labels[p] for p in prefixes])
                if kind=='cycle':add('return-up' if d['layout']=='horizontal' else 'return-entry','line')
                if d['layout'] in ('horizontal','vertical'):
                    for p in prefixes:add(p+'.marker','shape')
            elif kind in ('merge','routes'):
                for p in prefixes:
                    if p.startswith('input'):
                        add('edge-'+p+'-output','line')
                        rel('top-to-bottom' if d['layout']=='converge-down' else 'left-to-right',[labels[p],labels['output']])
                if kind=='routes':
                    add('edge-output-check','line');add('return-up','line');rel('left-to-right',[labels['output'],labels['check']])
            elif kind=='alternatives':
                for p in prefixes[:-1]:
                    add(p+'.edge','line');rel('top-to-bottom',[labels[p],labels['decision']])
    elif vk=='artifacts':
        papers=[add('object%d.paper'%i,'shape') for i in range(len(page['items']))]
        rel('separate',papers)
        if kind in ('steps','cycle','timeline'):
            for a,b in zip(prefixes,prefixes[1:]):add('edge-'+a+'-'+b,'line')
            if d['layout']=='outcome':
                for paper in papers[:-1]:rel('left-to-right',[paper,papers[-1]])
            else:rel('left-to-right',papers)
            if kind=='cycle':add('return-up','line')
    elif vk=='chart':add('chart','chart')
    elif vk=='table':add('table','table')
    elif vk=='image':add('evidence','image')
    elif vk=='previews':
        for i in range(len(page['options'])):add('option%d.preview'%i,'image')
        if d['layout']=='focus-previews':
            focus=d['focus']-1
            others=[i for i in range(len(page['options'])) if i!=focus]
            for i in others:rel('left-to-right',['name:'+pid+'.option%d.preview'%n for n in (focus,i)])
            if len(others)>1:rel('top-to-bottom',['name:'+pid+'.option%d.preview'%i for i in others])
        else:rel('left-to-right',['name:'+pid+'.option%d.preview'%i for i in range(len(page['options']))])
    visual={'object_id':'main','message':d['message'],'form':d['layout'],
            'replaces':d['visual']['source'],'bindings':['name:'+pid+'.'+n for n in names],'relations':relations}
    return {'page':number,'objects':[{'id':'main','kind':'chart' if vk=='chart' else 'diagram','source_ids':d['visual']['source']}],
            'visual':visual,'required_types':{pid+'.'+n:t for n,t in types.items()}}


def geometry_issues(page,nodes):
    """Check intent using observable bounds/types, without calling any renderer."""
    d=page.get('design')
    if not complete(d):return []
    if page_kind(page)=='canvas':
        from .canvas import canvas_issues
        return canvas_issues(page,nodes)
    if page_kind(page)=='compose':
        from .regions import compose_issues
        return compose_issues(page,nodes)
    pid=page['id'];layout=d['layout'];issues=[];by_name={n['id']:n for n in nodes}
    expected=graphic_contract(page,1)
    for name,kind in expected.get('required_types',{}).items():
        node=by_name.get(name)
        if node is None or node['kind']!=kind:issues.append(pid+': 设计要求的实际 '+kind+' 对象缺失或类型错误：'+name)
    for relation in expected.get('visual',{}).get('relations',[]):
        targets=[by_name.get(name.removeprefix('name:')) for name in relation['members']]
        if any(n is None for n in targets):continue
        boxes=[n['box'] for n in targets];mode=relation['type'];good=True
        if mode in ('left-to-right','top-to-bottom'):
            axis=0 if mode=='left-to-right' else 1
            centers=[b[axis]+b[axis+2]/2 for b in boxes]
            good=all(b-a>2 for a,b in zip(centers,centers[1:]))
        elif mode=='separate':
            good=all(min(a[0]+a[2],b[0]+b[2])-max(a[0],b[0])<=2 or min(a[1]+a[3],b[1]+b[3])-max(a[1],b[1])<=2 for i,a in enumerate(boxes) for b in boxes[i+1:])
        if not good:issues.append(pid+': 实际主体未实现空间关系 '+mode)
    if page_kind(page)=='diagram':
        from vendor.slide_maker_geometry import edge_point,_clip_segment
        for edge in page['graph']['edges']:
            a=by_name.get(pid+'.graph.node.'+edge['from']+'.box')
            b=by_name.get(pid+'.graph.node.'+edge['to']+'.box')
            line=by_name.get(pid+'.graph.edge.'+edge['from']+'.'+edge['to'])
            if not a or not b or not line:continue
            ra,rb=a['box'],b['box'];ca=(ra[0]+ra[2]/2,ra[1]+ra[3]/2);cb=(rb[0]+rb[2]/2,rb[1]+rb[3]/2)
            p0,p1=edge_point(ra,cb,inset=-6),edge_point(rb,ca,inset=-6)
            x,y,w,h=line['box']
            if any(abs(actual-target)>3 for actual,target in zip((x,y,x+w,y+h),(*p0,*p1))):
                issues.append(pid+': 实际连线未连接声明的节点边界 '+edge['from']+'→'+edge['to'])
            for node in page['graph']['nodes']:
                if node['id'] in (edge['from'],edge['to']):continue
                other=by_name.get(pid+'.graph.node.'+node['id']+'.box')
                if not other:continue
                ox,oy,ow,oh=other['box'];ox+=4;oy+=4;ow-=8;oh-=8
                if ow>0 and oh>0 and _clip_segment((x-ox,y-oy),(x+w-ox,y+h-oy),ow,oh):
                    issues.append(pid+': 连线穿过无关节点 '+node['id']+'；请调整构图，不会隐藏关系')
        for i,note in enumerate(page['graph'].get('annotations',[])):
            target=note['target'];ident='graph.node.'+target['node']+'.box' if 'node' in target else 'graph.edge.'+'.'.join(target['edge'])
            actual=by_name.get(pid+'.'+ident);mark=by_name.get(pid+'.graph.annotation.'+str(i)+'.marker')
            if actual and mark:
                tx,ty,tw,th=actual['box'];expected_xy=(tx+tw-24,ty+th+4) if 'node' in target else (tx+tw/2+4,ty+th/2+4)
                if any(abs(a-b)>3 for a,b in zip(mark['box'][:2],expected_xy)):issues.append(pid+': 注释标记未绑定声明的节点或关系 '+str(i+1))
        declared={pid+'.graph.edge.'+e['from']+'.'+e['to'] for e in page['graph']['edges']}
        if any(n['kind']=='line' and n['id'] not in declared for n in nodes if n['id'].startswith(pid+'.graph.')):issues.append(pid+': 关系图出现未声明的连线')
        if 'focus' in d:
            graph_nodes=page['graph']['nodes'];index=d['focus']-1
            focus=by_name.get(pid+'.graph.node.'+graph_nodes[index]['id']+'.label')
            sizes=[by_name.get(pid+'.graph.node.'+n['id']+'.label',{}).get('size',0) for i,n in enumerate(graph_nodes) if i!=index]
            if not focus or focus.get('size',0)<1.25*max(sizes or [0]):issues.append(pid+': 图中焦点没有实际字号优势')
    if layout=='focus-previews':
        pictures=[by_name.get(pid+'.option%d.preview'%i) for i in range(len(page['options']))]
        if all(pictures):
            focus=pictures[d['focus']-1]['box'];others=[n['box'] for i,n in enumerate(pictures) if i!=d['focus']-1]
            if focus[2]*focus[3]<1.5*max(b[2]*b[3] for b in others):issues.append(pid+': 主预览没有实际面积优势')
    def group(prefix):
        found=[n for n in nodes if (n['id']==pid+'.'+prefix or n['id'].startswith(pid+'.'+prefix+'.')) and n['kind'] in ('text','image','chart','table','vector')]
        # Artifact drawings belong to the corresponding semantic content item.
        index=prefix[4:] if prefix.startswith(('item','step')) else None
        if index is not None:found.extend(n for n in nodes if n['id'].startswith(pid+'.object'+index+'.') and not n['id'].endswith('.bar'))
        if not found:return None
        x=min(n['box'][0] for n in found);y=min(n['box'][1] for n in found)
        return [x,y,max(n['box'][0]+n['box'][2] for n in found)-x,max(n['box'][1]+n['box'][3] for n in found)-y]
    prefixes=main_prefixes(page);boxes=[group(p) for p in prefixes]
    if prefixes and any(b is None for b in boxes):issues.append(pid+': 设计中的主体内容组缺失')
    elif boxes:
        if layout in ('columns','stack','horizontal','vertical'):
            axis=0 if layout in ('columns','horizontal') else 1
            centers=[b[axis]+b[axis+2]/2 for b in boxes]
            if not all(b-a>2 for a,b in zip(centers,centers[1:])):issues.append(pid+': 未实现声明的 '+layout+' 阅读方向')
            if layout in ('columns','stack'):
                same=1-axis
                if max(b[same] for b in boxes)-min(b[same] for b in boxes)>4:issues.append(pid+': 同级内容未按 '+layout+' 对齐')
        if layout=='grid':
            if len(boxes)>2 and (abs(boxes[0][1]-boxes[1][1])>4 or boxes[2][1]<=boxes[0][1]+4):
                issues.append(pid+': 未实现声明的两列 grid')
        if layout in ('focus-left','focus-right','outcome'):
            index=d['focus']-1;focus=boxes[index];others=[b for i,b in enumerate(boxes) if i!=index]
            left=layout!='focus-right' and layout!='outcome'
            fx=focus[0]+focus[2]/2
            if not all((fx<b[0]+b[2]/2 if left else fx>b[0]+b[2]/2) for b in others):issues.append(pid+': 焦点位置未实现 '+layout)
            label=by_name.get(pid+'.'+prefixes[index]+'.label')
            sizes=[by_name.get(pid+'.'+p+'.label',{}).get('size',0) for i,p in enumerate(prefixes) if i!=index]
            dominant=label and label.get('size',0)>=1.25*max(sizes or [0]) and label.get('size',0)>0
            if not dominant and focus[2]<1.3*max(b[2] for b in others):issues.append(pid+': 声明的焦点没有实际字号或尺度优势')
    if layout in ('image-left','image-right'):
        image=by_name.get(pid+'.evidence');text_nodes=[n for n in nodes if n['id'].startswith(pid+'.evidence-note')]
        if image and text_nodes:
            ix,_,iw,_=image['box'];tx=min(n['box'][0] for n in text_nodes)
            tr=max(n['box'][0]+n['box'][2] for n in text_nodes)
            if (layout=='image-left' and ix+iw>tx+4) or (layout=='image-right' and ix<tr-4):issues.append(pid+': 图文位置未实现 '+layout)
    if layout=='cover-center':
        title=by_name.get(pid+'.title')
        if title and (abs(title['box'][0]+title['box'][2]/2-(page.get('_page_style',{}).get('margins',[44,64,66,64])[3]+1280-page.get('_page_style',{}).get('margins',[44,64,66,64])[1])/2)>4 or title.get('align')!='center'):
            issues.append(pid+': 封面标题未实现居中构图')
    if layout=='cover-left':
        title=by_name.get(pid+'.title')
        if title and title.get('align','left')!='left':issues.append(pid+': 封面标题未实现左对齐构图')
    if page.get('notes'):
        notes=[n for n in nodes if n['id'].startswith(pid+'.note') and n['kind']=='text']
        main=[n for n in nodes if any(n['id'].startswith(pid+'.'+p+'.') for p in prefixes) and n['kind']=='text']
        if len(notes)!=len(page['notes']):issues.append(pid+': 从属说明未完整生成')
        elif main and (max(n.get('size',0) for n in notes)>=min(n.get('size',0) for n in main)
                       or min(n['box'][1] for n in notes)<max(n['box'][1]+n['box'][3] for n in main)):
            issues.append(pid+': 补充说明未与主体保持从属层级和独立区域')
    return issues


def inspect_design(pptx,spec,ids,units):
    """Validate declared design against actual file plus legacy graphic checks."""
    from pptx import Presentation
    from visual_contract import check_graphics,visual_plan_issues
    from validate_layout import inventory
    pages={p['id']:p for p in spec['pages']};prs=Presentation(pptx);errors=[];checked=[];missing=[]
    geometry=inventory(pptx,canvas=(1280,720))['pages']
    for number,pid in enumerate(ids,1):
        page=pages[pid]
        if not complete(page.get('design')):missing.append(pid);continue
        if number>len(prs.slides):errors.append(pid+': 设计页在实际文件中缺失');continue
        nodes=[];meta={r['name']:r for r in geometry[number-1]}
        def collect(shapes):
            for shape in shapes:
                row=meta.get(shape.name)
                if row is None:continue
                kind='chart' if shape.has_chart else 'table' if shape.has_table else 'image' if int(shape.shape_type)==13 else 'line' if int(shape.shape_type)==9 else 'text' if int(shape.shape_type)==17 else 'vector' if shape._element.xpath('.//a:custGeom') else 'shape'
                sizes=[r.font.size.pt/.75 for p in shape.text_frame.paragraphs for r in p.runs if r.font.size] if shape.has_text_frame else []
                align='center' if shape.has_text_frame and any(p.alignment==2 for p in shape.text_frame.paragraphs) else 'left'
                box=row['bbox']
                if kind=='line':
                    sw,sh=prs.slide_width,prs.slide_height
                    box=[shape.begin_x/sw*1280,shape.begin_y/sh*720,
                         (shape.end_x-shape.begin_x)/sw*1280,(shape.end_y-shape.begin_y)/sh*720]
                nodes.append({'id':shape.name,'kind':kind,'box':box,'size':max(sizes or [0]),'align':align,**({'text':shape.text} if kind=='text' else {})})
                if row['unverified']:errors.append(pid+': 设计对象几何未验证：'+shape.name)
                if int(shape.shape_type)==6:collect(shape.shapes)
        collect(prs.slides[number-1].shapes)
        errors.extend(geometry_issues(page,nodes))
        item=graphic_contract(page,number);vk=page['design']['visual']['kind']
        if vk in ('diagram','artifacts','chart'):
            plan={'mode':'visual','pages':[item]}
            errors.extend(visual_plan_issues(plan,{number:{k:v for k,v in units.items() if k.startswith(pid+'.')}}))
            # An open two-step relation legitimately has two labels and one
            # connector. Required native edges/types are checked above.
            errors.extend(check_graphics(pptx,plan,min_graphics=1))
        if vk=='composite':
            for ident,component in page['compose']['components'].items():
                cp=copy.deepcopy(component['page']);cp['id']=pid+'.components.'+ident
                if cp['design']['visual']['kind'] in ('diagram','artifacts','chart'):
                    plan={'mode':'visual','pages':[graphic_contract(cp,number)]}
                    errors.extend(visual_plan_issues(plan,{number:{k:v for k,v in units.items() if k.startswith(pid+'.')}}))
                    errors.extend(check_graphics(pptx,plan,min_graphics=1))
        checked.append(pid)
    return {'status':'checked' if not missing else 'partial' if checked else 'missing','checked_pages':checked,
            'missing_pages':missing,'errors':sorted(set(errors)),
            'limits':'Checks declared intent and actual structure; semantic truth and aesthetic quality require rendered review.'}

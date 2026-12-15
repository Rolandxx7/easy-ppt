"""Resolve semantic content and explicit page design; the engine owns coordinates."""
import copy
import re
from .contract import source_units, numbers
from .visuals import icon_catalog

PAYLOADS=('cover','claim','points','pairs','steps','cycle','alternatives','merge','routes','chart','table','evidence','metrics','timeline','diagram','compose','canvas')
RECIPES={'cover':('cover','statement'),'claim':('statement','statement'),'points':('parallel','parallel'),
 'pairs':('comparison','comparison'),'steps':('process','sequence'),'cycle':('feedback','cycle'),
 'alternatives':('choice','choice'),'merge':('merge','convergence'),'routes':('routes','routes'),
 'chart':('chart','quantitative'),'table':('table','matrix'),'evidence':('image_text','illustration'),
 'metrics':('parallel','parallel'),'timeline':('process','sequence'),'diagram':('diagram','directed-graph'),'compose':('composition','composite'),'canvas':('canvas','authored')}

def check_icon_group(values,pid,context):
    if any(value.get('icon') for value in values) and not all(value.get('icon') for value in values):
        missing=[str(i+1) for i,value in enumerate(values) if not value.get('icon')]
        raise ValueError(pid+': '+context+' 同组图标不完整，第'+', '.join(missing)+'项未指定 icon；请按语义补齐，或整组不使用图标')


def source_refs(item,pid,units):
    raw=item.get('refs',item.get('ref'))
    if raw is None:raise ValueError(pid+': 内容项缺少 ref/refs；使用来源序号，不需要编写布局')
    raw=raw if isinstance(raw,list) else [raw]
    refs=[]
    for ref in raw:
        if type(ref) is int and ref>0:ref=pid+'.body.'+str(ref)
        if not isinstance(ref,str) or ref not in units or not ref.startswith(pid+'.'):raise ValueError(pid+': 无效或越页来源 '+str(ref))
        refs.append(ref)
    if not refs or len(refs)!=len(set(refs)):raise ValueError(pid+': 来源不能为空或重复')
    return refs


ORIGIN_KINDS=('generated','searched','user')
def check_origin(value,context):
    """Where a picture came from: made by a host image tool, found on the web (with its
    URL, so the licence can be checked), or supplied by the user. Searched pictures must
    name their source; the deck report lists every picture's origin."""
    if value is None:return None
    if not isinstance(value,dict) or set(value)-{'kind','url','note'} or not isinstance(value.get('kind'),str) or value['kind'] not in ORIGIN_KINDS:
        raise ValueError(context+': origin 需要 kind（generated/searched/user），可选 url 与 note')
    if value['kind']=='searched' and not (isinstance(value.get('url'),str) and re.fullmatch(r'https?://\S+',value['url'])):
        raise ValueError(context+': 检索取得的图片必须在 origin.url 记录原网页或原图地址')
    for key in ('url','note'):
        if key in value and not isinstance(value[key],str):raise ValueError(context+': origin.'+key+' 须为字符串')
    return copy.deepcopy(value)


def bind(raw,pid,units,extra=(),*,verify_numbers=True):
    if isinstance(raw,(str,int)):raw={'ref':raw}
    if not isinstance(raw,dict):raise ValueError(pid+': 内容项须为来源序号或对象')
    allowed={'ref','refs','label','detail','text','image','icon','visual'}|set(extra)
    if set(raw)-allowed:raise ValueError(pid+': 未知内容字段 '+', '.join(sorted(set(raw)-allowed)))
    if 'ref' in raw and 'refs' in raw:raise ValueError(pid+': ref 和 refs 只填一种')
    result={k:copy.deepcopy(v) for k,v in raw.items() if k not in ('ref','refs','text')}
    refs=source_refs(raw,pid,units);result['source']=refs
    if not any(k in raw for k in ('label','detail','text')) and not extra:
        text='\n'.join(units[r] for r in refs)
    else:text=raw.get('text')
    if text is not None:
        if not isinstance(text,str):raise ValueError(pid+': text 须为字符串')
        if 'label' in raw or 'detail' in raw:raise ValueError(pid+': text 与 label/detail 不要重复填写')
        parts=re.split(r'[：:]',text,maxsplit=1)
        result['label']=parts[0] if len(parts)==2 and len(parts[0])<=16 else text
        if len(parts)==2 and len(parts[0])<=16:result['detail']=parts[1].strip()
    for key in ('label','detail','image','icon','visual'):
        if key in result and not isinstance(result[key],str):raise ValueError(pid+': '+key+' 须为字符串')
    if 'icon' in result:
        if result['icon'] not in icon_catalog():raise ValueError(pid+': 未知图标 '+repr(result['icon'])+'；运行 plan_deck.py --catalog 查看可用名称')
        if result.get('visual'):raise ValueError(pid+': visual 已表达实际对象，不再叠加 icon；请选一种视觉表达')
    if not extra and not any(result.get(k,'').strip() for k in ('label','detail')):raise ValueError(pid+': 内容不能为空，来源引用不能代替实际表达')
    def visible(x):
        if isinstance(x,dict):return (str(x.get('value',''))+str(x.get('unit',''))+' '+' '.join(visible(v) for k,v in x.items() if k not in ('value','unit','source','ref','refs','image','path','icon','visual','type')))
        if isinstance(x,list):return ' '.join(visible(v) for v in x)
        return str(x)
    missing=numbers(' '.join(units[r] for r in refs))-numbers(visible(result))
    if verify_numbers and missing:raise ValueError(pid+': 该内容项缺少其来源中的数值 '+', '.join(sorted(missing)))
    return result


def resolve_content(raw,units,selected_ids=None):
    if raw.get('version')!=3:raise ValueError('内容输入版本必须为3')
    if set(raw)-{'version','outline','style','pages','approved_sample','style_selection'}:raise ValueError('内容输入含未知字段；不需要 recipe/relation/composition')
    if not isinstance(raw.get('pages'),list) or not raw['pages']:raise ValueError('pages 须为非空数组')
    out={'version':2,'outline':raw['outline'],'theme':'journal','pages':[],'design':True}
    if raw.get('approved_sample'):out['approved_sample']=raw['approved_sample']
    for page in raw['pages']:
        if not isinstance(page,dict) or not re.fullmatch(r'P[1-9]\d*',page.get('id','')):raise ValueError('内容页需要有效 id，例如 P1')
        if 'draft' in page:
            if selected_ids is not None and page['id'] not in selected_ids:
                # Retain the full page inventory without designing unseen pages.
                # Only an explicitly selected, authored page can be rendered.
                out['pages'].append({'id':page['id'],'recipe':'statement','relation':'statement','items':[]})
                continue
            raise ValueError(page['id']+': source-only draft is not a design; author a concrete page before rendering')
        pid=page['id'];types=[key for key in PAYLOADS if key in page]
        if len(types)!=1:raise ValueError(pid+': 每页只选一种内容关系字段 '+', '.join(PAYLOADS))
        if set(page)-({'id','title','lead','protected','notes','return_label','feedback','design','role','page_style'}|set(PAYLOADS)):raise ValueError(pid+': 不认识的字段；内容写入关系字段，逐页设计写入 design')
        for field in ('title','lead'):
            if field in page and not isinstance(page[field],str):raise ValueError(pid+': '+field+' 省略时直接不填，不用 null')
        kind=types[0];recipe,relation=RECIPES[kind]
        p={k:copy.deepcopy(page[k]) for k in ('id','title','lead','protected','return_label','role','page_style') if k in page}
        p.update(recipe=recipe,relation=relation,composition='auto-'+kind)
        content=page[kind]
        def only_fields(value,allowed,context):
            if isinstance(value,dict) and set(value)-set(allowed):raise ValueError(pid+': '+context+' 含无效字段 '+', '.join(sorted(set(value)-set(allowed))))
        if kind=='chart':only_fields(content,('ref','refs','type','categories','series','unit'),'chart（解释放notes）')
        if kind=='table':only_fields(content,('ref','refs','rows'),'table（解释放notes）')
        if kind=='evidence' and isinstance(content,dict):only_fields(content.get('image'),('ref','refs','path','origin'),'evidence.image（解读放points）')
        if kind in ('cover','claim','points','pairs','steps','cycle','timeline','metrics'):
            values=content if isinstance(content,list) else [content]
            for value in values:
                if isinstance(value,dict) and 'image' in value:raise ValueError(pid+': 实际图片请用evidence，候选预览用alternatives.options.image')
                if isinstance(value,dict) and value.get('visual') and kind not in ('points','steps','cycle','timeline'):raise ValueError(pid+': 此内容类型不消费visual，不能静默忽略对象示意')
        for value in page.get('notes',[]):
            if isinstance(value,dict) and ('image' in value or 'visual' in value):raise ValueError(pid+': notes 使用文字解释，图片证据请用evidence')
        if page.get('feedback'):
            if kind not in ('cycle','routes'):raise ValueError(pid+': feedback 只能对应真实闭环')
            feedback=bind(page['feedback'],pid,units)
            if 'icon' in feedback:raise ValueError(pid+': feedback 使用文字返回说明，不支持 icon')
            p['return_label']=' '.join(feedback.get(k,'') for k in ('label','detail')).strip();p['source']=feedback['source']
        def one(x,extra=()):return bind(x,pid,units,extra)
        def many(x,low=1,high=6,role=None,extra=()):
            if not isinstance(x,list) or not low<=len(x)<=high:raise ValueError(pid+': '+kind+' 需要 %d–%d项'%(low,high))
            result=[one(i,extra) for i in x]
            if role:
                for i in result:i['role']=role
            return result
        notes=many(page['notes'],1,3) if page.get('notes') else []
        if notes and kind not in ('claim','points','chart','table'):raise ValueError(pid+': notes 仅用于主张/并列/图表/表格页，其余说明放入对应 detail')
        if kind=='canvas':
            from .canvas import normalize_canvas
            p['canvas']=normalize_canvas(content,pid,units)
        elif kind=='compose':
            from .regions import normalize_compose
            p['compose']=normalize_compose(content,pid,units)
        elif kind=='cover':
            if content is True:
                p['items']=[one({'refs':[k for k in units if k.startswith(pid+'.body.')],
                                  'text':'\n'.join(v for k,v in units.items() if k.startswith(pid+'.body.'))})] if any(k.startswith(pid+'.body.') for k in units) else []
            else:p['items']=many(content,0,2)
            if notes:raise ValueError(pid+': cover 的补充内容放在 cover 数组内')
        elif kind=='claim':p['items']=[one(content)]+notes
        elif kind in ('points','steps','cycle','timeline'):
            p['items']=many(content,2,6 if kind!='points' else 6)
            if kind=='points' and notes:p['notes']=notes
            elif notes:raise ValueError(pid+': 独有说明放入对应内容项 detail')
        elif kind=='metrics':
            p['items']=many(content,1,4,extra=('value','unit'))
            for i in p['items']:
                if not isinstance(i.get('value'),(str,int,float)) or isinstance(i['value'],bool):raise ValueError(pid+': 指标需要真实 value')
                i['value']=str(i['value']);i.setdefault('unit','')
                if not re.search(r'\d',i['value']):raise ValueError(pid+': metrics.value 需要真实数值，定性主张请用 claim')
                if not isinstance(i['unit'],str) or not i.get('label'):raise ValueError(pid+': 指标需要 label 和字符串 unit')
            if notes:raise ValueError(pid+': 指标口径放在对应 detail，避免数值失去对应关系')
        elif kind=='pairs':
            p['items']=many(content,2,6,extra=('left','right'))
            if any(not i.get('left') or not i.get('right') for i in p['items']):raise ValueError(pid+': pairs 每项需要 left/right')
        elif kind=='alternatives':
            if not isinstance(content,dict) or set(content)-{'options','decision','result','references'}:raise ValueError(pid+': alternatives 需 options/decision，可选 result/references')
            p['options']=many(content.get('options'),2,3,'option');p['decision']=one(content['decision'])
            if content.get('result'):p['result']=one(content['result'])
            if content.get('references'):p['inputs']=many(content['references'],1,1,'input')
        elif kind=='merge':
            if not isinstance(content,dict) or set(content)-{'inputs','output'}:raise ValueError(pid+': merge 需 inputs/output')
            p['inputs']=many(content.get('inputs'),2,4,'input');p['output']=one(content['output'])
        elif kind=='routes':
            if not isinstance(content,dict) or set(content)-{'paths','output','check'}:raise ValueError(pid+': routes 需 paths/output/check')
            p['paths']=many(content.get('paths'),2,3,'path');p['artifact']=one(content['output']);p['check']=one(content['check'])
        elif kind=='chart':
            p['chart']=one(content,('type','categories','series','unit'))
            p['items']=notes
        elif kind=='table':
            p['table']=one(content,('rows',));p['items']=notes
        elif kind=='evidence':
            if not isinstance(content,dict) or set(content)-{'image','points'}:raise ValueError(pid+': evidence 需 image 和 points')
            image=one(content['image'],('path','origin'));check_origin(image.get('origin'),pid+': evidence.image.origin')
            if not isinstance(image.get('path'),str):raise ValueError(pid+': evidence.image.path 需要实际文件路径')
            p['image']=image;p['items']=many(content.get('points'),1,4)
        elif kind=='diagram':
            if not isinstance(content,dict) or set(content)-{'nodes','edges','caption','annotations'}:
                raise ValueError(pid+': diagram 需要 nodes/edges，可选 caption/annotations')
            from .composition import graph_layers
            graph_layers(content)
            for node in content['nodes']:
                only_fields(node,('id','ref','refs','text','label','detail'),'diagram 节点')
            # One source sentence may become several graph nodes. Preserve its
            # values across the nodes bound to THAT source, without demanding
            # that every node repeat the full sentence's numbers.
            nodes=[bind(node,pid,units,('id',),verify_numbers=False) for node in content['nodes']]
            annotations=[]
            raw_annotations=content.get('annotations',[])
            if not isinstance(raw_annotations,list) or len(raw_annotations)>4:raise ValueError(pid+': diagram.annotations 最多4项')
            node_ids={n['id'] for n in nodes};edge_ids={(e['from'],e['to']) for e in content['edges']}
            for note in raw_annotations:
                only_fields(note,('ref','refs','text','label','detail','target'),'diagram.annotations')
                target=note.get('target') if isinstance(note,dict) else None
                if not isinstance(target,dict) or len(target)!=1:raise ValueError(pid+': 注释需要一个 node 或 edge 目标')
                if 'node' in target:
                    if not isinstance(target['node'],str) or target['node'] not in node_ids:raise ValueError(pid+': 注释目标节点不存在')
                elif 'edge' in target:
                    edge=target['edge']
                    if not isinstance(edge,list) or len(edge)!=2 or any(not isinstance(v,str) for v in edge) or tuple(edge) not in edge_ids:raise ValueError(pid+': 注释目标关系不存在')
                else:raise ValueError(pid+': 注释仅可绑定本图节点或关系')
                annotation=bind({k:v for k,v in note.items() if k!='target'},pid,units,verify_numbers=False)
                annotation['target']=copy.deepcopy(target);annotations.append(annotation)
            represented={ref for node in nodes+annotations for ref in node['source']}
            for ref in represented:
                visible=' '.join(node.get('label','')+' '+node.get('detail','') for node in nodes+annotations if ref in node['source'])
                missing=numbers(units[ref])-numbers(visible)
                if missing:raise ValueError(pid+': diagram 节点及绑定注释未保留来源 '+ref+' 的数值 '+', '.join(sorted(missing)))
            p['graph']={'nodes':nodes,'edges':copy.deepcopy(content['edges'])}
            if annotations:p['graph']['annotations']=annotations
            if content.get('caption'):
                only_fields(content['caption'],('ref','refs','text','label','detail'),'diagram.caption')
                p['graph']['caption']=one(content['caption'])
        if kind in ('points','pairs','steps','cycle','timeline','metrics','evidence'):
            check_icon_group(p['items'],pid,kind)
            if kind=='points':check_icon_group(notes,pid,'notes')
        elif kind=='claim':check_icon_group(p['items'][1:],pid,'notes')
        elif kind in ('chart','table'):check_icon_group(p['items'],pid,'notes')
        elif kind=='alternatives':
            check_icon_group(p['options'],pid,'options')
            for value in [p['decision']]+([p['result']] if p.get('result') else [])+p.get('inputs',[]):
                if 'icon' in value:raise ValueError(pid+': 选择动作、结果及参考说明使用文字；图标请放在 options 内')
        elif kind in ('merge','routes'):
            check_icon_group(p['inputs'] if kind=='merge' else p['paths'],pid,'inputs' if kind=='merge' else 'paths')
        if kind=='evidence' and 'icon' in p['image']:raise ValueError(pid+': evidence.image 使用实际图片，不支持 icon')
        for field in ('title','lead'):
            ref=pid+'.'+field
            if field in p and not str(p[field]).strip() and units.get(ref):
                def refs_in(x):
                    if isinstance(x,dict):return set(x.get('source',[])) | set().union(*(refs_in(v) for k,v in x.items() if k!='source'))
                    if isinstance(x,list):return set().union(*(refs_in(v) for v in x))
                    return set()
                if ref not in refs_in(p):raise ValueError(pid+': 省略已有 '+field+' 前，须把独有信息绑定到正文；不能静默删除')
        if 'design' in page:
            from .page_design import normalize_design
            p['design']=normalize_design(page['design'],p,units)
        out['pages'].append(p)
    return out


def scaffold(outline,units,cover=True):
    pages=[]
    ids=sorted({k.split('.')[0] for k in units},key=lambda x:int(x[1:]))
    for pid in ids:
        body=[(int(k.rsplit('.',1)[1]),v) for k,v in units.items() if k.startswith(pid+'.body.')]
        content=[{'ref':n,'text':text} for n,text in body]
        p={'id':pid,'design':{'status':'pending'}}
        if not content or (cover and pid==ids[0] and len(content)<=1 and pid+'.title' in units):p['cover']=True
        elif len(content)==1:p['claim']=content[0]
        else:p['points']=content
        pages.append(p)
    return {'version':3,'outline':str(outline),'style':{'language':'editorial','density':'comfortable'},
            'style_selection':{'status':'pending'},'pages':pages}


def source_draft(outline,units):
    """Inventory source units without prematurely selecting a content relation."""
    ids=sorted({k.split('.')[0] for k in units},key=lambda x:int(x[1:]))
    return {'version':3,'outline':str(outline),'style':{'language':'editorial','density':'comfortable'},
            'style_selection':{'status':'pending'},'pages':[{'id':pid,'draft':{'sources':[{'ref':k,'text':v} for k,v in units.items() if k.startswith(pid+'.') and not k.endswith('.image')]},'design':{'status':'pending'}} for pid in ids]}

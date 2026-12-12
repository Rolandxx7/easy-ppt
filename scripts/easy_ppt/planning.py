"""Small semantic input -> deterministic design choices; no page coordinates from an LLM."""
import copy
import re
from .contract import source_units, numbers

PAYLOADS=('cover','claim','points','pairs','steps','cycle','alternatives','merge','routes','chart','table','evidence','metrics','timeline')
RECIPES={'cover':('cover','statement'),'claim':('statement','statement'),'points':('parallel','parallel'),
 'pairs':('comparison','comparison'),'steps':('process','sequence'),'cycle':('feedback','cycle'),
 'alternatives':('choice','choice'),'merge':('merge','convergence'),'routes':('routes','routes'),
 'chart':('chart','quantitative'),'table':('table','matrix'),'evidence':('image_text','illustration'),
 'metrics':('parallel','parallel'),'timeline':('process','sequence')}
ICON_CUES=(('文稿|文档|资料|材料','file-text'),('风格|配色|设计规范','palette'),('检查|验证|验收|复检','list-checks'),
 ('代码|接口|脚本','braces'),('图片|照片|截图','image'),('流程|步骤|路径','workflow'),('沟通|对话|请求','message-square'))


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


def bind(raw,pid,units,extra=()):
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
    if 'icon' not in result:
        words=' '.join(result.get(k,'') for k in ('label','detail','left','right'))
        for cue,name in ICON_CUES:
            if re.search(cue,words):result['icon']=name;break
    if not extra and not any(result.get(k,'').strip() for k in ('label','detail')):raise ValueError(pid+': 内容不能为空，来源引用不能代替实际表达')
    def visible(x):
        if isinstance(x,dict):return (str(x.get('value',''))+str(x.get('unit',''))+' '+' '.join(visible(v) for k,v in x.items() if k not in ('value','unit','source','ref','refs','image','path','icon','visual','type')))
        if isinstance(x,list):return ' '.join(visible(v) for v in x)
        return str(x)
    missing=numbers(' '.join(units[r] for r in refs))-numbers(visible(result))
    if missing:raise ValueError(pid+': 该内容项缺少其来源中的数值 '+', '.join(sorted(missing)))
    return result


def resolve_content(raw,units):
    if raw.get('version')!=3:raise ValueError('内容输入版本必须为3')
    if set(raw)-{'version','outline','style','pages','approved_sample','style_selection'}:raise ValueError('内容输入含未知字段；不需要 recipe/relation/composition')
    if not isinstance(raw.get('pages'),list) or not raw['pages']:raise ValueError('pages 须为非空数组')
    out={'version':2,'outline':raw['outline'],'theme':'journal','pages':[],'design':True}
    if raw.get('approved_sample'):out['approved_sample']=raw['approved_sample']
    for page in raw['pages']:
        if not isinstance(page,dict) or not re.fullmatch(r'P[1-9]\d*',page.get('id','')):raise ValueError('内容页需要有效 id，例如 P1')
        pid=page['id'];types=[key for key in PAYLOADS if key in page]
        if len(types)!=1:raise ValueError(pid+': 每页只选一种内容关系字段 '+', '.join(PAYLOADS))
        if set(page)-({'id','title','lead','protected','notes','return_label','feedback'}|set(PAYLOADS)):raise ValueError(pid+': 不认识的字段；请只写内容与来源')
        for field in ('title','lead'):
            if field in page and not isinstance(page[field],str):raise ValueError(pid+': '+field+' 省略时直接不填，不用 null')
        kind=types[0];recipe,relation=RECIPES[kind]
        p={k:copy.deepcopy(page[k]) for k in ('id','title','lead','protected','return_label') if k in page}
        p.update(recipe=recipe,relation=relation,composition='auto-'+kind)
        content=page[kind]
        def only_fields(value,allowed,context):
            if isinstance(value,dict) and set(value)-set(allowed):raise ValueError(pid+': '+context+' 含无效字段 '+', '.join(sorted(set(value)-set(allowed))))
        if kind=='chart':only_fields(content,('ref','refs','type','categories','series','unit'),'chart（解释放notes）')
        if kind=='table':only_fields(content,('ref','refs','rows'),'table（解释放notes）')
        if kind=='evidence' and isinstance(content,dict):only_fields(content.get('image'),('ref','refs','path'),'evidence.image（解读放points）')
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
            p['return_label']=' '.join(feedback.get(k,'') for k in ('label','detail')).strip();p['source']=feedback['source']
        def one(x,extra=()):return bind(x,pid,units,extra)
        def many(x,low=1,high=6,role=None,extra=()):
            if not isinstance(x,list) or not low<=len(x)<=high:raise ValueError(pid+': '+kind+' 需要 %d–%d项'%(low,high))
            result=[one(i,extra) for i in x]
            if role:
                for i in result:i['role']=role
            return result
        notes=many(page['notes'],1,3) if page.get('notes') else []
        if notes and kind not in ('claim','chart','table'):raise ValueError(pid+': notes 仅用于主张/图表/表格页，其余说明放入对应 detail')
        if kind=='cover':
            if content is True:
                p['items']=[one({'refs':[k for k in units if k.startswith(pid+'.body.')],
                                  'text':'\n'.join(v for k,v in units.items() if k.startswith(pid+'.body.'))})] if any(k.startswith(pid+'.body.') for k in units) else []
            else:p['items']=many(content,0,2)
            if notes:raise ValueError(pid+': cover 的补充内容放在 cover 数组内')
        elif kind=='claim':p['items']=[one(content)]+notes
        elif kind in ('points','steps','cycle','timeline'):
            p['items']=many(content,2,6 if kind!='points' else 6)
            if notes:raise ValueError(pid+': 独有说明放入对应内容项 detail')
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
            image=one(content['image'],('path',))
            if not isinstance(image.get('path'),str):raise ValueError(pid+': evidence.image.path 需要实际文件路径')
            p['image']=image;p['items']=many(content.get('points'),1,4)
        for field in ('title','lead'):
            ref=pid+'.'+field
            if field in p and not str(p[field]).strip() and units.get(ref):
                def refs_in(x):
                    if isinstance(x,dict):return set(x.get('source',[])) | set().union(*(refs_in(v) for k,v in x.items() if k!='source'))
                    if isinstance(x,list):return set().union(*(refs_in(v) for v in x))
                    return set()
                if ref not in refs_in(p):raise ValueError(pid+': 省略已有 '+field+' 前，须把独有信息绑定到正文；不能静默删除')
        out['pages'].append(p)
    return out


def scaffold(outline,units,cover=True):
    pages=[]
    ids=sorted({k.split('.')[0] for k in units},key=lambda x:int(x[1:]))
    for pid in ids:
        body=[(int(k.rsplit('.',1)[1]),v) for k,v in units.items() if k.startswith(pid+'.body.')]
        content=[{'ref':n,'text':text} for n,text in body]
        p={'id':pid}
        if not content or (cover and pid==ids[0] and len(content)<=1 and pid+'.title' in units):p['cover']=True
        elif len(content)==1:p['claim']=content[0]
        else:p['points']=content
        pages.append(p)
    return {'version':3,'outline':str(outline),'style':{'language':'editorial','density':'comfortable'},
            'style_selection':{'status':'pending'},'pages':pages}

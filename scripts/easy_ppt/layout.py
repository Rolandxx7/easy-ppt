"""Compile semantic recipes into an independent, expected scene before writing PPTX.

Coordinates and type sizes are CSS px at 96 dpi. Native backend converts px to pt.
No geometry is inferred from the generated deck.
"""
import math
import re
from pathlib import Path
from .contract import check_coverage, digest

RECIPES = {'cover': 'statement', 'statement': 'statement', 'parallel': 'parallel',
           'comparison': 'comparison', 'process': 'sequence', 'choice': 'choice',
           'merge': 'convergence', 'feedback': 'cycle', 'routes': 'routes',
           'chart': 'quantitative', 'table': 'matrix', 'image_text': 'illustration', 'diagram':'directed-graph','composition':'composite','canvas':'authored'}


def estimated_lines(text, width, size):
    # Conservative CJK full-em, Latin half-em estimate, respecting explicit breaks.
    return sum(max(1, math.ceil(sum(1 if ord(c) > 255 else .55 for c in line) * size / width))
               for line in text.split('\n'))


class Scene:
    def __init__(self, page, theme, bounds=None):
        self.page, self.theme, self.nodes, self.edges = page, theme, [], []
        self.bounds=bounds or (0,0,1280,720)

    def add(self, kind, ident, x, y, w, h, **kw):
        node = dict(kind=kind, id=self.page['id'] + '.' + ident, box=[round(v, 3) for v in (x, y, w, h)], **kw)
        bx,by,bw,bh=self.bounds
        if kind != 'line' and (w <= 0 or h <= 0 or x < bx-.01 or y < by-.01 or x+w > bx+bw+.01 or y+h > by+bh+.01):
            raise ValueError(node['id'] + ': 对象越界')
        if kind == 'text':
            if not isinstance(node['text'], str):
                raise ValueError(node['id'] + ': text 须为字符串')
            if estimated_lines(node['text'], max(1, w-4), node['size']) * node['size'] * 1.22 + 4 > h:
                raise ValueError(node['id'] + ': 文本预计溢出，请提炼文案或改页型；不会自动缩字')
        self.nodes.append(node)
        return node

    def text(self, ident, text, x, y, w, h, size=None, color='ink', bold=False, **kw):
        return self.add('text', ident, x, y, w, h, text=text, size=size or self.theme['body_px'],
                        color=self.theme.get(color, color), font=self.theme['font'], bold=bold, **kw)

    def line(self, ident, x1, y1, x2, y2, arrow=False):
        return self.add('line', ident, x1, y1, x2-x1, y2-y1, color=self.theme['accent'],
                        width=self.theme['rule_px'], arrow=arrow)

    def edge(self, source, target, x1, y1, x2, y2, ident=None):
        name = ident or ('edge-' + source + '-' + target)
        self.edges.append({'from': source, 'to': target, 'object': self.page['id'] + '.' + name})
        return self.line(name, x1, y1, x2, y2, True)

    def block(self, ident, item, x, y, w, h, marker=None):
        label = item.get('label', '')
        detail = item.get('detail', '')
        top = y
        if marker:
            self.text(ident + '.mark', marker, x, top, w, 36, 23, 'accent', True)
            top += 44
        if label:
            size = self.theme['label_px']
            lh = estimated_lines(label, w-4, size)*size*1.22+6
            self.text(ident + '.label', label, x, top, w, lh, size, 'accent', True)
            top += lh + 14
        if detail:
            self.text(ident + '.detail', detail, x, top, w, y+h-top, color='ink')
        if not label and not detail:
            raise ValueError(ident + ': 空内容块')


def items(page, key='items', low=2, high=4, role=None):
    result = page.get(key, [])
    if not isinstance(result, list) or not low <= len(result) <= high:
        raise ValueError('%s: %s 需 %d–%d 项' % (page['id'], key, low, high))
    for item in result:
        if not isinstance(item, dict) or not isinstance(item.get('source', []), list):
            raise ValueError(page['id'] + ': 内容项需为对象并提供 source 数组')
        if role and item.get('role') != role:
            raise ValueError(page['id'] + ': %s 只接受 role=%s，输入/步骤不能充当选项' % (key, role))
    return result


def compile_page(page, theme, units, base):
    from .page_style import resolve_page_style
    global_theme=theme
    theme=page.get('_page_style') or resolve_page_style(theme,page)
    pid, recipe = page['id'], page['recipe']
    if recipe not in RECIPES or page.get('relation') != RECIPES[recipe]:
        raise ValueError(pid + ': recipe 与 relation 不匹配')
    s = Scene(page, theme)
    title = page.get('title', units.get(pid+'.title', ''))
    lead = page.get('lead', units.get(pid+'.lead', ''))
    if page.get('composition','').startswith('auto-'):
        from .design import draw
        draw(s,page,title,lead,base)
    elif page.get('composition'):
        from .visuals import draw
        draw(s,page,title,lead,base)
    elif recipe == 'cover':
        s.line('accent', 64, 156, 184, 156)
        size = theme['cover_size_px']
        h = estimated_lines(title, 1100, size)*size*1.22+12
        s.text('title', title, 64, 194, 1116, h, size, bold=theme['title_bold'])
        s.text('lead', lead, 68, 214+h, 1050, 140, 30, 'muted')
        if page.get('items'):
            s.block('meta', items(page, low=1, high=1)[0], 68, 604, 1100, 64)
    else:
        th = estimated_lines(title, 1148, theme['title_px'])*theme['title_px']*1.22+8 if title else 0
        if title:s.text('title', title, 64, 42, 1152, th, theme['title_px'], bold=theme['title_bold'])
        lh = estimated_lines(lead, 1148, 24)*24*1.22+6 if lead else 0
        if lead:
            s.text('lead', lead, 66, 54+th, 1148, lh, 24, 'muted')
        y = 54+th+lh+40
        bottom, width = 646, 1152
        height = bottom-y
        if height < 280:
            raise ValueError(pid + ': 标题与导语过长，主体空间不足')
        if theme['header_rule']:
            s.line('header-rule', 64, y-20, 1216, y-20)
        if recipe == 'parallel':
            content = items(page, low=2, high=4)
            n = len(content)
            gap, col = 44, (width-44*(n-1))/n
            for i, item in enumerate(content):
                x = 64+i*(col+gap)
                s.line('rule%d'%i, x, y+10, x+min(72,col), y+10)
                s.block('item%d'%i, item, x, y+36, col, height-36)
        elif recipe == 'comparison':
            content = items(page, low=2, high=5)
            row = height/len(content)
            for i, item in enumerate(content):
                if not item.get('left') or not item.get('right'):
                    raise ValueError(pid + ': comparison 每项须含 left/right')
                yy = y+i*row
                s.text('left%d'%i, item['left'], 64, yy+10, 480, row-18)
                s.text('right%d'%i, item['right'], 660, yy+10, 550, row-18, color='accent')
                s.line('pair%d'%i, 576, yy+row/2, 616, yy+row/2, True)
                if i:
                    s.add('line','separator%d'%i,64,yy,1152,0,color=theme['rule'],width=1,arrow=False)
        elif recipe in ('process', 'feedback'):
            content = items(page, low=2, high=5)
            n, gap = len(content), 48
            col = (width-gap*(n-1))/n
            for i, item in enumerate(content):
                x=64+i*(col+gap)
                s.block('step%d'%i,item,x,y+40,col,height-124,marker='%02d'%(i+1))
                if i < n-1:
                    s.edge('step%d'%i,'step%d'%(i+1),x+col+8,y+106,x+col+gap-8,y+106)
            if recipe == 'feedback':
                endx, startx = 64+(n-1)*(col+gap)+col/2,64+col/2
                s.line('return-down',endx,y+height-92,endx,bottom-22)
                s.line('return-across',endx,bottom-22,startx,bottom-22)
                s.edge('step%d'%(n-1),'step0',startx,bottom-22,startx,y+height-92,'return-up')
                s.text('feedback-label',page.get('return_label','检查后修正'),440,bottom-60,400,34,22,'muted')
        elif recipe == 'choice':
            content = items(page,'options',2,3,'option')
            if height < (420 if any(i.get('image') for i in content) else 350):
                raise ValueError(pid+': 选择页标题/导语占用过多空间，请精简或改用更宽松组件')
            n, gap = len(content), 36
            col=(width-gap*(n-1))/n
            for i,item in enumerate(content):
                x=64+i*(col+gap)
                if item.get('image'):
                    s.add('image','preview%d'%i,x,y,col,134,path=str((base/item['image']).resolve()))
                    by=y+148
                else:
                    by=y+12
                s.block('option%d'%i,item,x,by,col,190 if item.get('image') else 260,marker=chr(65+i))
                s.edge('option%d'%i,'decision',x+col/2,y+height-154,640,y+height-114,'choice-edge%d'%i)
            decision = page.get('decision')
            if not isinstance(decision,dict) or not decision.get('label'):
                raise ValueError(pid + ': choice 需要实际 decision')
            s.text('decision',decision['label'],230,y+height-105,820,42,28,'accent',True,align='center')
            if page.get('result'):
                s.text('result',page['result']['label'],230,bottom-32,820,38,23,'muted',align='center')
                s.edge('decision','result',640,bottom-64,640,bottom-42)
            for i,item in enumerate(items(page,'inputs',0,1,'input')):
                s.text('reference-input',item.get('label',''),64,bottom+4,1090,30,21,'muted')
                # A reference is a separate input, never an A/B/C option.
        elif recipe == 'merge':
            content = items(page,'inputs',2,4,'input')
            out = page.get('output',{})
            if not out.get('label'):
                raise ValueError(pid + ': merge 需要 output')
            row=height/len(content)
            for i,item in enumerate(content):
                yy=y+i*row
                s.block('input%d'%i,item,64,yy+6,480,row-14)
                s.edge('input%d'%i,'output',568,yy+row/2,744,y+height/2)
            s.block('output',out,800,y+height/2-80,400,190)
        elif recipe == 'routes':
            content=items(page,'paths',2,3,'path')
            for i,item in enumerate(content):
                yy=y+20+i*(height-80)/len(content)
                s.block('path%d'%i,item,64,yy,325,(height-80)/len(content)-12)
                s.edge('path%d'%i,'artifact',410,yy+42,490,y+height/2-10)
            s.block('artifact',page['artifact'],518,y+height/2-60,245,150)
            s.edge('artifact','check',774,y+height/2-10,838,y+height/2-10)
            s.block('check',page['check'],870,y+height/2-60,340,150)
            by=bottom-16
            s.line('return-down',1040,y+height/2+100,1040,by)
            s.line('return-across',1040,by,638,by)
            s.edge('check','artifact',638,by,638,y+height/2+100,'return-up')
            s.text('return-label',page.get('return_label','发现问题 → 修正后复检'),720,by-42,360,34,21,'muted')
        elif recipe == 'statement':
            content=items(page,low=1,high=3)
            first=content[0]
            s.text('statement',first.get('label',''),64,y+40,1110,140,44,'accent',True)
            if first.get('detail'):
                s.text('statement-detail',first['detail'],68,y+206,1100,76,26,'muted')
            if len(content)>1:
                for i,item in enumerate(content[1:]):
                    s.block('support%d'%i,item,68+i*580,bottom-112,540,106)
        elif recipe == 'chart':
            chart=page.get('chart',{})
            cats,series=chart.get('categories',[]),chart.get('series',[])
            if not cats or not series or any(len(z.get('values',[]))!=len(cats) for z in series):
                raise ValueError(pid+': 图表类别和数据长度不一致')
            if chart.get('type','bar') not in ('bar','column','line'):
                raise ValueError(pid+': 仅支持可编辑 bar/column/line')
            if any(not isinstance(v,(int,float)) or isinstance(v,bool) or not math.isfinite(v) for z in series for v in z['values']):
                raise ValueError(pid+': 图表数值须为有限数')
            s.add('chart','chart',64,y,1152,height,data=chart,font=theme['font'],size=theme['body_px'],color=theme['ink'],accent=theme['accent'])
        elif recipe == 'table':
            rows=page.get('table',{}).get('rows',[])
            if not rows or not rows[0] or any(len(r)!=len(rows[0]) for r in rows) or len(rows)>9:
                raise ValueError(pid+': 表格须为等长非空行，最多9行')
            cell_w,cell_h=width/len(rows[0]),height/len(rows)
            if any(estimated_lines(str(v),cell_w-20,theme['body_px'])*theme['body_px']*1.22+12>cell_h for r in rows for v in r):
                raise ValueError(pid+': 表格文字溢出')
            s.add('table','table',64,y,1152,height,rows=rows,font=theme['font'],size=theme['body_px'],color=theme['ink'],fill=theme['panel'])
        elif recipe == 'image_text':
            image=page.get('image',{})
            s.add('image','image',64,y,620,height,path=str((base/image['path']).resolve()))
            for i,item in enumerate(items(page,low=1,high=3)):
                hh=height/len(page['items'])
                s.block('item%d'%i,item,738,y+i*hh,470,hh-16)
        s.text('page-number',pid[1:],1164,682,52,24,16,'muted',align='right')
    visible=[]
    for node in s.nodes:
        if node['kind']=='text' and not node['id'].endswith('.page-number'): visible.append(node['text'])
        elif node['kind']=='table': visible.extend(str(v) for r in node['rows'] for v in r)
        elif node['kind']=='chart':
            visible.extend(str(v) for v in node['data']['categories'])
            for series in node['data']['series']:
                visible.extend([series['name']]+[str(v) for v in series['values']])
        if node['kind']=='image':
            asset=Path(node['path'])
            if not asset.is_file(): raise ValueError(pid+': 图片不存在: '+str(asset))
            node['asset_sha256']=digest(asset.read_bytes())
    # Do not count decorative page numbers as preservation of source numbers.
    check_coverage(page,units,'\n'.join(visible))
    from .page_design import geometry_issues,complete,graphic_contract
    design_errors=geometry_issues(page,s.nodes)
    if design_errors:raise ValueError('\n'.join(design_errors))
    scene={'id':pid,'design_decision':getattr(s,'design_decision',None),'theme_sha256':digest(global_theme),'page_style':theme,'recipe':recipe,'relation':page['relation'],'nodes':s.nodes,'edges':s.edges,
           'source_sha256':digest({k:v for k,v in units.items() if k.split('.')[0]==pid})}
    if hasattr(s,'regions'):scene['regions']=s.regions
    if 'design' in page:
        scene['design']=page['design']
        if complete(page['design']):scene['design_bindings']=graphic_contract(page,1)
    from .page_style import body_area,frame_area
    scene['body_area']=list(getattr(s,'canvas_area',None) or (frame_area(theme) if recipe=='cover' else body_area(theme,title,lead)))
    from .design_risks import scene_risks
    scene['design_risks']=scene_risks(scene)
    scene['sha256']=digest(scene)
    return scene



def validate_spec(spec):
    allowed = {'version', 'outline', 'theme', 'pages', 'approved_sample', 'design','base_dir'}
    if not isinstance(spec, dict) or set(spec)-allowed:
        raise ValueError('deck.json 含未知顶层字段')
    if not isinstance(spec.get('outline'), str) or not isinstance(spec.get('pages'), list) or not spec['pages']:
        raise ValueError('outline 须为路径，pages 须为非空数组')
    common = {'id','recipe','relation','title','lead','protected','source','composition','design','role','page_style','_page_style','_base_dir','_body_area','_canvas_area'}
    keys = {'cover': {'items'}, 'statement': {'items'}, 'parallel': {'items'}, 'comparison': {'items'},
            'process': {'items'}, 'feedback': {'items','return_label'},
            'choice': {'options','decision','result','inputs'}, 'merge': {'inputs','output'},
            'routes': {'paths','artifact','check','return_label'}, 'chart': {'chart','items'}, 'table': {'table','items'},
            'image_text': {'image','items'}, 'diagram': {'graph'}, 'composition': {'compose'},'canvas': {'canvas'}}
    for page in spec['pages']:
        if not isinstance(page,dict) or not re.fullmatch(r'P[1-9]\d*',page.get('id','')):
            raise ValueError('无效页面 id')
        recipe=page.get('recipe')
        if 'design' in page and not page.get('composition','').startswith('auto-'):
            raise ValueError(page['id']+': design 只用于 v3 可执行构图路径，旧布局不能静默忽略')
        if page.get('composition'):
            from .visuals import COMPOSITIONS
            from .design import COMPOSITIONS as AUTO_COMPOSITIONS
            if dict(COMPOSITIONS,**AUTO_COMPOSITIONS).get(page['composition'])!=recipe: raise ValueError(page['id']+': composition 与 recipe 不匹配')
        page_keys=keys.get(recipe,set()) | ({'notes'} if page.get('composition')=='auto-points' else set())
        if recipe not in keys or set(page)-(common|page_keys):
            raise ValueError(page['id']+': 未知页型或字段')
        if not isinstance(page.get('protected',[]),list) or any(not isinstance(x,str) or not x for x in page.get('protected',[])):
            raise ValueError(page['id']+': protected 须为非空短语数组')
        for key in ('items','options','inputs','paths','notes'):
            if key not in page: continue
            if not isinstance(page[key],list): raise ValueError(key+': 必须为数组')
            for item in page[key]:
                if not isinstance(item,dict) or set(item)-{'label','detail','left','right','source','role','image','icon','response_icon','visual','value','unit'}:
                    raise ValueError(page['id']+': 内容项含未知字段')
                if not isinstance(item.get('source'),list) or not item['source']:
                    raise ValueError(page['id']+': 每个内容项须绑定来源')
                if any(not isinstance(item[k],str) for k in ('label','detail','left','right','role','image','icon','response_icon','visual','value','unit') if k in item):
                    raise ValueError(page['id']+': 文案、角色与路径须为字符串')


def compile_deck(spec,theme,units,base,selection=None):
    validate_spec(spec)
    if spec.get('version')!=2:
        raise ValueError('deck.json version 必须为2')
    pages=spec.get('pages',[])
    ids=[p['id'] for p in pages]
    expected=sorted({k.split('.')[0] for k in units},key=lambda x:int(x[1:]))
    if ids!=expected:
        raise ValueError('页面顺序/页数与文稿不同: '+repr(expected))
    chosen=pages
    if selection:
        ids=[('P'+s.strip().lstrip('P')) for s in selection.split(',')]
        if len(ids)!=len(set(ids)) or not set(ids)<=set(expected):raise ValueError('无效或重复的 --pages')
        chosen=[p for p in pages if p['id'] in ids]
    scenes=[compile_page(p,theme,units,base) for p in chosen]
    warnings=[]
    from .design_risks import repetition_risks
    risks=[r for scene in scenes for r in scene['design_risks']]+repetition_risks(scenes)
    warnings=[r['page']+': '+r['message'] for r in risks]
    return scenes,warnings

"""Observable design cues, never aesthetic pass/fail or semantic inference."""
import math
import re
import unicodedata


def advance(char):
    return 1.0 if unicodedata.east_asian_width(char) in ('W','F') else .55


def wrapped_lines(value,width,size):
    """Conservative CJK/Latin estimate; actual font shaping needs rendered review."""
    capacity=max(1,(width-4)/size);lines=[]
    for paragraph in str(value).split('\n'):
        line='';used=0
        for char in paragraph:
            step=advance(char)
            if line and used+step>capacity:lines.append(line);line='';used=0
            line+=char;used+=step
        lines.append(line)
    return lines


def text_cues(value,width,size):
    lines=wrapped_lines(value,width,size)
    tail=sum(advance(c) for c in lines[-1]) if lines else 0
    capacity=max(1,(width-4)/size)
    return {'lines':len(lines),'orphan':len(lines)>1 and tail<=min(2,capacity*.2),
            'punctuation_start':any(s and s[0] in '，。！？：；、）》】”’,.!?;:)]' for s in lines[1:]),
            'fragmentation':max(0,len(lines)-2) if capacity<9 else 0}


def choose_points(content,area,theme,measure,selected=None):
    """Compare all feasible peers; explicit model choices are executed unchanged."""
    _,_,w,h=area;n=len(content);icon_space=48 if any(i.get('icon') for i in content) else 0
    explicit={'columns':n,'grid':min(2,n),'stack':1}
    columns=[explicit[selected]] if selected in explicit else sorted(set((1,min(2,n),n)))
    candidates=[]
    for cols in columns:
        rows=math.ceil(n/cols);cw=(w-36*(cols-1))/cols;ch=(h-26*(rows-1))/rows
        if cw<=4 or ch<=18:continue
        widths=[cw-(52 if cols==1 and icon_space else 0)]*n
        heights=[measure(i,ww,0 if cols==1 else icon_space) for i,ww in zip(content,widths)]
        cues=[text_cues(i.get('label',''),ww,theme['label_px']) for i,ww in zip(content,widths)]
        detail=[text_cues(i.get('detail',''),ww,theme['body_px']) for i,ww in zip(content,widths)]
        limit=8 if theme.get('design',{}).get('density')=='dense' else 6
        feasible=all(need<=ch-18 for need in heights) and (cols==1 or all(c['lines']<=limit or not i.get('detail') for c,i in zip(detail,content)))
        mean=sum(heights)/n;imbalance=(max(heights)-min(heights))/max(1,mean)
        ink_h=rows*(max(heights)+18)+26*(rows-1)
        metrics={'orphan_lines':sum(c['orphan'] for c in cues+detail),'punctuation_starts':sum(c['punctuation_start'] for c in cues+detail),
                 'fragmented_lines':sum(c['fragmentation'] for c in cues+detail),'label_lines':sum(c['lines'] for c in cues),
                 'height_imbalance':round(imbalance,4),'unused_height':round(max(0,1-ink_h/h),4),'empty_cells':rows*cols-n,
                 'height_pressure':round(max(heights)/max(1,ch-18),4)}
        penalty=(metrics['orphan_lines']*4+metrics['punctuation_starts']*2+metrics['fragmented_lines']*2+
                 max(0,metrics['label_lines']-n)*1.5+imbalance*.7+metrics['unused_height']*.8+
                 metrics['empty_cells']*2+max(0,metrics['height_pressure']-.85)*3)
        preferred=n if theme.get('design',{}).get('language')=='editorial' else 1 if theme.get('design',{}).get('language')=='blueprint' else min(2,n)
        penalty+=0 if cols==preferred else .01
        candidates.append({'columns':cols,'rows':rows,'width':cw,'height':ch,'feasible':feasible,'penalty':round(penalty,5),'metrics':metrics})
    feasible=[c for c in candidates if c['feasible']]
    winner=min(feasible,key=lambda c:(c['penalty'],c['columns'])) if feasible else None
    return winner,{'method':'explicit' if selected in explicit else 'compare-feasible','selected_columns':winner['columns'] if winner else None,
                   'criteria':'estimated line breaks, fragmentation, group heights, occupied height and empty cells; not an aesthetic score',
                   'candidates':candidates}


def _local_name(node_id):
    """Trailing semantic name regardless of canvas/component id prefixes."""
    return str(node_id).split('.')[-1]


def _body_nodes(nodes):
    """Substantive carriers; structural text (title/lead/footer/kicker) excluded.

    Canvas ids are ``P4.canvas.title``; a ``split('.', 1)`` tail keeps
    ``canvas.title`` and wrongly retains the heading as body text. Always
    compare the trailing segment so the same rule works for authored canvas,
    region components and legacy ids.
    """
    def structural(node):
        if node.get('text_role') in ('footer', 'kicker', 'cover', 'ending'): return True
        if any(t in node['id'] for t in ('.furniture.', '.header-rule', '.page-number')): return True
        return _local_name(node['id']) in ('title', 'lead', 'subtitle', 'page-number')
    return [n for n in nodes if n['kind'] in ('text', 'image', 'chart', 'table', 'vector') and
            not n.get('decorative', False) and not structural(n) and
            _local_name(n['id']) not in ('kicker', 'footer')]


def scene_risks(scene):
    # Node boxes wired by semantic connectors are diagram carriers, not decoration; without
    # this a native relationship diagram reads as a text wall because only its labels are text.
    # Canvas edges record targets without the page prefix, so match on the trailing id.
    wired={e[k] for e in scene.get('edges') or [] for k in ('from','to')}
    boxes=[n for n in scene['nodes'] if n['kind']=='shape' and not n.get('decorative',False) and
           any(n['id']==w or n['id'].endswith('.'+w) for w in wired)]
    nodes=_body_nodes(scene['nodes'])+boxes
    texts=[n for n in nodes if n['kind']=='text' and n.get('text')];risks=[]
    def add(code,message,objects=(),evidence=None):
        risks.append({'page':scene['id'],'code':code,'severity':'review','message':message,'objects':list(objects),'evidence':evidence or {}})
    for node in [n for n in scene['nodes'] if n['kind']=='text' and '.furniture.' not in n['id']]:
        cues=text_cues(node.get('text',''),node['box'][2],node.get('size',25))
        if cues['orphan']:add('orphan-line','预计末行过短，请看实际中文断行',[node['id']],cues)
        if cues['punctuation_start']:add('punctuation-start','估算换行处出现行首标点，请核对实际排版',[node['id']],cues)
        if cues['fragmentation']>=3:add('fragmented-text','窄区域内文字预计形成较多短行',[node['id']],cues)
    normalized={}
    for n in texts:
        value=re.sub(r'\W+','',n['text']).lower()
        if len(value)>=12:normalized.setdefault(value,[]).append(n['id'])
    for ids in normalized.values():
        if len(ids)>1:add('repeated-text','同页存在相同长文字，请核对重复是否有用途',ids)
    labels=[n for n in texts if '.graph.node.' in n['id'] and n['id'].endswith('.label')]
    for note in texts:
        if '.graph.node.' in note['id'] or len(note['text'])<20:continue
        matches=[n for n in labels if len(n['text'])>=2 and n['text'] in note['text']]
        if len(matches)>=3:add('diagram-text-repeat','说明重复了多个图内标签，请核对图文分工',[note['id']]+[n['id'] for n in matches],{'matched_labels':len(matches)})
    # A large decorative outline holding nothing is legal (covers may frame the title
    # area) but often is a leftover box. It is a looking cue, never a failure. Checked
    # before the early return: a cover can consist of little besides such a frame.
    from easy_ppt.visual_discipline import EMPTY_FRAME_SHARE
    held=[o for o in scene['nodes'] if o['kind']!='line' and not o.get('decorative')]
    def holds_anything(n):
        x,y,w,h=n['box']
        return any(x<=o['box'][0]+o['box'][2]/2<=x+w and y<=o['box'][1]+o['box'][3]/2<=y+h for o in held)
    frames=[n['id'] for n in scene['nodes'] if n.get('decorative') and n['kind'] in ('shape','vector') and '.furniture.' not in n['id']
            and n['box'][2]*n['box'][3]>=EMPTY_FRAME_SHARE*1280*720 and (n.get('line') or not n.get('fill')) and not holds_anything(n)]
    if frames:add('decorative-frame','大号空白装饰线框：看实际页图核对它的构图作用，没有作用就删除',frames,{'frames':len(frames)})
    if not nodes:return risks
    area=scene.get('body_area') or [64,140,1152,514];x,y,w,h=area
    weights=[max(0,n['box'][2]*n['box'][3]) for n in nodes];total=sum(weights)
    if total:
        cx=sum((n['box'][0]+n['box'][2]/2)*a for n,a in zip(nodes,weights))/total
        cy=sum((n['box'][1]+n['box'][3]/2)*a for n,a in zip(nodes,weights))/total
        displacement=math.hypot((cx-x)/w-.5,(cy-y)/h-.5)
        if len(nodes)>=5 and displacement>.23:add('uneven-space','内容对象重心偏离正文中心，核对是否为有意主次',evidence={'box_weighted_center':[round(cx,2),round(cy,2)],'normalized_displacement':round(displacement,3)})
    for region in scene.get('regions',[]) or [{'path':'body','box':area,'component':None}]:
        group=[n for n in texts if region['component'] is None or n.get('component')==region['component']]
        chars=sum(len(n['text']) for n in group);rw,rh=region['box'][2:]
        fill=sum(n['box'][2]*n['box'][3] for n in group)/max(1,rw*rh)
        if chars>=120 and fill>.68:add('dense-region','局部文字占用较高，核对投屏识读与留白',[n['id'] for n in group],{'region':region['path'],'characters':chars,'text_box_fraction':round(fill,3)})
    # Same carrier rule as the strict gate: icons are symbols, unwired panels count only
    # when they hold content. Otherwise an icon+text list is a graphic page here and a
    # text page to the gate.
    from easy_ppt.visual_discipline import content_panels
    graphic=[n for n in nodes if n['kind'] in ('chart','image','table','vector') and not n.get('icon')]+boxes+content_panels(scene['nodes'])
    sizes=sorted(n.get('size',25) for n in texts)
    median=sizes[len(sizes)//2] if sizes else 25
    # A display anchor must clearly lead the typical body size. Comparing to
    # the smallest body size let an ordinary subheading count as an anchor.
    anchor=any(n.get('size',25)>=1.8*median for n in texts)
    if len(texts)>=6 and not graphic and not labels and not anchor:
        spread=max(sizes)/max(1e-6,min(sizes))
        if spread<1.6:
            add('flat-hierarchy','同级正文文字尺度接近且缺少图形或焦点锚点，核对主次与表达载体',[n['id'] for n in texts],
                {'body_text_count':len(texts),'size_spread':round(spread,3),'median_size':round(median,2)})
    # Text-wall: many body text carriers but no graphic carrier on a content
    # page. Pure text can be the right choice; this is a review cue, not a
    # failure, and cover/ending pages are excluded by their scene role.
    role=str(scene.get('role') or '')
    if len(texts)>=4 and len(nodes)>=4 and not graphic and not labels and role not in ('cover','ending'):
        text_ratio=len(texts)/len(nodes)
        if text_ratio>=0.8:
            add('text-wall','正文几乎全部由文字对象承载，核对是否有真实关系/数据适合用图形承担',[n['id'] for n in texts],
                {'body_text_carriers':len(texts),'body_carriers':len(nodes),'text_ratio':round(text_ratio,3),'graphic_carriers':0})
    # A container nobody can see is not structure. Panels whose fill is nearly the page
    # colour and that have no outline read as floating text however many of them there are.
    from vendor.slide_maker_contrast import _contrast
    ground=(scene.get('page_style') or {}).get('background')
    faint=[n['id'] for n in scene['nodes'] if n['kind']=='shape' and not n.get('decorative',False)
           and '.furniture.' not in n['id'] and ground and n.get('fill')
           and _contrast(n['fill'].lstrip('#'),ground.lstrip('#'))<1.15 and not n.get('line')]
    if len(faint)>=2:add('faint-container','容器底色与页面背景几乎相同且无轮廓，分组在画面上看不出来；加深底色或加 line 轮廓',faint,{'containers':len(faint)})
    return risks


def composition_fingerprint(scene):
    """Actual carrier geometry, independent of component IDs, words and palette."""
    x,y,w,h=scene.get('body_area') or [64,140,1152,514]
    nodes=_body_nodes(scene['nodes']);by_group={}
    for node in nodes:
        if node.get('component'):key=node['component']
        else:key=re.sub(r'\.(label|detail|value|icon.*|number)$','',node['id'].split('.',1)[-1])
        by_group.setdefault(key,[]).append(node)
    groups=[]
    for values in by_group.values():
        left=min(n['box'][0] for n in values);top=min(n['box'][1] for n in values)
        right=max(n['box'][0]+n['box'][2] for n in values);bottom=max(n['box'][1]+n['box'][3] for n in values)
        box=[round(v/.08)*.08 for v in ((left-x)/w,(top-y)/h,(right-left)/w,(bottom-top)/h)]
        carriers=sorted(set(n['kind'] for n in values));groups.append([carriers,box])
    return sorted(groups,key=repr)


def repetition_risks(scenes):
    out=[]
    for i in range(len(scenes)-2):
        group=scenes[i:i+3]
        if composition_fingerprint(group[0])==composition_fingerprint(group[1])==composition_fingerprint(group[2]):
            out.append({'page':group[0]['id'],'code':'repeated-composition','severity':'review','message':group[0]['id']+'–'+group[-1]['id']+' 连续相同构图，核对页间功能与节奏','objects':[],'evidence':{'pages':[s['id'] for s in group]}})
    out+=carrier_pace_risks(scenes)
    return out


def carrier_mix(scene):
    """Share of substantive carriers that are plain text; review signal only."""
    nodes=_body_nodes(scene['nodes'])
    if not nodes: return None
    text=[n for n in nodes if n['kind']=='text']
    graphic=[n for n in nodes if n['kind'] in ('chart','image','table','vector')]
    return {'page':scene['id'],'total':len(nodes),'text':len(text),'graphic':len(graphic),
            'text_ratio':round(len(text)/len(nodes),3)}


def carrier_pace_risks(scenes):
    """Three consecutive content pages dominated by text carriers.

    composition_fingerprint misses this when headings, numbering or card
    counts change; those edits keep pages visually equivalent while producing
    different geometry fingerprints. This compares carrier mix, not aesthetics.
    """
    mixes=[carrier_mix(s) for s in scenes]
    out=[]
    for i in range(len(scenes)-2):
        group=[m for m in mixes[i:i+3] if m and m['total']>=4]
        if len(group)<3: continue
        roles=[str(s.get('role') or '') for s in scenes[i:i+3]]
        if any(r in ('cover','ending') for r in roles): continue
        if all(m['text_ratio']>=.8 and m['graphic']==0 for m in group):
            out.append({'page':group[0]['page'],'code':'flat-sequence',
                        'severity':'review',
                        'message':group[0]['page']+'–'+group[-1]['page']+' 连续正文页均由文字承载且无图形对象，核对全稿节奏与表达载体',
                        'objects':[],'evidence':{'pages':[m['page'] for m in group],
                        'text_ratios':[m['text_ratio'] for m in group]}})
    return out


def actual_risks(pptx,scenes):
    """Read visible text, native carrier types and bounds from final PPTX."""
    from pptx import Presentation
    prs=Presentation(pptx);actual=[]
    for slide,expected in zip(prs.slides,scenes):
        page=dict(expected,nodes=[])
        by_name={n['id']:n for n in expected['nodes']}
        def collect(shapes):
            for shape in shapes:
                if int(shape.shape_type)==6:collect(shape.shapes);continue
                kind='chart' if shape.has_chart else 'table' if shape.has_table else 'image' if int(shape.shape_type)==13 else 'line' if int(shape.shape_type)==9 else 'text' if int(shape.shape_type)==17 else 'vector' if shape._element.xpath('.//a:custGeom') else 'shape'
                node={'id':shape.name,'kind':kind,'box':[shape.left/prs.slide_width*1280,shape.top/prs.slide_height*720,shape.width/prs.slide_width*1280,shape.height/prs.slide_height*720]}
                if kind=='text':
                    sizes=[r.font.size.pt/.75 for p in shape.text_frame.paragraphs for r in p.runs if r.font.size]
                    node.update(text=shape.text,size=max(sizes or [25]))
                for key in ('component','text_role','decorative','overlay_on','fill','line'):
                    if shape.name in by_name and key in by_name[shape.name]:node[key]=by_name[shape.name][key]
                page['nodes'].append(node)
        collect(slide.shapes);actual.append(page)
    return [r for s in actual for r in scene_risks(s)]+repetition_risks(actual)


def overlap_issues(nodes):
    """Independent visible-carrier intersections; container shapes/edges excluded."""
    eligible=[n for n in nodes if n['kind'] in ('text','image','chart','table') and '.furniture.' not in n['id']]
    issues=[]
    for i,a in enumerate(eligible):
        ax,ay,aw,ah=a['box']
        for b in eligible[i+1:]:
            bx,by,bw,bh=b['box'];iw=min(ax+aw,bx+bw)-max(ax,bx);ih=min(ay+ah,by+bh)-max(ay,by)
            foreground,back=(a,b) if a.get('overlay_on')==b['id'] else (b,a) if b.get('overlay_on')==a['id'] else (None,None)
            if foreground:
                fx,fy,fw,fh=foreground['box'];x,y,w,h=back['box']
                if fx>=x-2 and fy>=y-2 and fx+fw<=x+w+2 and fy+fh<=y+h+2:continue
            if iw>3 and ih>3 and iw*ih>.03*min(aw*ah,bw*bh):issues.append('实际文字/图像/图表对象重叠：'+a['id']+' / '+b['id'])
    return issues

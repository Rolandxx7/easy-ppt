"""Small native composition adapters over slide-maker's weighted regions/docks.

Topology is explicit source data; only its geometric layers are derived. These
adapters retain the shared Scene/backend and independent actual-file inspection.
"""
import math
import re

from vendor.slide_maker_geometry import columns, edge_point


def split_regions(area, count, *, vertical=False, weights=None, gap=36):
    x, y, w, h = area
    weights = list(weights) if weights is not None else [1] * count
    if (count < 1 or len(weights) != count or
            any(type(v) not in (int, float) or not math.isfinite(v) or v <= 0 for v in weights) or
            any(not math.isfinite(v) for v in area) or min(w, h) <= 0 or gap < 0):
        raise ValueError('区域尺寸和权重须为有限正数')
    width, height = (h, w) if vertical else (w, h)
    rects = columns(count, w_in=width/96, h_in=height/96, top=0, bottom=0,
                    margin=0, gap=gap/96, weights=weights)
    return [(x+v*96, y+u*96, dv*96, du*96) if vertical else
            (x+u*96, y+v*96, du*96, dv*96) for u, v, du, dv in rects]


def graph_layers(graph):
    nodes, edges = graph.get('nodes'), graph.get('edges')
    if not isinstance(nodes, list) or not 2 <= len(nodes) <= 12:
        raise ValueError('diagram 需要2–12个明确节点')
    ids = [n.get('id') if isinstance(n, dict) else None for n in nodes]
    if any(not isinstance(i, str) or not re.fullmatch('[a-z][a-z0-9_-]*', i) for i in ids) or len(set(ids)) != len(ids):
        raise ValueError('diagram 节点 id 须为不重复的小写字母/数字/下划线/短横线标识')
    if not isinstance(edges, list) or not 1 <= len(edges) <= 24:
        raise ValueError('diagram 需要1–24条有来源依据的有向关系')
    links, incoming = set(), {i: 0 for i in ids}
    for edge in edges:
        if not isinstance(edge, dict) or set(edge) != {'from', 'to'}:
            raise ValueError('diagram.edges 每条仅写 from/to')
        a, b = edge['from'], edge['to']
        if not isinstance(a, str) or not isinstance(b, str) or a not in ids or b not in ids or a == b or (a, b) in links:
            raise ValueError('diagram 关系存在未知节点、自环或重复')
        links.add((a, b)); incoming[b] += 1
    if {i for pair in links for i in pair} != set(ids):
        raise ValueError('diagram 每个节点须参与真实关系，不能附加无关装饰节点')
    ranks, queue, visited = dict.fromkeys(ids, 0), [i for i in ids if incoming[i] == 0], []
    while queue:
        a = queue.pop(0); visited.append(a)
        for b in ids:
            if (a, b) in links:
                ranks[b] = max(ranks[b], ranks[a]+1); incoming[b] -= 1
                if incoming[b] == 0: queue.append(b)
    if len(visited) != len(ids):
        raise ValueError('diagram 的分层图不支持闭环；真实闭环使用 cycle，不会删除边来凑布局')
    return [[i for i in ids if ranks[i] == r] for r in range(max(ranks.values())+1)]


def _draw_diagram_core(s, graph, area):
    from .design import height, text
    from .visuals import shape
    x, y, w, h = area
    caption = graph.get('caption')
    if caption:
        label, detail = caption.get('label', ''), caption.get('detail', '')
        lh, dh = height(label, w-32, 20), height(detail, w-32, s.theme['body_px'])
        ch = lh + dh + (10 if detail else 0) + 24
        shape(s, 'graph.caption.field', x, y, w, ch, s.theme['panel'], None, form='rect')
        text(s, 'graph.caption.label', label, x+16, y+12, w-32, 20, 'muted')
        if detail: text(s, 'graph.caption.detail', detail, x+16, y+12+lh+10, w-32)
        y += ch+26; h -= ch+26
    if h < 160: raise ValueError(s.page['id']+': 图示的原文说明占用过多，主图空间不足')
    down = s.page.get('design',{}).get('layout','layered-down') == 'layered-down'
    layers = graph_layers(graph)
    lanes = split_regions((x, y, w, h), len(layers), vertical=down, gap=40)
    by_id = {item['id']: item for item in graph['nodes']}
    focus = s.page.get('design',{}).get('focus')
    focus_id = graph['nodes'][focus-1]['id'] if focus else None
    boxes, sizes = {}, {}
    for layer, lane in zip(layers, lanes):
        for ident, slot in zip(layer, split_regions(lane, len(layer), vertical=not down, gap=32)):
            xx, yy, ww, hh = slot; item = by_id[ident]
            nw = min(ww, 400 if ident == focus_id else 320)
            size = s.theme['label_px'] * (1.3 if ident == focus_id else 1)
            nh = height(item.get('label', ''), nw-32, size) + 28
            if item.get('detail'): nh += 10+height(item['detail'], nw-32, s.theme['body_px'])
            nh = max(72, nh)
            if nh > hh: raise ValueError(s.page['id']+': diagram 节点 '+ident+' 无法按完整字号放入分层区域')
            boxes[ident] = (xx+(ww-nw)/2, yy+(hh-nh)/2, nw, nh); sizes[ident] = size
    # Upstream assembly order: connectors before opaque nodes; edge docks avoid
    # drawing through either node's text even when inspected without its fill.
    for edge in graph['edges']:
        a, b = edge['from'], edge['to']; ra, rb = boxes[a], boxes[b]
        ca, cb = (ra[0]+ra[2]/2, ra[1]+ra[3]/2), (rb[0]+rb[2]/2, rb[1]+rb[3]/2)
        p0, p1 = edge_point(ra, cb, inset=-6), edge_point(rb, ca, inset=-6)
        s.edge('graph.node.'+a, 'graph.node.'+b, *p0, *p1, ident='graph.edge.'+a+'.'+b)
    for ident, item in by_id.items():
        xx, yy, ww, hh = boxes[ident]; primary = ident == focus_id
        prefix = 'graph.node.'+ident
        shape(s, prefix+'.box', xx, yy, ww, hh, s.theme['accent'] if primary else s.theme['background'],
              None if primary else s.theme['rule'], form='rect')
        ink = s.theme['on_accent'] if primary else 'ink'
        lh = text(s, prefix+'.label', item.get('label', ''), xx+16, yy+14, ww-32, sizes[ident], ink, True, align='center')
        if item.get('detail'):
            text(s, prefix+'.detail', item['detail'], xx+16, yy+14+lh+10, ww-32, color=ink, align='center')
    return 'layered-down' if down else 'layered-right'


def draw_focus_previews(s, page, area, base):
    from .design import need, block, height, text
    x, y, w, h = area
    options = page['options']; focus = page['design']['focus']-1
    decision = page['decision']
    caption_h = need(s, decision, w)
    def full_text(item):
        return item.get('label','')+('：' if item.get('label') and item.get('detail') else '')+item.get('detail','')
    result_text = full_text(page.get('result', {}))
    result_h = height(result_text, w, 23)
    reference_h = sum(height(full_text(i), w, 19)+10 for i in page.get('inputs', []))
    reserve = caption_h + (result_h+10 if result_h else 0) + (reference_h+10 if reference_h else 0)
    main, side = split_regions((x, y, w, h-reserve-24), 2, weights=[1.55, 1], gap=36)
    others = [i for i in range(len(options)) if i != focus]
    boxes = {focus: main}
    boxes.update(zip(others, split_regions(side, len(others), vertical=True, gap=24)))
    for i, item in enumerate(options):
        xx, yy, ww, hh = boxes[i]
        label_h = need(s, item, ww, label_size=24)
        picture_h = min(ww*9/16, hh-label_h-16)
        if picture_h < 90:
            raise ValueError(s.page['id']+': 非对称预览缺少识读空间；请精简重复说明或调整页面安排')
        s.add('image', 'option%d.preview'%i, xx, yy, ww, picture_h, path=str((base/item['image']).resolve()))
        block(s, 'option%d'%i, item, xx, yy+picture_h+16, ww, hh-picture_h-16, label_size=24)
    yy = y+h-reserve
    block(s, 'decision', decision, x, yy, w, caption_h+1)
    yy += caption_h
    if result_h:
        text(s, 'result', result_text, x, yy+10, w, 23, 'muted'); yy += result_h+10
    for i, item in enumerate(page.get('inputs', [])):
        yy += 10
        yy += text(s, 'reference-input%d'%i, full_text(item), x, yy, w, 19, 'muted')
    return 'focus-previews'


def draw_diagram(s,graph,area):
    """Bound conditions are paired markers, never extra causal nodes/edges."""
    notes=graph.get('annotations',[])
    if not notes:return _draw_diagram_core(s,graph,area)
    from .design import block,need,text
    from .visuals import shape
    x,y,w,h=area
    main,rail=split_regions(area,2,weights=[7,3],gap=28)
    if rail[2]<140:raise ValueError(s.page['id']+': 绑定注释缺少识读宽度；请增大图区域')
    _draw_diagram_core(s,graph,(main[0],main[1],main[2],main[3]-36))
    by_name={n['id']:n for n in s.nodes};yy=rail[1]
    for i,note in enumerate(notes):
        prefix='graph.annotation.'+str(i);target=note['target']
        ident='graph.node.'+target['node']+'.box' if 'node' in target else 'graph.edge.'+'.'.join(target['edge'])
        target_node=by_name[s.page['id']+'.'+ident];tx,ty,tw,th=target_node['box']
        mx,my=(tx+tw-24,ty+th+4) if 'node' in target else (tx+tw/2+4,ty+th/2+4)
        shape(s,prefix+'.marker',mx,my,24,28,s.theme['panel'],None,form='rect')
        text(s,prefix+'.number',str(i+1),mx,my,24,18,'muted',True,align='center')
        label=str(i+1)+'  '+note.get('label','');item=dict(note,label=label)
        hh=need(s,item,rail[2],label_size=20)
        if yy+hh>y+h:raise ValueError(s.page['id']+': 绑定注释 '+str(i+1)+' 超过图内说明区域')
        block(s,prefix+'.note',item,rail[0],yy,rail[2],hh+1,label_size=20);yy+=hh+20
    return s.page.get('design',{}).get('layout','layered-down')

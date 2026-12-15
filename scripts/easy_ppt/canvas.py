"""Model-authored native page source, compiled through the existing Scene/backend.

Construction follows the full-page-source boundary studied in PPT Master. Boxes
and paths are relative to their assigned frame (0..100), not template names.
"""
import copy
import math
import re
from .contract import numbers
from .planning import source_refs,check_origin

TYPES={'text','shape','icon','path','image','chart','table','line','connector'}
ROLES={'display','title','lead','label','body','caption','code','kicker','footer','marker'}
COMMON={'id','type','box','ref','refs','decorative','overlay_on'}
FIELDS={
    'text':{'text','role','size','color','bold','align','font'},
    'shape':{'form','fill','line','width'},
    'icon':{'name','color','width'},
    'path':{'paths','fill','line','width'},
    'image':{'path','origin'},
    'chart':{'data'},'table':{'rows'},
    'line':{'points','color','width'},
    'connector':{'from','to','arrow','color','width'},
}


def finite(value,lo,hi,context):
    if type(value) not in (int,float) or not math.isfinite(value) or not lo<=value<=hi:
        raise ValueError(context+': expected finite number in '+str((lo,hi)))


def color(value,style,context):
    value=style.get(value,value) if isinstance(value,str) else value
    if value is not None and (not isinstance(value,str) or not re.fullmatch('[a-fA-F0-9]{6}',value)):
        raise ValueError(context+': use a palette role or six-digit HEX')
    return value


def normalize_canvas(value,pid,units,component=False):
    if not isinstance(value,dict) or set(value)-{'frame','objects'}:raise ValueError(pid+': canvas accepts frame/objects')
    frame=value.get('frame','region' if component else 'page')
    if frame not in (('region',) if component else ('page','body')):raise ValueError(pid+': canvas frame is invalid')
    objects=value.get('objects')
    if not isinstance(objects,list) or not 1<=len(objects)<=240:raise ValueError(pid+': canvas needs 1-240 native objects')
    out=[];ids=set();represented=set()
    for raw in objects:
        if not isinstance(raw,dict) or raw.get('type') not in TYPES:raise ValueError(pid+': unsupported canvas object')
        ident=raw.get('id');typ=raw['type'];context=pid+'.canvas.'+str(ident)
        if not isinstance(ident,str) or not re.fullmatch('[a-z][a-z0-9_-]*',ident) or ident in ids:raise ValueError(context+': id must be unique')
        ids.add(ident)
        if set(raw)-(COMMON|FIELDS[typ]):raise ValueError(context+': unknown object fields '+str(sorted(set(raw)-(COMMON|FIELDS[typ]))))
        decorative=raw.get('decorative',False)
        if type(decorative) is not bool:raise ValueError(context+': decorative must be boolean')
        refs=source_refs(raw,pid,units) if 'ref' in raw or 'refs' in raw else []
        if not refs and not decorative:raise ValueError(context+': meaningful objects need ref/refs; decoration must be explicit')
        if decorative and refs:raise ValueError(context+': decorative objects cannot claim source coverage')
        item={k:copy.deepcopy(v) for k,v in raw.items() if k not in ('ref','refs')};item['source']=refs
        represented.update(refs)
        if typ not in ('line','connector'):
            box=raw.get('box')
            if not isinstance(box,list) or len(box)!=4:raise ValueError(context+': box needs [x,y,width,height] percentages')
            for n in box:finite(n,0,100,context+'.box')
            if min(box[2:])<=0 or box[0]+box[2]>100.001 or box[1]+box[3]>100.001:raise ValueError(context+': object exceeds its frame')
        elif 'box' in raw:raise ValueError(context+': lines use points; connectors use from/to')
        if 'width' in raw:finite(raw['width'],.25,12,context+'.width')
        if typ=='text':
            role=raw.get('role','body')
            if role not in ROLES or not isinstance(raw.get('text'),str) or not raw['text'].strip():raise ValueError(context+': text needs a valid role and non-empty text')
            if decorative and role not in ('kicker','footer','marker'):raise ValueError(context+': decorative text is only navigation/footer/marker')
            if 'size' in raw:finite(raw['size'],12 if role in ('caption','footer','kicker','marker') else 18,180,context+'.size')
            if 'bold' in raw and type(raw['bold']) is not bool:raise ValueError(context+': bold must be boolean')
            if raw.get('align','left') not in ('left','center','right'):raise ValueError(context+': invalid text alignment')
            item['role']=role
        elif typ=='shape':
            from .backend import native_form
            native_form(raw.get('form','rect'))
        elif typ=='icon':
            from .visuals import icon_catalog
            if raw.get('name') not in icon_catalog():raise ValueError(context+': unknown native icon')
        elif typ=='path':
            paths=raw.get('paths')
            if not isinstance(paths,list) or not 1<=len(paths)<=300:raise ValueError(context+': path needs native M/L/C/Z operations')
            for op in paths:
                if not isinstance(op,list) or not op or op[0] not in ('M','L','C','Z') or len(op)!={'M':3,'L':3,'C':7,'Z':1}[op[0]]:raise ValueError(context+': invalid path operation')
                for n in op[1:]:finite(n,0,100,context+'.path')
            if paths[0][0]!='M':raise ValueError(context+': path starts with M')
        elif typ=='image':
            if not isinstance(raw.get('path'),str) or not raw['path']:raise ValueError(context+': actual image path required')
            check_origin(raw.get('origin'),context+'.origin')
        elif typ=='chart':
            if not isinstance(raw.get('data'),dict) or set(raw['data'])-{'type','categories','series','unit'}:raise ValueError(context+': invalid native chart data')
        elif typ=='table':
            rows=raw.get('rows')
            if not isinstance(rows,list) or not rows or len(rows)>12 or any(not isinstance(row,list) or not row for row in rows) or any(len(row)!=len(rows[0]) for row in rows) or any(not isinstance(v,(str,int,float)) or isinstance(v,bool) for row in rows for v in row):raise ValueError(context+': table needs rectangular native cells')
            item['rows']=[[str(v) for v in row] for row in rows]
        elif typ=='line':
            points=raw.get('points')
            if not decorative or not isinstance(points,list) or len(points)!=2 or any(not isinstance(p,list) or len(p)!=2 for p in points):raise ValueError(context+': decorative line needs two points; semantic links use connector')
            for point in points:
                for n in point:finite(n,0,100,context+'.point')
            if points[0]==points[1]:raise ValueError(context+': line has zero length')
        elif typ=='connector':
            if decorative or not isinstance(raw.get('from'),str) or not isinstance(raw.get('to'),str) or raw['from']==raw['to']:raise ValueError(context+': semantic connector needs distinct from/to and sources')
            if 'arrow' in raw and type(raw['arrow']) is not bool:raise ValueError(context+': arrow must be boolean')
        out.append(item)
    by_id={v['id']:v for v in out}
    for i,item in enumerate(out):
        context=pid+'.canvas.'+item['id']
        if item['type']=='connector':
            if any(k not in by_id or by_id[k]['type'] in ('line','connector') for k in (item['from'],item['to'])):raise ValueError(context+': connector targets must be actual objects in this canvas')
        if 'overlay_on' in item:
            target=by_id.get(item['overlay_on'])
            if item['type'] in ('line','connector') or not target or target['type'] not in ('image','shape','path') or target['id'] not in {v['id'] for v in out[:i]}:raise ValueError(context+': overlay_on needs an earlier background carrier')
            x,y,w,h=item['box'];a,b,c,d=target['box']
            if x<a or y<b or x+w>a+c+.001 or y+h>b+d+.001:raise ValueError(context+': overlay must remain inside its declared carrier')
    def visible(item):
        if item['type']=='text':return item['text']
        if item['type']=='table':return ' '.join(v for row in item['rows'] for v in row)
        if item['type']=='chart':return ' '.join(str(v) for s in item['data'].get('series',[]) for v in s.get('values',[]))+' '+str(item['data'].get('unit',''))
        return ''
    for ref in represented:
        missing=numbers(units[ref])-numbers(' '.join(visible(item) for item in out if ref in item['source']))
        if missing:raise ValueError(pid+': canvas source '+ref+' lost values '+', '.join(sorted(missing)))
    if frame=='page':
        for key in ('title','lead'):
            ref=pid+'.'+key
            if units.get(ref) and ref not in represented:raise ValueError(pid+': full-page canvas must visibly bind '+ref)
    return {'frame':frame,'objects':out}


def box_in(box,area):
    x,y,w,h=area
    return (x+box[0]*w/100,y+box[1]*h/100,box[2]*w/100,box[3]*h/100)


def role_size(item,style):
    defaults={'display':88,'title':style['title_px'],'lead':style.get('lead_px',26),'label':style['label_px'],
              'body':style['body_px'],'caption':20,'code':22,'kicker':16,'footer':16,'marker':24}
    return item.get('size',defaults[item.get('role','body')])


def draw_canvas(scene,canvas,area,base):
    from .visuals import shape,icon_catalog
    from .design import height,chart_node
    from vendor.slide_maker_geometry import edge_point
    from .themes import available_fonts
    style=scene.theme;pid=scene.page['id'];boxes={v['id']:box_in(v['box'],area) for v in canvas['objects'] if 'box' in v}
    scene.canvas_area=list(area)
    for item in canvas['objects']:
        ident='canvas.'+item['id'];typ=item['type'];context=pid+'.'+ident
        before=len(scene.nodes);box=boxes.get(item['id'])
        if typ=='text':
            size=role_size(item,style)
            if height(item['text'],box[2],size)>box[3]+.01:raise ValueError(context+': text requires %.0fpx height, assigned %.0fpx; edit the authored box/text, no font shrinking'%(height(item['text'],box[2],size),box[3]))
            node=scene.text(ident,item['text'],*box,size,color(item.get('color','ink'),style,context),item.get('bold',item['role'] in ('display','title','label')),align=item.get('align','left'))
            node['font']=style['display_font'] if item['role'] in ('display','title') else style['font']
            if item.get('font'):
                if item['font'] not in available_fonts():raise ValueError(context+': font not installed')
                node['font']=item['font']
            from .themes import ea_font_for
            node['ea_font']=ea_font_for(node['font'],node['text'],style['font'])
            node['text_role']=item['role']
        elif typ=='shape':shape(scene,ident,*box,color(item.get('fill'),style,context),color(item.get('line'),style,context),item.get('width',1.2),form=item.get('form','rect'))
        elif typ=='icon':
            node=scene.add('vector',ident,*box,paths=icon_catalog()[item['name']],icon=item['name'],color=color(item.get('color','accent'),style,context),width=item.get('width',2))
        elif typ=='path':scene.add('vector',ident,*box,paths=[[op[0]]+[v*.24 for v in op[1:]] for op in item['paths']],fill=color(item.get('fill'),style,context),color=color(item.get('line','accent'),style,context),width=item.get('width',1.5))
        elif typ=='image':
            node=scene.add('image',ident,*box,path=str((base/item['path']).resolve()))
            if item.get('origin'):node['origin']=item['origin']
        elif typ=='chart':
            chart_node(scene,dict(item['data'],source=item['source']),box)
            scene.nodes[-1]['id']=context
            if item['data'].get('unit') and not any(v['type']=='text' and item['data']['unit'] in v['text'] for v in canvas['objects']):raise ValueError(context+': chart unit needs a visible authored label')
        elif typ=='table':
            rows=item['rows'];cw=box[2]/len(rows[0]);rh=box[3]/len(rows)
            if any(height(v,cw-20,style['body_px'])+12>rh for row in rows for v in row):raise ValueError(context+': native table cells need more room')
            scene.add('table',ident,*box,rows=rows,font=style['font'],size=style['body_px'],color=style['ink'],fill=style['panel'],header_color=style['surface_ink'],background=style['background'])
        else:
            if typ=='line':
                x,y,w,h=area;a,b=item['points'];p0=(x+a[0]*w/100,y+a[1]*h/100);p1=(x+b[0]*w/100,y+b[1]*h/100)
            else:
                ra,rb=boxes[item['from']],boxes[item['to']];ca=(ra[0]+ra[2]/2,ra[1]+ra[3]/2);cb=(rb[0]+rb[2]/2,rb[1]+rb[3]/2)
                p0,p1=edge_point(ra,cb,inset=-4),edge_point(rb,ca,inset=-4)
                scene.edges.append({'from':'canvas.'+item['from'],'to':'canvas.'+item['to'],'object':context})
            node=scene.line(ident,*p0,*p1,arrow=item.get('arrow',True) if typ=='connector' else False)
            node.update(color=color(item.get('color','accent'),style,context),width=item.get('width',1.5))
        for node in scene.nodes[before:]:
            if item.get('overlay_on'):node['overlay_on']=pid+'.canvas.'+item['overlay_on']
            node['source']=item['source'];node['decorative']=item.get('decorative',False)
    return 'authored'


def canvas_issues(page,nodes):
    from vendor.slide_maker_geometry import edge_point
    canvas=page['canvas'];pid=page['id'];area=page.get('_canvas_area',(0,0,1280,720));actual={n['id']:n for n in nodes};issues=[]
    boxes={v['id']:box_in(v['box'],area) for v in canvas['objects'] if 'box' in v}
    for item in canvas['objects']:
        ident=pid+'.canvas.'+item['id'];node=actual.get(ident);typ={'icon':'vector','path':'vector','connector':'line'}.get(item['type'],item['type'])
        if not node or node['kind']!=typ:issues.append(ident+': authored object missing or wrong native type');continue
        if item['type']=='connector':
            ra,rb=boxes[item['from']],boxes[item['to']];ca=(ra[0]+ra[2]/2,ra[1]+ra[3]/2);cb=(rb[0]+rb[2]/2,rb[1]+rb[3]/2)
            a,b=edge_point(ra,cb,inset=-4),edge_point(rb,ca,inset=-4);expected=[a[0],a[1],b[0]-a[0],b[1]-a[1]]
        elif item['type']=='line':
            x,y,w,h=area;a,b=item['points'];expected=[x+a[0]*w/100,y+a[1]*h/100,(b[0]-a[0])*w/100,(b[1]-a[1])*h/100]
        else:expected=boxes[item['id']]
        # An actual picture is contained, not distorted, by the assigned box.
        if typ=='image':
            x,y,w,h=expected;a,b,c,d=node['box']
            if a<x-2 or b<y-2 or a+c>x+w+2 or b+d>y+h+2:issues.append(ident+': actual picture exceeds its authored box')
        elif any(abs(a-b)>3 for a,b in zip(expected,node['box'])):issues.append(ident+': actual geometry differs from authored page source')
        if typ=='text' and 'text' in node and node['text']!=item['text']:issues.append(ident+': authored text changed')
    # Full-page canvases now receive the shared footer/page number. Authored content must stay
    # clear of it instead of silently overlapping; decorative backgrounds are allowed underneath.
    furniture=[n for n in nodes if any(k in n['id'] for k in ('.furniture.page','.furniture.footer-rule'))]
    if furniture:
        top=min(n['box'][1] for n in furniture)
        for item in canvas['objects']:
            if item['type'] in ('line','connector') or item.get('decorative') or item['id'] not in boxes:continue
            x,y,w,h=boxes[item['id']]
            if y+h>top+2 and y<720:issues.append(pid+'.canvas.'+item['id']+': authored object overlaps the automatic footer; keep content above y=%d or set design.footer=false'%round(top))
    return issues

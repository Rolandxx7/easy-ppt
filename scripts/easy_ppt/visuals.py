"""Reusable editable object illustrations and content-led compositions.

Icons identify objects/actions. Artifact drawings explain the transformation; they
are editable native paths/shapes, not screenshots or decorative icon bullets.
"""
from pathlib import Path
from .contract import read_json

ICON_ROOT=Path(__file__).resolve().parents[2]/'assets/icons/lucide'
COMPOSITIONS={'hero':'cover','icon-rows':'comparison','artifact-gallery':'parallel',
              'artifact-process':'process','manuscript-anatomy':'parallel',
              'showcase-choice':'choice','illustrated-routes':'routes',
              'request':'statement','inspection-cycle':'feedback'}


def tint(color,white=.9):
    return ''.join('%02X'%round(int(color[i:i+2],16)*(1-white)+255*white) for i in (0,2,4))


def shape(s,ident,x,y,w,h,fill=None,line=None,width=1.2,form='rounded'):
    return s.add('shape',ident,x,y,w,h,fill=fill,line=line,line_width=width,form=form)


def icon_catalog():
    return read_json(ICON_ROOT/'native-paths.json')


def icon(s,ident,name,x,y,size=42,color=None):
    catalog=icon_catalog()
    if name not in catalog:raise ValueError('未知图标: '+name)
    return s.add('vector',ident,x,y,size,size,paths=catalog[name],icon=name,color=color or s.theme['accent'],width=max(1.8,size*.045))


def artifact(s,ident,kind,x,y,w,h,accent=None):
    """Parameterized object illustration; no made-up business data or metrics."""
    accent=accent or s.theme['accent'];ink=s.theme['ink'];panel=tint(accent,.92)
    shape(s,ident+'.paper',x,y,w,h,'FFFFFF',tint(ink,.78),1.2)
    shape(s,ident+'.bar',x+1,y+1,w-2,26,panel,None,form='rect')
    for i in range(3):shape(s,ident+'.dot%d'%i,x+12+i*10,y+10,4,4,tint(ink,.6),None,form='ellipse')
    if kind=='manuscript':
        icon(s,ident+'.icon','file-text',x+20,y+44,30,accent)
        s.text(ident+'.name','逐页文稿',x+62,y+43,w-82,38,24,'ink',True)
        s.text(ident+'.note','按页组织内容',x+22,y+94,w-44,32,20,'muted')
        for i in range(3):
            shape(s,ident+'.line%d'%i,x+22,y+142+i*29,w-44-i*18,5,panel,None,form='rect')
    elif kind=='style-sheet':
        icon(s,ident+'.icon','palette',x+20,y+44,30,accent)
        s.text(ident+'.name','style.md',x+62,y+43,w-82,38,24,'ink',True)
        for i,c in enumerate((ink,accent,s.theme.get('secondary','F2BC55'))):
            shape(s,ident+'.swatch%d'%i,x+22+i*(w-44)/3,y+102,32,32,c,None,form='ellipse')
        s.text(ident+'.type','Aa  字体与层级',x+22,y+150,w-44,36,23,'muted')
        shape(s,ident+'.rule',x+22,y+h-35,w-44,3,accent,None,form='rect')
    elif kind in ('slide','editable-slide'):
        s.text(ident+'.name','可编辑 PPTX',x+20,y+43,w-40,38,24,'ink',True)
        shape(s,ident+'.heading',x+22,y+98,w*.62,9,ink,None,form='rect')
        shape(s,ident+'.content',x+22,y+124,w*.34,max(26,h-156),panel,None)
        for i in range(3):shape(s,ident+'.line%d'%i,x+w*.46,y+128+i*18,w*.4,5,panel,None,form='rect')
        if kind=='editable-slide':
            bx,by,bw,bh=x+17,y+91,w*.66,27
            shape(s,ident+'.selection',bx,by,bw,bh,None,accent,1,form='rect')
            for i,(dx,dy) in enumerate(((0,0),(bw,0),(0,bh),(bw,bh))):
                shape(s,ident+'.handle%d'%i,bx+dx-3,by+dy-3,6,6,'FFFFFF',accent,1,form='rect')
            icon(s,ident+'.cursor','mouse-pointer-2',x+w*.67,y+102,36,accent)
    elif kind in ('claim-page','process-page','evidence-page'):
        if kind=='claim-page':
            icon(s,ident+'.icon','lightbulb',x+22,y+48,38,accent)
            s.text(ident+'.claim','一句核心主张',x+22,y+112,w-44,54,29,'ink',True)
            shape(s,ident+'.underline',x+22,y+184,w*.5,5,accent,None,form='rect')
        elif kind=='process-page':
            icon(s,ident+'.icon','workflow',x+22,y+48,38,accent)
            for i in range(3):
                xx=x+24+i*(w-70)/3
                shape(s,ident+'.node%d'%i,xx,y+128,38,38,panel,accent,1.4,form='ellipse')
                if i<2:s.line(ident+'.link%d'%i,xx+43,y+147,xx+(w-70)/3-4,y+147,True)
        else:
            icon(s,ident+'.icon','image',x+22,y+48,38,accent)
            shape(s,ident+'.evidence',x+22,y+112,w*.44,78,panel,None)
            for i in range(4):shape(s,ident+'.line%d'%i,x+w*.55,y+117+i*19,w*.34,5,panel,None,form='rect')
    elif kind=='render-plan':
        icon(s,ident+'.icon','braces',x+20,y+44,30,accent)
        s.text(ident+'.name','deck.json',x+62,y+43,w-82,38,24,'ink',True)
        for i,label in enumerate(('原稿来源','语义组件','上屏文案')):
            s.text(ident+'.field%d'%i,label,x+24,y+98+i*36,w-48,30,21,'muted')
    else:raise ValueError('未知对象示意: '+kind)


def header(s,title,lead):
    from .layout import estimated_lines
    size=s.theme['title_px'];h=estimated_lines(title,1140,size)*size*1.22+8 if title else 0
    if title:s.text('title',title,64,48,1152,h,size,'ink',s.theme['title_bold'])
    if lead:s.text('lead',lead,66,62+h,1148,64,24,'muted')
    # Visual compositions intentionally reserve a common illustration region.
    if h>112:raise ValueError(s.page['id']+': 图示构图需精简标题至两行以内')
    return max(164,74+h+(64 if lead else 0))


def draw(s,page,title,lead,base):
    from .layout import items
    mode=page['composition'];pid=page['id'];accent=s.theme['accent'];muted=s.theme['muted'];ink=s.theme['ink']
    if COMPOSITIONS.get(mode)!=page['recipe']:raise ValueError(pid+': composition 与 recipe 不匹配')
    if mode=='hero':
        # An asymmetric cover with a concrete transformation as its visual protagonist.
        s.text('title',page.get('title',title),64,154,610,240,62,'ink',s.theme['title_bold'])
        s.text('lead',lead,68,420,580,128,28,'muted')
        artifact(s,'hero.manuscript','manuscript',744,90,240,250)
        artifact(s,'hero.style','style-sheet',954,236,250,254)
        artifact(s,'hero.output','editable-slide',736,444,300,222)
        s.edge('hero.manuscript','hero.style',1000,182,1080,220,'hero.to-style')
        s.edge('hero.style','hero.output',1090,520,1060,558,'hero.to-output')
        for i,item in enumerate(items(page,low=0,high=1)):
            s.block('meta',item,68,596,540,74)
    else:
        y=header(s,title,lead)
        if mode=='icon-rows':
            content=items(page,low=2,high=4);rh=(648-y)/len(content)
            for i,item in enumerate(content):
                yy=y+i*rh
                icon(s,'pain%d'%i,item.get('icon','lightbulb'),76,yy+20,38,muted)
                s.text('left%d'%i,item['left'],138,yy+20,400,rh-22,26,'muted')
                s.edge('pain%d'%i,'response%d'%i,556,yy+42,618,yy+42)
                icon(s,'response%d'%i,item.get('response_icon','check-check'),660,yy+20,38,accent)
                s.text('right%d'%i,item['right'],724,yy+20,480,rh-22,28,'ink',True)
                if i:shape(s,'separator%d'%i,76,yy-2,1128,1,tint(ink,.9),None,form='rect')
        elif mode in ('artifact-gallery','artifact-process'):
            content=items(page,low=2,high=3);gap=64;col=(1152-gap*(len(content)-1))/len(content)
            for i,item in enumerate(content):
                x=64+i*(col+gap)
                kind=item.get('visual')
                if not kind:raise ValueError(pid+': 对象构图每项需 visual 指定实际产物')
                artifact(s,'object%d'%i,kind,x+10,y+12,col-20,228)
                s.block('item%d'%i,item,x,y+272,col,646-y-272)
                if mode=='artifact-process' and i<len(content)-1:
                    s.edge('object%d'%i,'object%d'%(i+1),x+col+5,y+126,x+col+gap-6,y+126)
        elif mode=='manuscript-anatomy':
            content=items(page,low=3,high=3)
            shape(s,'document',84,y,500,420,'FFFFFF',tint(ink,.82),1.2)
            icon(s,'doc-icon','file-text',112,y+24,42)
            for i,item in enumerate(content):
                yy=y+94+i*102
                shape(s,'field-zone%d'%i,112,yy,444,72,tint(accent,.93),None)
                s.text('field-name%d'%i,item['label'],132,yy+14,390,46,28,'ink',True)
                s.edge('field-zone%d'%i,'annotation%d'%i,602,yy+35,700,yy+35)
                s.block('annotation%d'%i,item,750,yy-6,450,132)
        elif mode=='showcase-choice':
            content=items(page,'options',2,3,'option');gap=36;col=(1152-gap*(len(content)-1))/len(content)
            for i,item in enumerate(content):
                if not item.get('image'):raise ValueError(pid+': showcase-choice 必须展示真实候选预览')
                x=64+i*(col+gap)
                shape(s,'preview-frame%d'%i,x-1,y-1,col+2,col*9/16+2,'FFFFFF',tint(ink,.82),1)
                s.add('image','preview%d'%i,x,y,col,col*9/16,path=str((base/item['image']).resolve()))
                s.text('choice-mark%d'%i,chr(65+i),x,y+col*9/16+17,34,42,27,'accent',True)
                s.text('choice-name%d'%i,item['label'],x+44,y+col*9/16+17,col-44,42,27,'ink',True)
                if item.get('detail'):s.text('choice-detail%d'%i,item['detail'],x,y+col*9/16+64,col,38,22,'muted')
                s.edge('option%d'%i,'decision',x+col/2,560,640,590,'choice-edge%d'%i)
            s.text('decision',page['decision']['label'],390 if page.get('result') else 250,600,500 if page.get('result') else 780,42,28,'accent',True,align='center')
            if page.get('result'):s.text('result',page['result']['label'],916,602,290,38,24,'ink',True)
            for item in items(page,'inputs',0,1,'input'):s.text('reference-input',item['label'],68,656,1100,34,20,'muted')
        elif mode=='illustrated-routes':
            content=items(page,'paths',2,2,'path')
            for i,item in enumerate(content):
                yy=y+28+i*188
                icon(s,'path-icon%d'%i,item.get('icon','braces'),76,yy,52)
                s.block('path%d'%i,item,150,yy,286,128)
                s.edge('path%d'%i,'artifact',448,yy+54,530,y+176)
            artifact(s,'artifact-visual','editable-slide',560,y+54,294,240)
            # Text attached to the actual artifact states the intended outcome once.
            if page['artifact'].get('label')!='可编辑 PPTX':s.text('artifact',page['artifact']['label'],564,y+316,290,54,25,'accent',True)
            icon(s,'check-icon','scan-eye',976,y+56,70)
            s.block('check',page['check'],930,y+154,282,164)
            s.edge('artifact','check',868,y+174,916,y+174)
            s.line('return-down',1080,y+332,1080,642)
            s.line('return-across',1080,642,704,642)
            s.edge('check','artifact',704,642,704,y+314,'return-up')
            s.text('return-label',page.get('return_label','修正后复检'),760,650,390,32,20,'muted')
        elif mode=='request':
            content=items(page,low=1,high=3)
            icon(s,'message-icon','message-square',76,y+12,74)
            s.text('statement',content[0]['label'],192,y+8,960,150,46,'ink',True)
            if content[0].get('detail'):s.text('request-detail',content[0]['detail'],196,y+178,940,90,25,'muted')
            for i,item in enumerate(content[1:]):
                icon(s,'material-icon%d'%i,'files',80+i*590,542,42)
                s.block('support%d'%i,item,146+i*590,534,450,110)
        elif mode=='inspection-cycle':
            content=items(page,low=2,high=3);gap=64;col=(1152-gap*(len(content)-1))/len(content)
            for i,item in enumerate(content):
                x=64+i*(col+gap)
                icon(s,'inspect-icon%d'%i,item.get('icon','scan-eye'),x+8,y+26,90)
                s.block('step%d'%i,item,x,y+160,col,204)
                if i<len(content)-1:s.edge('step%d'%i,'step%d'%(i+1),x+col+4,y+74,x+col+gap-6,y+74)
            s.line('return-down',1112,580,1112,632)
            s.line('return-across',1112,632,110,632)
            s.edge('step%d'%(len(content)-1),'step0',110,632,110,580,'return-up')
            s.text('feedback-label',page.get('return_label','修正后复检'),350,642,660,36,22,'muted',align='center')
    s.text('page-number',pid[1:],1164,692,52,24,16,'muted',align='right')

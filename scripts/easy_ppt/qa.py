"""Read actual PPTX, compare with independently compiled scene, never rewrite source."""
from pathlib import Path
from pptx import Presentation
from pptx.oxml.ns import qn
from pptx.enum.chart import XL_CHART_TYPE
from .backend import emu, vector_geometry, geometry_signature,native_form
from .contract import digest


def check_frames(tf,text,node,errors,ident):
    if tf.text!=str(text): errors.append(ident+': 文本变化')
    for p in tf.paragraphs:
        for run in p.runs:
            f=run.font
            if f.size is None or abs(f.size.pt-node['size']*.75)>.01: errors.append(ident+': 字号单位或值变化')
            if f.name!=node['font']: errors.append(ident+': 字体变化')
            try:
                if str(f.color.rgb)!=node['color']: errors.append(ident+': 文字颜色变化')
            except (AttributeError,TypeError): errors.append(ident+': 文字颜色未显式指定')
            if bool(f.bold)!=bool(node.get('bold',False)): errors.append(ident+': 字重变化')
            ea=run._r.get_or_add_rPr().find(qn('a:ea'))
            if ea is None or ea.get('typeface')!=(node.get('ea_font') or node['font']): errors.append(ident+': 中文字体缺失')
        if p.line_spacing is None or abs(p.line_spacing-1.22)>.001: errors.append(ident+': 行距变化')
    if not tf.word_wrap or tf.auto_size is None or int(tf.auto_size)!=0: errors.append(ident+': 文本换行/自动缩字设置变化')


def inspect_pptx(pptx,scenes,theme):
    errors=[]
    prs=Presentation(pptx)
    if (prs.slide_width,prs.slide_height)!=(emu(1280),emu(720)): errors.append('画幅变化')
    if len(prs.slides)!=len(scenes): errors.append('PPTX 页数变化')
    for slide,scene in zip(prs.slides,scenes):
        pid=scene['id']; page_theme=scene.get('page_style',theme)
        try:
            if str(slide.background.fill.fore_color.rgb)!=page_theme['background']: errors.append(pid+': 背景变化')
        except (AttributeError,TypeError): errors.append(pid+': 背景未显式指定')
        shapes={s.name:s for s in slide.shapes}
        if [s.name for s in slide.shapes]!=[n['id'] for n in scene['nodes']]:errors.append(pid+': native drawing order changed')
        if len(shapes)!=len(slide.shapes) or set(shapes)!={n['id'] for n in scene['nodes']}: errors.append(pid+': 对象缺失、重复或额外对象')
        if scene.get('regions'):
            from .regions import region_issues
            for region in scene['regions']:
                actual=[];prefix=pid+'.components.'+region['component']+'.'
                for name,shape in shapes.items():
                    if not name.startswith(prefix):continue
                    line=int(shape.shape_type)==9
                    box=([shape.begin_x,shape.begin_y,shape.end_x-shape.begin_x,shape.end_y-shape.begin_y] if line else [shape.left,shape.top,shape.width,shape.height])
                    actual.append({'id':name,'kind':'line' if line else 'object','box':[v/emu(1) for v in box]})
                if not actual:errors.append(region['path']+': 区域组件缺失')
                errors.extend(region['path']+': '+e for e in region_issues(region['box'],actual))
        from .design_risks import overlap_issues
        actual_nodes=[]
        for node in scene['nodes']:
            actual=shapes.get(node['id'])
            if actual is not None:
                actual_nodes.append(dict(node,box=[actual.left/emu(1),actual.top/emu(1),actual.width/emu(1),actual.height/emu(1)]))
        errors.extend(overlap_issues(actual_nodes))
        for node in scene['nodes']:
            ident=node['id']; shape=shapes.get(ident)
            if shape is None: continue
            if shape._element.find(qn('p:style')) is not None or shape._element.xpath('.//a:outerShdw | .//a:innerShdw'):
                errors.append(ident+': 存在继承样式或非预期阴影')
            x,y,w,h=node['box']; kind=node['kind']
            actual=[shape.left,shape.top,shape.width,shape.height]
            expected=[emu(v) for v in node['box']]
            if kind=='line':
                actual=[shape.begin_x,shape.begin_y,shape.end_x,shape.end_y]
                expected=[emu(v) for v in (x,y,x+w,y+h)]
                ends=shape._element.xpath('.//a:tailEnd')
                if bool(ends)!=node['arrow'] or (ends and ends[0].get('type')!='triangle'): errors.append(ident+': 箭头方向/端点变化')
                if shape.line.width is None or abs(shape.line.width.pt-node['width']*.75)>.01: errors.append(ident+': 线宽变化')
                try:
                    if str(shape.line.color.rgb)!=node['color']: errors.append(ident+': 线色变化')
                except (AttributeError,TypeError): errors.append(ident+': 线色缺失')
            elif kind in ('shape','vector'):
                if kind=='vector':
                    geom=shape._element.find('.//'+qn('a:custGeom'))
                    if geom is None or geometry_signature(geom)!=geometry_signature(vector_geometry(node['paths'])):
                        errors.append(ident+': 原生图标路径变化')
                fill=node.get('fill')
                if kind=='shape' and shape.auto_shape_type!=native_form(node.get('form','rect')):errors.append(ident+': native contour changed')
                try:
                    if fill and str(shape.fill.fore_color.rgb)!=fill:errors.append(ident+': 图形填色变化')
                    if not fill and int(shape.fill.type)!=5:errors.append(ident+': 图形应无填充')
                    color=node['color'] if kind=='vector' else node.get('line')
                    if color and str(shape.line.color.rgb)!=color:errors.append(ident+': 图形线色变化')
                    if color and abs(shape.line.width.pt-(node['width'] if kind=='vector' else node['line_width'])*.75)>.01:errors.append(ident+': 图形线宽变化')
                except (AttributeError,TypeError):errors.append(ident+': 图形样式缺失')
            elif kind=='image':
                if digest(shape.image.blob)!=node['asset_sha256']: errors.append(ident+': 图片变化')
                from PIL import Image
                with Image.open(node['path']) as image: iw,ih=image.size
                scale=min(w/iw,h/ih); aw,ah=iw*scale,ih*scale
                expected=[emu(v) for v in (x+(w-aw)/2,y+(h-ah)/2,aw,ah)]
            if any(abs(a-b)>2 for a,b in zip(actual,expected)): errors.append(ident+': 几何边界变化')
            if kind=='text':
                if not shape.has_text_frame: errors.append(ident+': 非文本对象'); continue
                check_frames(shape.text_frame,node['text'],node,errors,ident)
                align={'left':1,'center':2,'right':3}.get(node.get('align'),1)
                if any(p.alignment is None or int(p.alignment)!=align for p in shape.text_frame.paragraphs): errors.append(ident+': 对齐变化')
                if any(abs(getattr(shape.text_frame,'margin_'+side)-emu(2))>2 for side in ('left','right','top','bottom')): errors.append(ident+': 文本内边距变化')
            elif kind=='table':
                if not shape.has_table: errors.append(ident+': 非原生表格'); continue
                table=shape.table
                if len(table.rows)!=len(node['rows']) or len(table.columns)!=len(node['rows'][0]): errors.append(ident+': 表格尺寸变化'); continue
                for r,row in enumerate(node['rows']):
                    for c,value in enumerate(row):
                        cell=table.cell(r,c)
                        check_frames(cell.text_frame,value,dict(node,bold=r==0,color=node.get('header_color',node['color']) if r==0 else node['color']),errors,ident)
                        try:
                            if str(cell.fill.fore_color.rgb)!=(node['fill'] if r==0 else node.get('background',page_theme['background'])): errors.append(ident+': 表格填充变化')
                        except (AttributeError,TypeError): errors.append(ident+': 表格填充未显式指定')
                if any(abs(r.height-emu(h/len(node['rows'])))>len(node['rows']) for r in table.rows): errors.append(ident+': 表格行高变化')
                if any(abs(c.width-emu(w/len(node['rows'][0])))>len(node['rows'][0]) for c in table.columns): errors.append(ident+': 表格列宽变化')
            elif kind=='chart':
                if not shape.has_chart: errors.append(ident+': 非原生图表'); continue
                chart=shape.chart
                if node.get('show_legend') and not chart.has_legend:errors.append(ident+': 图表系列说明缺失')
                if chart.has_title:errors.append(ident+': 出现非预期图表标题')
                expected_type={'bar':XL_CHART_TYPE.BAR_CLUSTERED,'column':XL_CHART_TYPE.COLUMN_CLUSTERED,'line':XL_CHART_TYPE.LINE}[node['data'].get('type','bar')]
                if node.get('background'):
                    fills=chart._chartSpace.xpath('./c:spPr/a:solidFill/a:srgbClr | ./c:chart/c:plotArea/c:spPr/a:solidFill/a:srgbClr')
                    if len(fills)!=2 or any(f.get('val')!=node['background'] for f in fills):errors.append(ident+': 图表背景变化')
                if node.get('series_colors'):
                    for i,series in enumerate(chart.series):
                        try:
                            if str(series.format.fill.fore_color.rgb)!=node['series_colors'][i%len(node['series_colors'])]:errors.append(ident+': 图表系列色变化')
                        except (TypeError,AttributeError):errors.append(ident+': 图表系列色缺失')
                if chart.chart_type!=expected_type: errors.append(ident+': 图表类型变化')
                for axis in (chart.category_axis,chart.value_axis):
                    f=axis.tick_labels.font
                    if f.name!=node['font'] or f.size is None or abs(f.size.pt-node['size']*.75)>.01: errors.append(ident+': 图表字体或字号变化')
                if not chart.plots[0].has_data_labels: errors.append(ident+': 数据标签缺失')
                if [str(c.label) for c in chart.plots[0].categories]!=[str(c) for c in node['data']['categories']]: errors.append(ident+': 图表类别变化')
                values=[{'name':z.name,'values':list(z.values)} for z in chart.series]
                if values!=node['data']['series']: errors.append(ident+': 图表数据变化')
    return sorted(set(errors))

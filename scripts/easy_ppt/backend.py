"""Native editable PowerPoint objects. No HTML reconstruction or automatic text changes."""
from io import BytesIO
from PIL import Image
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_AUTO_SIZE, PP_ALIGN, MSO_ANCHOR
from pptx.oxml.xmlchemy import OxmlElement
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt
from vendor.slide_maker_flat import _flat

STRICT_MARK = 'easy-ppt-discipline'  # followed by: enforced | preview | off


def emu(px):
    return round(px*914400/96)


def font(run, name, size, color, bold=False, ea=None):
    run.font.name=name
    run.font.size=Pt(size*.75)
    run.font.bold=bold
    run.font.color.rgb=RGBColor.from_string(color)
    for tag in ('a:ea','a:cs'):
        child=run._r.get_or_add_rPr().find(qn(tag))
        if child is None:
            child=OxmlElement(tag)
            run._r.get_or_add_rPr().append(child)
        # A Latin-only display face leaves the Chinese half of a run to a system
        # default; node['ea_font'] keeps that half on the deck's Chinese face.
        child.set('typeface',ea if tag=='a:ea' and ea else name)


def frame(tf,text,node,margin=2):
    tf.clear()
    tf.word_wrap=True
    tf.auto_size=MSO_AUTO_SIZE.NONE
    tf.vertical_anchor=MSO_ANCHOR.TOP
    tf.margin_left=tf.margin_right=emu(margin)
    tf.margin_top=tf.margin_bottom=emu(margin)
    for i,line in enumerate(str(text).split('\n')):
        p=tf.paragraphs[0] if i==0 else tf.add_paragraph()
        p.alignment={'left':PP_ALIGN.LEFT,'center':PP_ALIGN.CENTER,'right':PP_ALIGN.RIGHT}.get(node.get('align'),PP_ALIGN.LEFT)
        p.line_spacing=1.22
        p.space_before=p.space_after=Pt(0)
        run=p.add_run(); run.text=line
        font(run,node['font'],node['size'],node['color'],node.get('bold',False),node.get('ea_font'))


def vector_geometry(paths):
    geom=OxmlElement('a:custGeom')
    for tag in ('a:avLst','a:gdLst','a:ahLst','a:cxnLst'):
        geom.append(OxmlElement(tag))
    rect=OxmlElement('a:rect')
    for key,value in zip(('l','t','r','b'),('l','t','r','b')):rect.set(key,value)
    geom.append(rect)
    plist=OxmlElement('a:pathLst');geom.append(plist)
    path=OxmlElement('a:path');path.set('w','24000');path.set('h','24000');path.set('fill','none');plist.append(path)
    for op in paths:
        tag={'M':'moveTo','L':'lnTo','C':'cubicBezTo','Z':'close'}[op[0]]
        el=OxmlElement('a:'+tag)
        for i in range(1,len(op),2):
            pt=OxmlElement('a:pt');pt.set('x',str(round(op[i]*1000)));pt.set('y',str(round(op[i+1]*1000)));el.append(pt)
        path.append(el)
    return geom


def geometry_signature(el):
    return (el.tag,tuple(sorted(el.attrib.items())),tuple(geometry_signature(c) for c in el))


def native_form(name):
    aliases={'rect':'RECTANGLE','rounded':'ROUNDED_RECTANGLE','ellipse':'OVAL'}
    key=aliases.get(name,str(name).upper().replace('-','_'))
    if key not in MSO_SHAPE.__members__:raise ValueError('Unsupported native Office shape: '+str(name))
    return MSO_SHAPE[key]


def build(scenes, theme, output, discipline=None):
    """Write native slides; ``discipline`` records the gate state in the file's own metadata.

    The keyword travels with the PPTX, so a later check can tell whether the file was
    produced under the visual-discipline gate without trusting any side file.
    """
    prs=Presentation()
    if discipline:prs.core_properties.keywords=STRICT_MARK+' '+discipline
    prs.slide_width=emu(1280); prs.slide_height=emu(720)
    for scene in scenes:
        page_theme=scene.get('page_style',theme)
        slide=prs.slides.add_slide(prs.slide_layouts[6])
        slide.background.fill.solid(); slide.background.fill.fore_color.rgb=RGBColor.from_string(page_theme['background'])
        for node in scene['nodes']:
            x,y,w,h=node['box']; kind=node['kind']
            if kind=='line':
                shape=slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT,emu(x),emu(y),emu(x+w),emu(y+h))
                shape.line.color.rgb=RGBColor.from_string(node['color'])
                shape.line.width=Pt(node['width']*.75)
                if node['arrow']:
                    end=OxmlElement('a:tailEnd'); end.set('type','triangle')
                    shape.line._get_or_add_ln().append(end)
            elif kind in ('shape','vector'):
                form=native_form(node.get('form','rect'))
                shape=slide.shapes.add_shape(form,emu(x),emu(y),emu(w),emu(h))
                if node.get('fill'):
                    shape.fill.solid();shape.fill.fore_color.rgb=RGBColor.from_string(node['fill'])
                else:shape.fill.background()
                color=node['color'] if kind=='vector' else node.get('line')
                if color:
                    shape.line.color.rgb=RGBColor.from_string(color)
                    shape.line.width=Pt((node['width'] if kind=='vector' else node['line_width'])*.75)
                else:shape.line.fill.background()
                if kind=='vector':
                    sp=shape._element.spPr
                    old=sp.find(qn('a:prstGeom'));sp.remove(old);sp.insert(1,vector_geometry(node['paths']))
                    ln=shape.line._get_or_add_ln();ln.set('cap','rnd');ln.append(OxmlElement('a:round'))
                elif node.get('form')=='rounded':shape.adjustments[0]=.08
            elif kind=='text':
                shape=slide.shapes.add_textbox(emu(x),emu(y),emu(w),emu(h))
                frame(shape.text_frame,node['text'],node)
            elif kind=='image':
                with Image.open(node['path']) as im:
                    iw,ih=im.size
                ratio=min(w/iw,h/ih)
                aw,ah=iw*ratio,ih*ratio
                shape=slide.shapes.add_picture(node['path'],emu(x+(w-aw)/2),emu(y+(h-ah)/2),emu(aw),emu(ah))
            elif kind=='table':
                rows=node['rows']
                shape=slide.shapes.add_table(len(rows),len(rows[0]),emu(x),emu(y),emu(w),emu(h))
                for r,row in enumerate(rows):
                    for c,value in enumerate(row):
                        cell=shape.table.cell(r,c)
                        cell.fill.solid(); cell.fill.fore_color.rgb=RGBColor.from_string(node['fill'] if r==0 else node.get('background',page_theme['background']))
                        frame(cell.text_frame,value,dict(node,bold=r==0,color=node.get('header_color',node['color']) if r==0 else node['color']),8)
            elif kind=='chart':
                data=node['data']; chart_data=CategoryChartData()
                chart_data.categories=data['categories']
                for series in data['series']:
                    chart_data.add_series(series['name'],series['values'])
                types={'bar':XL_CHART_TYPE.BAR_CLUSTERED,'column':XL_CHART_TYPE.COLUMN_CLUSTERED,'line':XL_CHART_TYPE.LINE}
                shape=slide.shapes.add_chart(types[data.get('type','bar')],emu(x),emu(y),emu(w),emu(h),chart_data)
                chart=shape.chart
                chart.has_title=False
                if node.get('background'):
                    for parent in (chart._chartSpace,chart._chartSpace.chart.plotArea):
                        sp=parent.find(qn('c:spPr'))
                        if sp is None:
                            sp=OxmlElement('c:spPr')
                            parent.insert_element_before(sp,'c:txPr','c:externalData','c:printSettings','c:userShapes','c:extLst')
                        fill=OxmlElement('a:solidFill');rgb=OxmlElement('a:srgbClr');rgb.set('val',node['background']);fill.append(rgb);sp.append(fill)
                        ln=OxmlElement('a:ln');ln.append(OxmlElement('a:noFill'));sp.append(ln)
                chart.has_legend=len(data['series'])>1 or bool(node.get('show_legend'))
                if chart.has_legend:
                    chart.legend.position=XL_LEGEND_POSITION.BOTTOM
                    chart.legend.font.name=node['font']; chart.legend.font.size=Pt(node['size']*.75)
                    chart.legend.font.color.rgb=RGBColor.from_string(node['color'])
                for axis in (chart.category_axis,chart.value_axis):
                    axis.tick_labels.font.name=node['font']; axis.tick_labels.font.size=Pt(node['size']*.75)
                    axis.tick_labels.font.color.rgb=RGBColor.from_string(node['color'])
                for i,series in enumerate(chart.series):
                    colors=node.get('series_colors') or [node['accent'],theme['muted']]
                    color=colors[i%len(colors)]
                    series.format.fill.solid(); series.format.fill.fore_color.rgb=RGBColor.from_string(color)
                    series.format.line.color.rgb=RGBColor.from_string(color)
                chart.plots[0].has_data_labels=True
                chart.plots[0].data_labels.font.name=node['font']
                chart.plots[0].data_labels.font.size=Pt(16)
                chart.plots[0].data_labels.font.color.rgb=RGBColor.from_string(node['color'])
            else:
                raise ValueError('unsupported native object: '+kind)
            shape.name=node['id']
            _flat(shape)
    prs.save(output)


def discipline_state(pptx):
    """Read the gate state a PPTX was built with (None when the mark is absent)."""
    from pptx import Presentation as _open
    words=(_open(str(pptx)).core_properties.keywords or '').split()
    return words[words.index(STRICT_MARK)+1] if STRICT_MARK in words and words.index(STRICT_MARK)+1<len(words) else None

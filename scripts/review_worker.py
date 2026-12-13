#!/usr/bin/env python3
"""Frozen worker invoked by review_gate; reads sealed requirements, never edits them."""
import argparse
from decimal import Decimal
from pathlib import Path
import sys
from check_deck import check
from easy_ppt.contract import read_json,write_json,source_units,numbers
from pptx import Presentation


def verify(store,submission,source,pptx,original_base,output,sample=False):
    output=Path(output);submission=Path(submission)
    report=check(submission/pptx,submission/source,require_full=not sample,original_base=original_base)
    source_path=submission/source
    from easy_ppt.document import read_input
    raw=read_input(source_path);outline=(source_path.parent/raw['outline']).resolve()
    if outline.read_bytes()!=(Path(store)/'original-outline.md').read_bytes():report['errors'].append('原始文稿与冻结基线不同')
    required=read_json(Path(store)/'requirements.json');prs=Presentation(submission/pptx)
    if len(prs.slides)!=required['page_count']:report['errors'].append('实际页数与冻结要求不同')
    units=source_units(Path(store)/'original-outline.md')
    def numeric_set(text):
        return {(Decimal(n.rstrip('%％').replace(',','')),n.endswith(('%','％'))) for n in numbers(text)}
    for index,slide in enumerate(prs.slides,1):
        visible=[]
        def collect(shapes):
            for shape in shapes:
                if int(shape.shape_type)==6:collect(shape.shapes)
                if shape.name.startswith('P'+str(index)+'.furniture.'):continue
                if shape.has_text_frame:visible.append(shape.text)
                if shape.has_table:visible.extend(c.text for r in shape.table.rows for c in r.cells)
                if shape.has_chart:
                    visible.extend(c.label for c in shape.chart.plots[0].categories)
                    for series in shape.chart.series:visible.extend([series.name]+[str(v) for v in series.values])
        collect(slide.shapes);text='\n'.join(visible);pid='P'+str(index)
        for phrase in required.get('required_text',{}).get(pid,[]):
            if phrase not in text:report['errors'].append(pid+': 冻结必要文字缺失 '+phrase)
        missing=numeric_set('\n'.join(v for k,v in units.items() if k.startswith(pid+'.')))-numeric_set(text)
        if missing:report['errors'].append(pid+': 冻结原稿数值缺失 '+','.join(str(n)+('%' if pct else '') for n,pct in sorted(missing)))
    report['ok']=not report['errors'];report['aesthetic_acceptance']='pending';write_json(output/'mechanical.json',report)
    return report


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('store','submission','source','pptx','original-base','output'):p.add_argument('--'+key,required=True)
    p.add_argument('--sample',action='store_true');p.add_argument('--render-dir');a=p.parse_args(argv)
    try:
        if a.render_dir:
            from review_design import render_cues
            result=render_cues(Path(a.submission)/a.pptx,a.render_dir,read_json(Path(a.store)/'requirements.json')['page_count'])
            write_json(Path(a.output)/'render-cues.json',{'pages':result,'scope':'upstream reported cues only; no aesthetic gate'});return 0
        r=verify(a.store,a.submission,a.source,a.pptx,a.original_base,a.output,a.sample)
        return 0 if r['ok'] else 2
    except Exception as exc:
        write_json(Path(a.output)/('render-cues.json' if a.render_dir else 'mechanical.json'),{'ok':False,'errors':[type(exc).__name__+': '+str(exc)],'aesthetic_acceptance':'pending'})
        return 2
if __name__=='__main__':sys.exit(main())

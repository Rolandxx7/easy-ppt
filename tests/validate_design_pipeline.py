#!/usr/bin/env python3
"""Validate executable page design across four manuscript types and three languages.

Runs scaffold -> executable style -> selected native samples -> full decks ->
independent contracts -> actual renders/cache. It uses synthetic visual choices for runtime verification.
"""
import argparse
import copy
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from easy_ppt.contract import read_json,write_json
from easy_ppt.design_style import style_document
from render_pptx_preview import page_keys


def run(*args):
    start=time.perf_counter();result=subprocess.run([sys.executable,*map(str,args)],capture_output=True,text=True)
    if result.returncode:raise RuntimeError(' '.join(map(str,args))+'\n'+result.stdout+result.stderr)
    return round(time.perf_counter()-start,3),result.stdout


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',required=True);args=p.parse_args()
    out=Path(args.output).resolve();out.mkdir(parents=True,exist_ok=True)
    styles=out/'styles';styles.mkdir(exist_ok=True)
    for lang in ('editorial','blueprint','signal'):
        for density in ('comfortable','dense'):
            text=style_document(lang)
            if density=='dense':text=text.replace('"comfortable"','"dense"')
            (styles/(lang+'-'+density+'.md')).write_text(text,encoding='utf-8')
    cases={}
    for name in ('product-intro','operating-review','technical-proposal','dense-manuscript'):
        source=ROOT/'examples/cases'/name;dest=out/name;dest.mkdir(exist_ok=True)
        shutil.copyfile(source/'outline.md',dest/'outline.md')
        content=read_json(source/'content.json');cases[name]=content
        density=content['style'].get('density','comfortable')
        for lang in ('editorial','blueprint','signal'):
            value=copy.deepcopy(content);value['style']='../styles/'+lang+'-'+density+'.md'
            value['style_selection']={'status':'pending'}
            write_json(dest/(lang+'.json'),value)
    # Raw scaffold requires no rendering or layout fields; a model then reviews relationships.
    _,scaffold_output=run(ROOT/'scripts/plan_deck.py','--init',out/'operating-review/outline.md','--output',out/'scaffold.json')
    intro=out/'product-intro';samples=intro/'samples';samples.mkdir(exist_ok=True)
    for lang in ('editorial','blueprint','signal'):
        deck=intro/(lang+'-sample.pptx')
        run(ROOT/'scripts/build_deck.py',intro/(lang+'.json'),'--pages','4','--output',deck,'--lock-sample',intro/(lang+'.lock.json'))
        run(ROOT/'scripts/render_pptx_preview.py',deck,'--output-dir',intro/(lang+'-sample-preview'))
        shutil.copyfile(intro/(lang+'-sample-preview/page-1.png'),samples/(lang+'.png'))
        value=read_json(intro/(lang+'.json'));value['approved_sample']=lang+'.lock.json';write_json(intro/(lang+'.json'),value)
    technical=out/'technical-proposal'
    run(ROOT/'scripts/build_deck.py',technical/'editorial.json','--pages','3','--output',technical/'architecture.pptx')
    run(ROOT/'scripts/render_pptx_preview.py',technical/'architecture.pptx','--output-dir',technical/'architecture-preview')
    shutil.copyfile(technical/'architecture-preview/page-1.png',technical/'architecture.png')
    results=[]
    for name in cases:
        for lang in ('editorial','blueprint','signal'):
            dest=out/name;content=dest/(lang+'.json');deck=dest/(lang+'.pptx');preview=dest/(lang+'-preview')
            value=read_json(content)
            if name=='product-intro':
                lock=dest/(lang+'.lock.json')
            else:
                sample=dest/(lang+'-sample.pptx');lock=dest/(lang+'.lock.json')
                page=next(p['id'] for p in value['pages'] if p['id']!='P1')
                run(ROOT/'scripts/build_deck.py',content,'--pages',page,'--output',sample,'--lock-sample',lock)
            run(ROOT/'scripts/confirm_style.py',content,'--style',content.parent/value['style'],'--sample',lock,
                '--evidence','Synthetic fixture visual selection for '+name+'/'+lang+'; not a real user reply.')
            build_s,_=run(ROOT/'scripts/build_deck.py',content,'--output',deck)
            run(ROOT/'scripts/check_deck.py',deck,'--require-full','--report',dest/(lang+'-check.json'))
            report=read_json(dest/(lang+'-check.json'))
            if report['design_check']['status']!='checked' or report['design_check']['errors']:
                raise AssertionError('default page design inspection did not pass: '+repr(report['design_check']))
            if len(report['design_check']['checked_pages'])!=len(value['pages']):
                raise AssertionError('not all pages underwent design inspection')
            render_s,_=run(ROOT/'scripts/render_pptx_preview.py',deck,'--output-dir',preview,'--contact-sheet')
            cached_s,cache=run(ROOT/'scripts/render_pptx_preview.py',deck,'--output-dir',preview,'--contact-sheet')
            if 'PDF conversions: 0' not in cache:raise AssertionError('unchanged cache failed')
            contract=read_json(deck.with_suffix('.contract.json'))
            result={'case':name,'language':lang,'pages':len(contract['scenes']),'build_s':build_s,'render_s':render_s,'cached_s':cached_s,
                'design_check':report['design_check'],
                'decisions':[{'id':s['id'],'requested':s['design'],**s['design_decision']} for s in contract['scenes']], 'contact_sheet':str(preview/'contact-sheet.png')}
            results.append(result)
            print('%s / %s: %d pages, build %.2fs, render %.2fs'%(name,lang,result['pages'],build_s,render_s),flush=True)
    # Check one-page changes update only that page, and restore the delivered specimen.
    dest=out/'operating-review';content=dest/'editorial.json';deck=dest/'editorial.pptx';before=page_keys(deck)
    original=content.read_bytes();value=read_json(content);value['pages'][3]['pairs'][0]['right']='明确试用阶段与跟进责任'
    content.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')
    run(ROOT/'scripts/build_deck.py',content,'--output',deck)
    changed=[i for i,key in page_keys(deck).items() if before[i]!=key]
    if changed!=[4]:raise AssertionError('expected only page4 changed: '+repr(changed))
    _,cache=run(ROOT/'scripts/render_pptx_preview.py',deck,'--output-dir',dest/'editorial-preview')
    if 'Rendered PNG pages: 4;' not in cache:raise AssertionError(cache)
    content.write_bytes(original);run(ROOT/'scripts/build_deck.py',content,'--output',deck)
    run(ROOT/'scripts/check_deck.py',deck,'--require-full','--report',dest/'editorial-check.json')
    run(ROOT/'scripts/render_pptx_preview.py',deck,'--output-dir',dest/'editorial-preview','--contact-sheet')
    write_json(out/'validation.json',{'ok':True,'cases':4,'languages':3,'total_full_pages':sum(r['pages'] for r in results),
      'results':results,'cache':{'unchanged':'zero PDF conversions for every deck','single_page_change':changed},
      'source_mode':'version3 content with explicit page designs; no recipe/relation/composition/coordinates in fixtures',
      'visual_review':'pending actual contact-sheet and high-risk-page inspection',
      'boundary':'synthetic visual choices and local deterministic execution; actual user approval and aesthetic judgment require the host conversation'})
    print(out/'validation.json')


if __name__=='__main__':main()

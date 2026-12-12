#!/usr/bin/env python3
"""Opt-in real-render validation of all 12 native recipes; no external benchmark."""
import argparse
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from easy_ppt.contract import read_json, write_json


def run(*args):
    start=time.perf_counter()
    result=subprocess.run([sys.executable,*map(str,args)],capture_output=True,text=True)
    if result.returncode:
        raise RuntimeError(result.stdout+result.stderr)
    print(result.stdout,end='')
    return round(time.perf_counter()-start,3),result.stdout


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',required=True);p.add_argument('--visual',action='store_true',help='exercise illustrated compositions and flexible manuscripts');args=p.parse_args()
    out=Path(args.output).resolve();out.mkdir(parents=True,exist_ok=True)
    spec=read_json(ROOT/'examples'/('visual-deck.json' if args.visual else 'deck.json'))
    initial_theme=spec['theme']
    outline=out/'outline.md';shutil.copyfile(ROOT/'examples'/spec['outline'],outline)
    spec['outline']='outline.md'
    for page in spec['pages']:
        for item in page.get('options',[]):
            if args.visual and item.get('image'):item['image']=str((ROOT/'examples'/item['image']).resolve())
            else:item.pop('image',None)
    timings={}; samples=[]
    for theme in ('journal','drafting','poster'):
        source=out/(theme+'.json');spec['theme']=initial_theme if args.visual and theme=='drafting' else theme;write_json(source,spec)
        deck=out/(theme+'-sample.pptx')
        run(ROOT/'scripts/build_deck.py',source,'--pages','4','--output',deck,'--lock-sample',out/(theme+'.lock.json'))
        timings[theme+'_sample_render_s'],_=run(ROOT/'scripts/render_pptx_preview.py',deck,'--output-dir',out/(theme+'-preview'),'--contact-sheet')
        samples.append(out/(theme+'-preview/page-1.png'))
    spec['theme']=initial_theme if args.visual else 'journal';spec['approved_sample']='drafting.lock.json' if args.visual else 'journal.lock.json'
    for option,image in zip(spec['pages'][5]['options'],samples):option['image']=str(image)
    source=out/'deck.json';write_json(source,spec)
    timings['nine_page_build_s'],_=run(ROOT/'scripts/build_deck.py',source,'--output',out/'easy-ppt-demo.pptx')
    run(ROOT/'scripts/check_deck.py',out/'easy-ppt-demo.pptx','--report',out/'check-report.json')
    timings['nine_page_render_s'],_=run(ROOT/'scripts/render_pptx_preview.py',out/'easy-ppt-demo.pptx','--output-dir',out/'preview','--contact-sheet')
    timings['cached_render_s'],cache=run(ROOT/'scripts/render_pptx_preview.py',out/'easy-ppt-demo.pptx','--output-dir',out/'preview','--contact-sheet')
    if 'PDF conversions: 0' not in cache:raise AssertionError('unchanged render cache missed')
    # Exercise the four remaining recipes with actual editable objects and renders.
    shutil.copyfile(samples[0],out/'asset.png')
    extra={'version':2,'outline':'extra-outline.md','theme':'drafting','pages':[
      {'id':'P1','recipe':'merge','relation':'convergence','inputs':[{'role':'input','label':t,'source':['P1.body.1']} for t in ('材料','参考')],'output':{'label':'统一产物','source':['P1.body.1']}},
      {'id':'P2','recipe':'chart','relation':'quantitative','chart':{'type':'column','categories':['甲','乙'],'series':[{'name':'实际数据','values':[12,25]}],'source':['P2.body.1']}},
      {'id':'P3','recipe':'table','relation':'matrix','table':{'rows':[['项目','数量'],['甲','12'],['乙','25']],'source':['P3.body.1']}},
      {'id':'P4','recipe':'image_text','relation':'illustration','image':{'path':'asset.png','source':['P4.body.1']},'items':[{'label':'原生组件样板','detail':'样板预览作为图片素材\n右侧文字保留可编辑','source':['P4.body.1']}]}
    ]}
    text=''
    for i,title,body in ((1,'输入汇入统一产物','材料与参考汇入统一产物'),(2,'真实原生图表','甲为 12，乙为 25'),(3,'原生可编辑表格','甲为 12，乙为 25'),(4,'图片素材与可编辑说明','原生组件样板预览作为图片素材，说明文字可编辑')):
        text+='## P%d\n标题：%s\n导语：\n正文：\n- %s\n\n'%(i,title,body)
    (out/'extra-outline.md').write_text(text,encoding='utf-8');write_json(out/'extra.json',extra)
    run(ROOT/'scripts/build_deck.py',out/'extra.json','--output',out/'extra-components.pptx')
    run(ROOT/'scripts/check_deck.py',out/'extra-components.pptx','--report',out/'extra-report.json')
    run(ROOT/'scripts/render_pptx_preview.py',out/'extra-components.pptx','--output-dir',out/'extra-preview','--contact-sheet')
    write_json(out/'validation.json',{'ok':True,'recipe_count':12,'main_pages':9,'additional_pages':4,'theme_samples':3,'timings':timings,
        'scope':'local native compiler and actual LibreOffice renders; not Hy4/WorkBuddy end-to-end or external comparison',
        'visual_review':'pending human/model inspection of emitted contact sheets and selected full pages'})
    print('Integration artifacts: '+str(out))


if __name__=='__main__':main()

#!/usr/bin/env python3
"""Real portable sample -> OS-isolated frozen verification -> actual anonymous A/B.

All visual choices/judgements here are explicitly synthetic runtime fixtures.
No user aesthetic approval is created by this script.
"""
import argparse
import copy
import json
from pathlib import Path
import shutil
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from build_deck import main as build,prepare
from easy_ppt.contract import write_json,read_json,digest
from easy_ppt.document import read_input,write_input
from review_gate import seal_review,produce,verify,record_judgement,DIMENSIONS
from review_design import render_cues


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',required=True);args=p.parse_args();out=Path(args.output).resolve();out.mkdir(parents=True,exist_ok=False)
    project=out/'project';project.mkdir();shutil.copy2(ROOT/'examples/nested-regions/outline.md',project/'outline.md');shutil.copy2(ROOT/'examples/nested-regions/style.md',project/'style.md')
    raw=read_input(project/'style.md');theme=prepare(project/'style.md')[2]
    raw['style_selection']={'status':'confirmed','scope':'visual-style','method':'delegated','evidence':'Synthetic validation fixture only, no real user visual approval.','theme_sha256':digest(theme)};write_input(project/'style.md',raw)
    assert build([str(project/'style.md'),'--output',str(project/'deck.pptx')])==0
    reference=out/'reference.pptx';shutil.copy2(project/'deck.pptx',reference)
    requirements=out/'requirements.json';write_json(requirements,{'version':1,'page_count':1,'required_text':{'P1':['统一登记','实际示例','处理条件','仅处理已经确认的需求']},'comparison':{'key_pages':[1]},'purpose':'synthetic runtime test only'})
    store=out/'trusted';seal_review(store,project/'outline.md',requirements,reference)
    # Rebuild in a restricted process. Its attempt to rewrite a protected input
    # must fail, while a generated native PPTX and contract must remain possible.
    command=[sys.executable,str(ROOT/'scripts/build_deck.py'),'style.md','--output','deck.pptx']
    status,production=produce(store,project,command);assert status==0,(production/'stderr.log').read_text()
    report,run=verify(store,project,'style.md','deck.pptx',render=True)
    assert report['ok'],report
    assert (run/'comparison/index.html').is_file()
    assert not (run/'comparison/A/render-context.json').exists(),'anonymous comparison leaked renderer/source metadata'
    assert (run/'comparison/A/page-1.png').is_file() and (run/'comparison/B/page-1.png').is_file()
    mapping=read_json(run/'comparison-map.json');submission=next(k for k,v in mapping.items() if v=='submission')
    judgement=out/'synthetic-judgement.json';write_json(judgement,{'dimensions':{d:submission for d in DIMENSIONS},'key_pages':{'1':submission},'evidence':'Synthetic data to exercise judgement recording; not an actual quality comparison.'})
    assessment=record_judgement(store,run.name,judgement);assert read_json(assessment)['meets_fixed_criteria']
    # Confirm removal of a fixed required phrase cannot be hidden by rebuilding a deck.
    changed=read_input(project/'style.md');changed['pages'][0]['compose']['components']['notes']['content']['detail']='未经确认的改写'
    write_input(project/'style.md',changed);assert build([str(project/'style.md'),'--output',str(project/'deck.pptx')])==0
    failed,failed_run=verify(store,project,'style.md','deck.pptx',render=False)
    assert not failed['ok'] and (failed_run/'receipt.json').exists()
    result={'ok':True,'scope':'runtime verification only; synthetic judgement does not represent actual human acceptance','production':str(production),'passed_receipt':str(run/'receipt.json'),'comparison':str(run/'comparison/index.html'),'failed_receipt':str(failed_run/'receipt.json'),'assessment':str(assessment),'render_cues':report.get('render_cues'),'failure_reason':failed['errors']}
    write_json(out/'validation.json',result);print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()

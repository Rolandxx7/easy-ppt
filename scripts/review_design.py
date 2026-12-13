#!/usr/bin/env python3
"""Report actual-file design risks and optional upstream rendered-page cues."""
import argparse
import json
from pathlib import Path
import sys
from check_deck import check
from easy_ppt.contract import read_json,write_json,digest


def render_cues(pptx,render_dir,count):
    from render_pptx_preview import page_keys
    from vendor.slide_maker_cues import cues
    root=Path(render_dir);context=read_json(root/'render-context.json');cache=read_json(root/'render-cache.json')
    if context.get('pptx_sha256')!=digest(Path(pptx).read_bytes()) or context.get('pages')!=list(range(1,count+1)):
        raise ValueError('页图必须来自本轮最终 PPTX 并覆盖全部页面')
    keys=page_keys(pptx,digest(context['renderer']));rows=[]
    for page in range(1,count+1):
        png=root/('page-%d.png'%page);record=cache.get(str(page),{})
        if record.get('key')!=keys[page] or record.get('png_sha256')!=digest(png.read_bytes()):raise ValueError('实际页图或渲染记录已变化：'+str(page))
        rows.append({'page':page,'cues':cues(png)})
    return rows


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('pptx');p.add_argument('--deck');p.add_argument('--report',required=True);p.add_argument('--render-dir');p.add_argument('--require-full',action='store_true')
    args=p.parse_args(argv)
    try:
        result=check(args.pptx,args.deck,require_full=args.require_full)
        if args.render_dir:result['render_cues']=render_cues(args.pptx,args.render_dir,result['pages'])
        result['aesthetic_acceptance']='pending: observable cues and risks do not certify quality'
        write_json(args.report,result);print(json.dumps({'ok':result['ok'],'risks':len(result['design_risks']),'report':args.report},ensure_ascii=False));return 0 if result['ok'] else 2
    except (ValueError,OSError,KeyError,ImportError) as exc:
        print('ERROR: '+str(exc),file=sys.stderr);return 2
if __name__=='__main__':sys.exit(main())

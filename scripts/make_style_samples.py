#!/usr/bin/env python3
"""Create real, editable candidate samples from one semantic content page."""
import argparse
import copy
import json
import re
import subprocess
import sys
from pathlib import Path
from easy_ppt.contract import read_json,write_json,source_units,digest
from easy_ppt.design_style import LANGUAGES,LIBRARY,load_style


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('content');p.add_argument('--page')
    p.add_argument('--languages',nargs='+',choices=list(LANGUAGES),default=list(LANGUAGES));p.add_argument('--output-dir',required=True)
    args=p.parse_args(argv)
    try:
        source=Path(args.content).resolve();raw=read_json(source)
        if raw.get('version')!=3:raise ValueError('自动样板需要 version:3 内容输入；旧格式仍可用 build_deck.py --pages')
        out=Path(args.output_dir).resolve();out.mkdir(parents=True,exist_ok=True)
        if len(args.languages)!=len(set(args.languages)):raise ValueError('候选语言不能重复')
        units=source_units(source.parent/raw['outline'])
        page=('P'+args.page.lstrip('P')) if args.page else None
        if page is None:
            rank={'points':0,'steps':1,'pairs':2,'metrics':3,'chart':4,'claim':5,'cover':9}
            candidates=[(min((rank.get(k,7) for k in v if k!='id'),default=7),i,v['id']) for i,v in enumerate(raw['pages'])]
            page=min(candidates)[2]
        if page not in {v['id'] for v in raw['pages']}:raise ValueError('未知样板页: '+page)
        style=raw.get('style',{'language':'editorial'})
        if isinstance(style,str):
            blocks=re.findall(r'```easy-ppt-style\s*\n(.*?)\n```',(source.parent/style).read_text(),re.S)
            if len(blocks)!=1:raise ValueError('style.md 需要一个执行块')
            style=json.loads(blocks[0])
        load_style(style,source.parent)
        requested_dark=None
        if 'ground' in style:
            source_manifest=read_json(LIBRARY/(LANGUAGES[style.get('language','editorial')][0]+'.json'))
            requested_dark=source_manifest['grounds'][style['ground']]['dark']
        def paths(value):
            if isinstance(value,dict):
                return {k:(str((source.parent/v).resolve()) if k in ('image','path') and isinstance(v,str) else paths(v)) for k,v in value.items()}
            if isinstance(value,list):return [paths(x) for x in value]
            return value
        index=[];candidates=[]
        def run(script,*parts):
            result=subprocess.run([sys.executable,str(Path(__file__).parent/script),*map(str,parts)],capture_output=True,text=True)
            if result.returncode:raise ValueError(result.stdout+result.stderr)
        for i,language in enumerate(args.languages):
            folder=out/chr(65+i);folder.mkdir(exist_ok=True)
            config={'language':language,'density':style.get('density','comfortable')}
            if style.get('overrides'):config['overrides']=copy.deepcopy(style['overrides'])
            manifest=read_json(LIBRARY/(LANGUAGES[language][0]+'.json'))
            grounds=list(manifest['grounds'])
            if requested_dark is not None:grounds=[g for g in grounds if manifest['grounds'][g]['dark']==requested_dark]
            selected=None;problem=None
            for ground in grounds:
                attempt=dict(config)
                if ground!='light':attempt['ground']=ground
                try:load_style(attempt,source.parent);selected=attempt;break
                except ValueError as exc:problem=exc
            if selected is None:raise ValueError('该方向无法满足已给定的品牌/对比约束: '+language+' '+str(problem))
            config=selected
            md=folder/'style.md'
            text='# '+LANGUAGES[language][2]+'\n\n```easy-ppt-style\n'+json.dumps(config,ensure_ascii=False,indent=2)+'\n```\n'
            if md.exists() and md.read_text()!=text:raise ValueError('保留已有候选，请改用新的输出目录')
            md.write_text(text,encoding='utf-8')
            value=paths(copy.deepcopy(raw));value['outline']=str((source.parent/raw['outline']).resolve());value['style']='style.md';value.pop('approved_sample',None)
            content=folder/'content.json';write_json(content,value)
            run('build_deck.py',content,'--pages',page,'--output',folder/'sample.pptx','--lock-sample',folder/'sample.lock.json')
            run('render_pptx_preview.py',folder/'sample.pptx','--output-dir',folder/'preview')
            name=LANGUAGES[language][2].split('：')[0]
            candidates.append({'name':name,'image':str(folder/'preview/page-1.png'),'render_kind':'pptx-render','summary':LANGUAGES[language][2]})
            index.append({'option':chr(65+i),'language':language,'page':page,'style':str(md),'sample':str(folder/'sample.pptx'),'lock':str(folder/'sample.lock.json')})
        manifest={'page':page,'approved_content':'\n'.join(v for k,v in units.items() if k.startswith(page+'.')),'candidates':candidates}
        write_json(out/'candidates.json',manifest)
        run('render_style_gallery.py','--candidates',out/'candidates.json','--output',out/'风格候选.html')
        write_json(out/'sample-index.json',{'content_sha256':digest(source.read_bytes()),'options':index,
                    'selection':'pending user choice or existing delegation; opening previews does not approve a style'})
        print('Actual candidate overview: '+str(out/'风格候选.png')+'\nIndex: '+str(out/'sample-index.json'))
        return 0
    except (ValueError,KeyError,TypeError,OSError) as e:print('ERROR: '+str(e),file=sys.stderr);return 2


if __name__=='__main__':sys.exit(main())

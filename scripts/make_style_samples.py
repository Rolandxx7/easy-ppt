#!/usr/bin/env python3
"""Create real, editable candidate samples from one semantic content page."""
import argparse
import copy
import json
import re
import sys
from pathlib import Path
from build_deck import prepare
from easy_ppt.process import run_tool
from easy_ppt.contract import read_json,write_json,source_units,digest
from easy_ppt.design_style import LANGUAGES,LIBRARY,load_style
from easy_ppt.style_selection import content_basis


def directions(value):
    """Content-specific visual choices; backend IDs are implementation details."""
    rows=value.get('directions') if isinstance(value,dict) else None
    if not isinstance(rows,list) or not 1<=len(rows)<=3:
        raise ValueError('directions 需要 1–3 个本稿视觉方案，通常三个')
    names=set()
    for row in rows:
        if not isinstance(row,dict):raise ValueError('视觉方案须为对象')
        for key in ('name','summary','reason'):
            if not isinstance(row.get(key),str) or not row[key].strip():
                raise ValueError('视觉方案需要本稿的名称、视觉特点和适配依据：'+key)
        if re.search(r'可编辑|\beditable\b',row['name'],re.I):
            raise ValueError('可编辑是所有方向的交付能力，不能作为风格名称')
        if row['name'] in names:raise ValueError('候选名称重复')
        names.add(row['name'])
        if not isinstance(row.get('style'),dict) or row['style'].get('language') not in LANGUAGES:
            raise ValueError('每个方案需要可执行 style；language 绑定可用实现')
    return rows


def composition(scene):
    """Compare content-bearing objects and links, ignoring palette and page furniture."""
    edges = {edge['object'] for edge in scene['edges']}
    objects = {}
    for node in scene['nodes']:
        role = node['id'].split('.', 1)[1]
        if role.startswith('furniture.') or role == 'header-rule':
            continue
        if node['kind'] in ('text', 'image', 'chart', 'table', 'vector') or node['id'] in edges or role.endswith('.paper'):
            objects[(role, node['kind'])] = node
    return objects


def similar_composition(first, second):
    if first.keys() != second.keys():
        return False
    for key, a in first.items():
        b = second[key]
        # Ignore small baseline shifts and theme-specific type adjustments.
        if any(abs(m-n) > limit for m,n,limit in zip(a['box'], b['box'], (48,48,60,48))):
            return False
        if a.get('size') and abs(a['size']-b['size']) > .25 * min(a['size'], b['size']):
            return False
    return True


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('content');p.add_argument('--page')
    group=p.add_mutually_exclusive_group(required=True)
    group.add_argument('--directions',help='本稿视觉方案 JSON：名称、特点、适配理由与执行 style')
    group.add_argument('--languages',nargs='+',choices=list(LANGUAGES),help='明确指定内置方向时使用；不是默认推荐菜单')
    p.add_argument('--palette-variants', action='store_true', help='仅在用户明确比较同版配色时保留相同构图')
    p.add_argument('--output-dir',required=True)
    args=p.parse_args(argv)
    try:
        source=Path(args.content).resolve();raw=read_json(source)
        if raw.get('version')!=3:raise ValueError('自动样板需要 version:3 内容输入；旧格式仍可用 build_deck.py --pages')
        out=Path(args.output_dir).resolve();out.mkdir(parents=True,exist_ok=True)
        if args.languages and len(args.languages)!=len(set(args.languages)):raise ValueError('候选语言不能重复')
        units=source_units(source.parent/raw['outline'])
        page=('P'+args.page.lstrip('P')) if args.page else None
        if page is None:
            rank={'points':0,'steps':1,'pairs':2,'metrics':3,'chart':4,'claim':5,'cover':9}
            candidates=[(min((rank.get(k,7) for k in v if k!='id'),default=7),i,v['id']) for i,v in enumerate(raw['pages'])]
            page=min(candidates)[2]
        if page not in {v['id'] for v in raw['pages']}:raise ValueError('未知样板页: '+page)
        style=raw.get('style',{'language':'editorial'})
        if isinstance(style,str):
            blocks=re.findall(r'```easy-ppt-style\s*\n(.*?)\n```',(source.parent/style).read_text(encoding='utf-8'),re.S)
            if len(blocks)!=1:raise ValueError('style.md 需要一个执行块')
            style=json.loads(blocks[0])
        load_style(style,source.parent)
        if args.directions:
            proposals=directions(read_json(args.directions))
        else:
            proposals=[{'name':LANGUAGES[language][2].split('：')[0],
                        'summary':LANGUAGES[language][2],
                        'reason':'按已明确指定的方向制作；适配说明由智能体结合本稿补充。',
                        'style':{'language':language,'density':style.get('density','comfortable'),
                                 **({'overrides':copy.deepcopy(style['overrides'])} if style.get('overrides') else {})}}
                       for language in args.languages]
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
            result=run_tool([sys.executable,str(Path(__file__).parent/script),*map(str,parts)],text=True)
            if result.returncode:raise ValueError(result.stdout+result.stderr)
        accepted_layouts = []
        for proposal in proposals:
            language=proposal['style']['language']
            config=copy.deepcopy(proposal['style'])
            manifest=read_json(LIBRARY/(LANGUAGES[language][0]+'.json'))
            grounds=[config['ground']] if 'ground' in config else list(manifest['grounds'])
            if requested_dark is not None:grounds=[g for g in grounds if manifest['grounds'][g]['dark']==requested_dark]
            selected=None;problem=None
            for ground in grounds:
                attempt=dict(config)
                if ground!='light':attempt['ground']=ground
                try:load_style(attempt,source.parent);selected=attempt;break
                except ValueError as exc:problem=exc
            if selected is None:raise ValueError('该方向无法满足已给定的品牌/对比约束: '+language+' '+str(problem))
            config=selected
            if args.directions and not args.palette_variants and len(proposals) > 1:
                draft = dict(raw, style=config)
                draft.pop('approved_sample', None)
                _, _, _, scenes, _ = prepare(source, page, value=draft)
                layout = composition(scenes[0])
                match = next((name for name, previous in accepted_layouts
                              if similar_composition(layout, previous)), None)
                if match is not None:
                    print(f"略过「{proposal['name']}」：本页主体构图与「{match}」近似。")
                    continue
                accepted_layouts.append((proposal['name'], layout))
            i = len(index)
            folder = out / chr(65+i)
            folder.mkdir(exist_ok=True)
            md=folder/'style.md'
            text='# '+proposal['name']+'\n\n'+proposal['summary']+'\n\n适配依据：'+proposal['reason']+'\n\n用途：视觉候选参数；生成不代表确认，当前实际选择以原 content.json 中的视觉确认记录为准。\n\n```easy-ppt-style\n'+json.dumps(config,ensure_ascii=False,indent=2)+'\n```\n'
            if md.exists() and md.read_text(encoding='utf-8')!=text:raise ValueError('保留已有候选，请改用新的输出目录')
            md.write_text(text,encoding='utf-8')
            value=paths(copy.deepcopy(raw));value['outline']=str((source.parent/raw['outline']).resolve());value['style']='style.md';value.pop('approved_sample',None)
            value['style_selection']={'status':'pending'}
            content=folder/'content.json';write_json(content,value)
            run('build_deck.py',content,'--pages',page,'--output',folder/'sample.pptx','--lock-sample',folder/'sample.lock.json')
            run('render_pptx_preview.py',folder/'sample.pptx','--output-dir',folder/'preview')
            candidates.append({'name':proposal['name'],'image':str(folder/'preview/page-1.png'),'render_kind':'pptx-render',
                               'summary':proposal['summary'],'differences':proposal['reason'],
                               'recommended':proposal.get('recommended') is True})
            index.append({'option':chr(65+i),'name':proposal['name'],'summary':proposal['summary'],'reason':proposal['reason'],
                          'language':language,'page':page,'style':str(md),'sample':str(folder/'sample.pptx'),'lock':str(folder/'sample.lock.json')})
        manifest={'page':page,'approved_content':'\n'.join(v for k,v in units.items() if k.startswith(page+'.')),'candidates':candidates}
        write_json(out/'candidates.json',manifest)
        run('render_style_gallery.py','--candidates',out/'candidates.json','--output',out/'风格候选.html')
        write_json(out/'sample-index.json',{'content_sha256':digest(source.read_bytes()),
                    'content_basis_sha256':content_basis(raw,source.parent),'options':index,
                    'selection':{'status':'pending','scope':'visual-style'},
                    'reply_prompt':'请在对话中回复 '+ ' / '.join(r['option']+' · '+r['name'] for r in index)+'；也可组合、修改，或上传模板/图片/文字偏好。'})
        print('实际风格样板：'+str(out/'风格候选.png')+'\n选项记录：'+str(out/'sample-index.json')+'\n请展示样板及本稿适配理由，等待用户选择。生成成功不代表风格已确认。')
        return 0
    except (ValueError,KeyError,TypeError,OSError) as e:print('ERROR: '+str(e),file=sys.stderr);return 2


if __name__=='__main__':sys.exit(main())

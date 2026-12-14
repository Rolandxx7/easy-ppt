#!/usr/bin/env python3
"""Create real, editable candidate samples from one semantic content page."""
import argparse
import copy
import json
import os
import re
import sys
from pathlib import Path
from build_deck import prepare
from easy_ppt.process import run_tool
from easy_ppt.contract import read_json,write_json,source_units,digest
from easy_ppt.design_style import LANGUAGES,LIBRARY,load_style
from easy_ppt.style_selection import content_basis
from easy_ppt.page_design import require_designs
from easy_ppt.document import read_input,style_config,render_document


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


def publish(out, source, index, manifest, backend):
    current = read_input(source)
    if index['content_basis_sha256'] != content_basis(current, source.parent):
        raise ValueError('文稿已变化，请在新目录制作样板')
    env = os.environ.copy()
    if backend:
        env['EASY_PPT_HOST_RENDERER'] = backend
    waiting = False
    renderers = []
    for option in index['options']:
        deck = Path(option['sample'])
        if digest(deck.read_bytes()) != option['sample_sha256']:
            raise ValueError('候选 PPTX 已变化，请重新制作样板')
        preview = deck.parent/'preview'
        result = run_tool([sys.executable, str(Path(__file__).with_name('render_pptx_preview.py')),
                           str(deck), '--output-dir', str(preview)], text=True, env=env)
        if result.returncode == 3 and backend:
            print(result.stdout.strip())
            waiting = True
            continue
        if result.returncode:
            raise ValueError(result.stdout + result.stderr)
        receipt = read_json(preview/'render-context.json')
        if receipt['pptx_sha256'] != option['sample_sha256'] or receipt['pages'] != [1]:
            raise ValueError('候选实际渲染来源不匹配')
        option['preview_renderer'] = receipt['renderer']
        if backend:
            option['preview_pixels'] = receipt['pixels']['1']
        renderers.append(receipt['renderer'])
    if waiting:
        print(f'取回各任务所列页图后执行 make_style_samples.py --finish-host "{out}"')
        return 3
    if any(renderer != renderers[0] for renderer in renderers):
        raise ValueError('候选需在相同渲染和字体环境中制作')
    write_json(out/'candidates.json', manifest)
    result = run_tool([sys.executable, str(Path(__file__).with_name('render_style_gallery.py')),
                       '--candidates', str(out/'candidates.json'), '--output', str(out/'风格候选.html')], text=True)
    if result.returncode:
        raise ValueError(result.stdout + result.stderr)
    write_json(out/'sample-index.json', index)
    print('实际风格样板：'+str(out/'风格候选.png')+'\n选项记录：'+str(out/'sample-index.json'))
    return 0


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ['--finish-host']:
        resume = argparse.ArgumentParser(description='接收宿主实际页图并发布候选')
        resume.add_argument('--finish-host', required=True, type=Path)
        out = resume.parse_args(argv).finish_host.resolve()
        try:
            job = read_json(out/'host-samples.json')
            if not job['host']:
                raise ValueError('缺少已选宿主渲染器')
            return publish(out, Path(job['source']), job['index'], job['manifest'], job['host'])
        except (ValueError, KeyError, OSError) as exc:
            print('ERROR:', exc, file=sys.stderr)
            return 2
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('content');p.add_argument('--page')
    group=p.add_mutually_exclusive_group(required=True)
    group.add_argument('--directions',help='本稿视觉方案 JSON：名称、特点、适配理由与执行 style')
    group.add_argument('--languages',nargs='+',choices=list(LANGUAGES),help='明确指定内置方向时使用；不是默认推荐菜单')
    p.add_argument('--palette-variants', action='store_true', help='仅在用户明确比较同版配色时保留相同构图')
    p.add_argument('--output-dir',required=True)
    args=p.parse_args(argv)
    try:
        source=Path(args.content).resolve();raw=read_input(source)
        if raw.get('version')!=3:raise ValueError('自动样板需要 version:3 内容输入；旧格式仍可用 build_deck.py --pages')
        out=Path(args.output_dir).resolve();out.mkdir(parents=True,exist_ok=True)
        host = os.environ.get('EASY_PPT_HOST_RENDERER', '').strip()
        if (out/'host-samples.json').exists() or (host and (out/'sample-index.json').exists()):
            raise ValueError('请用 --finish-host 接收已有任务，或为新一轮选择新目录')
        if args.languages and len(args.languages)!=len(set(args.languages)):raise ValueError('候选语言不能重复')
        units=source_units(source.parent/raw['outline'])
        page=('P'+args.page.lstrip('P')) if args.page else None
        if page is None:
            rank={'points':0,'steps':1,'pairs':2,'metrics':3,'chart':4,'claim':5,'cover':9}
            candidates=[(min((rank.get(k,7) for k in v if k!='id'),default=7),i,v['id']) for i,v in enumerate(raw['pages'])]
            page=min(candidates)[2]
        if page not in {v['id'] for v in raw['pages']}:raise ValueError('未知样板页: '+page)
        if not args.directions:require_designs(raw,[page])
        style=style_config(raw.get('style',{'language':'editorial'}),source.parent)
        load_style(style,source.parent)
        if args.directions:
            proposals=directions(read_json(args.directions))
        else:
            proposals=[{'name':LANGUAGES[language][2].split('：')[0],
                        'summary':LANGUAGES[language][2],
                        'reason':'按已明确指定的方向制作；适配说明由智能体结合本稿补充。',
                        'style':{'language':language,'density':style.get('density','comfortable'),
                                 **{k:copy.deepcopy(style[k]) for k in ('overrides','page_defaults','roles') if k in style}}}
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
            candidate=copy.deepcopy(raw)
            target=next(p for p in candidate['pages'] if p['id']==page)
            if 'design' in proposal:target['design']=copy.deepcopy(proposal['design'])
            for key in ('role','page_style'):
                if key in proposal:target[key]=copy.deepcopy(proposal[key])
            if 'canvas' in proposal:
                if 'canvas' not in target:raise ValueError('canvas candidate needs an authored canvas page')
                target['canvas']=copy.deepcopy(proposal['canvas'])
            if 'regions' in proposal:
                if 'compose' not in target:raise ValueError('regions 候选只用于 compose 页面')
                target['compose']['regions']=copy.deepcopy(proposal['regions'])
            require_designs(candidate,[page])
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
                draft = dict(candidate, style=config)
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
            introduction='# '+proposal['name']+'\n\n'+proposal['summary']+'\n\n适配依据：'+proposal['reason']+'\n\n用途：视觉候选参数；生成不代表确认，实际选择以原设计输入中的视觉确认记录为准。'
            value=paths(copy.deepcopy(candidate));value['outline']=str((source.parent/raw['outline']).resolve());value.pop('approved_sample',None)
            value['style_selection']={'status':'pending'}
            if source.suffix.lower() in ('.md','.markdown'):
                value['style']=config;content=md
                text=render_document(value,folder,introduction)
                if md.exists() and md.read_text(encoding='utf-8')!=text:raise ValueError('保留已有候选，请改用新的输出目录')
                md.write_text(text,encoding='utf-8')
            else:
                text=introduction+'\n\n```easy-ppt-style\n'+json.dumps(config,ensure_ascii=False,indent=2)+'\n```\n'
                if md.exists() and md.read_text(encoding='utf-8')!=text:raise ValueError('保留已有候选，请改用新的输出目录')
                md.write_text(text,encoding='utf-8')
                value['style']='style.md';content=folder/'content.json';write_json(content,value)
            run('build_deck.py',content,'--pages',page,'--output',folder/'sample.pptx','--lock-sample',folder/'sample.lock.json')
            candidates.append({'name':proposal['name'],'image':str(folder/'preview/page-1.png'),'render_kind':'pptx-render',
                               'summary':proposal['summary'],'differences':proposal['reason'],
                               'recommended':proposal.get('recommended') is True})
            index.append({'option':chr(65+i),'name':proposal['name'],'summary':proposal['summary'],'reason':proposal['reason'],
                          'design':copy.deepcopy(target['design']),
                          **{k:copy.deepcopy(target[k]) for k in ('role','page_style') if k in target},
                          **({'regions':copy.deepcopy(target['compose']['regions'])} if 'compose' in target else {}),
                          **({'canvas':copy.deepcopy(target['canvas'])} if 'canvas' in target else {}),
                          'sample_sha256':digest((folder/'sample.pptx').read_bytes()),'language':language,'page':page,'style':str(md),'sample':str(folder/'sample.pptx'),'lock':str(folder/'sample.lock.json')})
        manifest={'page':page,'approved_content':'\n'.join(v for k,v in units.items() if k.startswith(page+'.')),'candidates':candidates}
        round_index = {'content_sha256':digest(source.read_bytes()),
                       'content_basis_sha256':content_basis(raw,source.parent),'options':index,
                       'selection':{'status':'pending','scope':'visual-style'},
                       'reply_prompt':'请在对话中回复 '+ ' / '.join(r['option']+' · '+r['name'] for r in index)+'；也可组合、修改，或上传模板/图片/文字偏好。'}
        if host:
            write_json(out/'host-samples.json', {'source':str(source), 'index':round_index, 'manifest':manifest, 'host':host})
        return publish(out, source, round_index, manifest, host)
    except (ValueError,KeyError,TypeError,OSError) as e:print('ERROR: '+str(e),file=sys.stderr);return 2


if __name__=='__main__':sys.exit(main())

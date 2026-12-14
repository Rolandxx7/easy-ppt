#!/usr/bin/env python3
"""Record an actual visual choice/delegation; never infer approval from generation.

Called by the agent after receiving the reply, not a command for the user to run.
"""
import argparse
import copy
import os
from pathlib import Path
import sys
from easy_ppt.contract import digest, read_json, write_json
from easy_ppt.style_selection import validate_selection, validate_lock, content_basis
from easy_ppt.themes import runtime_hash
from easy_ppt.document import read_input,write_input


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('content')
    group = p.add_mutually_exclusive_group(required=True)
    group.add_argument('--text', action='store_true', help='record the selected global text proposal using the current style; no sample or page design required')
    group.add_argument('--index', help='sample-index.json for the current shown options')
    group.add_argument('--style', help='explicit style.md for a reference sample or delegated choice')
    p.add_argument('--name', help='selected global proposal name; required with --text')
    p.add_argument('--description', help='actual selected deck-wide visual description; required with --text')
    p.add_argument('--option', help='actual chosen letter from the displayed index')
    p.add_argument('--sample', help='sample lock for a custom reference-based direction')
    p.add_argument('--preview-context', help='render-context.json for a custom reference sample')
    p.add_argument('--delegate', action='store_true', help='only for explicit visual decision delegation')
    p.add_argument('--evidence', required=True, help='actual visual-stage reply/delegation with enough context')
    args = p.parse_args(argv)
    try:
        path = Path(args.content).resolve()
        raw = read_input(path)
        if raw.get('version') != 3:
            raise ValueError('该确认入口用于 version:3 内容输入')
        if not args.evidence.strip():
            raise ValueError('必须记录实际视觉选择或视觉代选授权，不能预填确认')
        value = copy.deepcopy(raw)
        def relative(file): return os.path.relpath(Path(file).resolve(), path.parent)
        name = None
        renderer = None
        preview_page = None
        if (args.name is not None or args.description is not None) and not args.text:
            raise ValueError('--name/--description 与 --text 配合使用')
        if args.preview_context and (args.index or not args.sample):
            raise ValueError('--preview-context 与自定义 --sample 配合使用')
        if args.text:
            if args.option or args.sample or args.preview_context:
                raise ValueError('--text 只确认全局文字方案，不接受字母索引、样板或预览绑定')
            if any(not isinstance(v,str) or not v.strip() for v in (args.name,args.description)):
                raise ValueError('--text 需要 --name 和 --description，不能只确认一个默认主题名')
            name=args.name.strip()
            value.setdefault('style',{'language':'editorial'})
            value.pop('approved_sample',None)
        elif args.index:
            if not args.option or args.sample:
                raise ValueError('--index 需要实际 --option，不与 --sample 同用')
            index_path = Path(args.index).resolve()
            index = read_json(index_path)
            matches_content = (index['content_basis_sha256'] == content_basis(raw, path.parent)
                               if 'content_basis_sha256' in index else
                               index.get('content_sha256') == digest(path.read_bytes()))
            if not matches_content:
                raise ValueError('候选与当前内容输入不匹配；不能使用旧轮次的字母选择')
            matches = [row for row in index['options'] if row['option'] == args.option.upper()]
            if len(matches) != 1:
                raise ValueError('所选字母不存在或不唯一')
            selected = matches[0]
            if 'design' in selected:
                target=next((p for p in value['pages'] if p['id']==selected['page']),None)
                if target is None:raise ValueError('选定样板的页面不存在')
                # The index selects only an executable design; content fields
                # remain bound by content_basis and the sample scene lock.
                target['design']=copy.deepcopy(selected['design'])
                for key in ('role','page_style'):
                    if key in selected:target[key]=copy.deepcopy(selected[key])
                    else:target.pop(key,None)
                if 'canvas' in selected:
                    if 'canvas' not in target:raise ValueError('authored candidate does not match this page')
                    target['canvas']=copy.deepcopy(selected['canvas'])
                if 'regions' in selected:
                    if 'compose' not in target:raise ValueError('所选区域候选与当前页面类型不符')
                    target['compose']['regions']=copy.deepcopy(selected['regions'])
            value['style'] = relative(index_path.parent / selected['style'])
            value['approved_sample'] = relative(index_path.parent / selected['lock'])
            if 'preview_renderer' in selected:
                sample = index_path.parent / selected['sample']
                receipt = read_json(sample.parent/'preview'/'render-context.json')
                if (receipt['renderer'] != selected['preview_renderer'] or receipt['pages'] != [1]
                        or receipt['pptx_sha256'] != selected['sample_sha256']
                        or digest(sample.read_bytes()) != receipt['pptx_sha256']):
                    raise ValueError('样板与已展示的渲染记录不匹配')
                renderer = receipt['renderer']
                if renderer['backend'] == 'host':
                    preview_page = {'number':int(selected['page'][1:]), 'pixels':receipt['pixels']['1']}
                    if preview_page['pixels'] != selected.get('preview_pixels'):
                        raise ValueError('宿主页图已变化，请重新展示候选')
            name = selected.get('name', args.option.upper())
        else:
            if args.option:
                raise ValueError('--option 必须与 --index 同用')
            value['style'] = relative(args.style)
            if args.sample:
                value['approved_sample'] = relative(args.sample)
            elif args.delegate:
                value.pop('approved_sample', None)
            else:
                raise ValueError('自定义方向须提供实际 --sample；只有明确视觉代选授权可免样板确认')
        # Compile only the sample at confirmation time; unfinished assets on other
        # pages must not force full generation before the visual choice is recorded.
        from build_deck import prepare
        from easy_ppt.design_style import load_style
        theme = load_style(value['style'], path.parent)
        lock_path = path.parent / value['approved_sample'] if value.get('approved_sample') else None
        if lock_path:
            lock = read_json(lock_path)
            # prepare needs the prospective style but must not overwrite the source
            # before all checks pass. Its optional input is never a delivery bypass.
            spec, _, _, scenes, _ = prepare(path, lock['page'], value=value)
            validate_lock(spec, theme, scenes, path.parent, runtime_hash())
            if args.sample:
                receipt_path = Path(args.preview_context) if args.preview_context else lock_path.parent/'preview'/'render-context.json'
                if args.preview_context or receipt_path.exists():
                    receipt = read_json(receipt_path)
                    sample = Path(receipt['pptx'])
                    contract = read_json(sample.with_suffix('.contract.json'))
                    if (receipt['pages'] != [1] or receipt['pptx_sha256'] != digest(sample.read_bytes())
                            or [s['sha256'] for s in contract['scenes']] != [lock['scene_sha256']]):
                        raise ValueError('自定义预览记录与样板锁不匹配')
                    renderer = receipt['renderer']
                    if renderer['backend'] == 'host':
                        preview_page = {'number':int(lock['page'][1:]), 'pixels':receipt['pixels']['1']}

        choice = {'status': 'confirmed', 'scope': 'visual-style',
                  'method': 'delegated' if args.delegate else 'text-choice' if args.text else 'user-choice' if args.index else 'user-reference',
                  'evidence': args.evidence.strip(), 'theme_sha256': digest(theme)}
        if args.text: choice['description']=args.description.strip()
        if renderer: choice['preview_renderer'] = renderer
        if preview_page: choice['preview_page'] = preview_page
        if name: choice['name'] = name
        if args.index:
            choice.update(option=args.option.upper(), index_sha256=digest(index_path.read_bytes()))
        if lock_path: choice['sample_lock_sha256'] = digest(lock_path.read_bytes())
        value['style_selection'] = choice
        validate_selection(value, theme, path.parent)
        write_input(path, value)
        print('已记录整套 PPT 的全局风格选择；逐页设计由模型完成。记录不能代替模型核对真实用户回复。')
        return 0
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print('ERROR:', exc, file=sys.stderr)
        return 2


if __name__ == '__main__': sys.exit(main())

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


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('content')
    group = p.add_mutually_exclusive_group(required=True)
    group.add_argument('--index', help='sample-index.json for the current shown options')
    group.add_argument('--style', help='explicit style.md for a reference sample or delegated choice')
    p.add_argument('--option', help='actual chosen letter from the displayed index')
    p.add_argument('--sample', help='sample lock for a custom reference-based direction')
    p.add_argument('--delegate', action='store_true', help='only for explicit visual decision delegation')
    p.add_argument('--evidence', required=True, help='actual visual-stage reply/delegation with enough context')
    args = p.parse_args(argv)
    try:
        path = Path(args.content).resolve()
        raw = read_json(path)
        if raw.get('version') != 3:
            raise ValueError('该确认入口用于 version:3 内容输入')
        if not args.evidence.strip():
            raise ValueError('必须记录实际视觉选择或视觉代选授权，不能预填确认')
        value = copy.deepcopy(raw)
        def relative(file): return os.path.relpath(Path(file).resolve(), path.parent)
        name = None
        if args.index:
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
            value['style'] = relative(index_path.parent / selected['style'])
            value['approved_sample'] = relative(index_path.parent / selected['lock'])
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
        choice = {'status': 'confirmed', 'scope': 'visual-style',
                  'method': 'delegated' if args.delegate else 'user-choice' if args.index else 'user-reference',
                  'evidence': args.evidence.strip(), 'theme_sha256': digest(theme)}
        if name: choice['name'] = name
        if args.index:
            choice.update(option=args.option.upper(), index_sha256=digest(index_path.read_bytes()))
        if lock_path: choice['sample_lock_sha256'] = digest(lock_path.read_bytes())
        value['style_selection'] = choice
        validate_selection(value, theme, path.parent)
        write_json(path, value)
        print('已记录实际视觉选择；可生成全稿。记录不能代替模型核对真实用户回复。')
        return 0
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print('ERROR:', exc, file=sys.stderr)
        return 2


if __name__ == '__main__': sys.exit(main())

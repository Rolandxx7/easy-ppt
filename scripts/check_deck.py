#!/usr/bin/env python3
"""Verify a native deck against freshly compiled input and its frozen contract."""
import argparse
import sys
from pathlib import Path
from build_deck import prepare
from easy_ppt.contract import digest, read_json, write_json
from easy_ppt.themes import runtime_hash
from easy_ppt.qa import inspect_pptx
from easy_ppt.style_selection import validate_selection
from easy_ppt.page_design import require_designs,inspect_design
from easy_ppt.contract import source_units


def check(pptx,deck=None,contract_path=None,require_full=False):
    pptx=Path(pptx).resolve()
    contract_path=Path(contract_path) if contract_path else pptx.with_suffix('.contract.json')
    c=read_json(contract_path)
    source=Path(deck).resolve() if deck else Path(c['deck'])
    spec,outline,theme,scenes,warnings=prepare(source,','.join(s['id'] for s in c['scenes']))
    errors=[]
    raw=read_json(source)
    if require_full and raw.get('version')==3:
        if c.get('purpose')!='delivery':errors.append('样板预览不能作为正式交付；须在风格确认后生成成品')
        try:validate_selection(raw,theme,source.parent)
        except ValueError as exc:errors.append(str(exc))
        try:require_designs(raw)
        except ValueError as exc:errors.append(str(exc))
        if c.get('style_selection')!=raw.get('style_selection'):errors.append('成品未绑定当前视觉确认记录')
    if require_full and [s['id'] for s in c['scenes']]!=[p['id'] for p in spec['pages']]:errors.append('交付检查要求覆盖全部页面，当前只是样板或部分页')
    if c['version']!=2: errors.append('contract 版本错误')
    if digest(source.read_bytes())!=c['deck_sha256']: errors.append('deck.json 已变化，须重新生成')
    if c.get('input_snapshot') is not None and c['input_snapshot']!=raw:errors.append('当前输入与生成时快照不同')
    if digest(outline.read_bytes())!=c['outline_sha256']: errors.append('文稿已变化，须重新生成')
    if runtime_hash()!=c['runtime_sha256']: errors.append('生成运行时已变化，须重新生成')
    fresh={s['id']:s for s in scenes}
    chosen=[]
    for scene in c['scenes']:
        if fresh.get(scene['id'])!=scene: errors.append(scene['id']+': 冻结场景与独立编译结果不同')
        elif scene['id'] in fresh: chosen.append(fresh[scene['id']])
    if len({s['id'] for s in c['scenes']})!=len(c['scenes']) or not chosen: errors.append('contract 场景缺失或重复')
    if theme!=c['theme']: errors.append('主题与冻结场景不同')
    if spec.get('approved_sample'):
        lock=read_json(source.parent/spec['approved_sample'])
        scene=fresh.get(lock['page'])
        if not scene or scene['sha256']!=lock['scene_sha256'] or digest(theme)!=lock['theme_sha256'] or runtime_hash()!=lock['runtime_sha256']:
            errors.append('选定样板锁与当前实现不同')
    errors+=inspect_pptx(pptx,chosen,theme)
    # Use the source design, not the compiler's scene/geometry, as the request.
    design_report=inspect_design(pptx,spec,[s['id'] for s in c['scenes']],source_units(outline))
    errors+=design_report['errors']
    return {'ok':not errors,'errors':sorted(set(errors)),'pages':len(chosen),'warnings':warnings,'purpose':c.get('purpose','legacy'),
            'design_check':design_report,'acceptance_scope':'native objects and declared design structure; aesthetic acceptance is pending',
            'visual_review':'required: semantic correctness, visual balance, clipping and confirmed sample need actual rendered inspection'}


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('pptx'); p.add_argument('--deck'); p.add_argument('--contract'); p.add_argument('--report'); p.add_argument('--require-full',action='store_true')
    args=p.parse_args(argv)
    try:
        report=check(args.pptx,args.deck,args.contract,args.require_full)
        if args.report: write_json(args.report,report)
        print(('PASS' if report['ok'] else 'FAIL')+': native objects; page design='+report['design_check']['status']+'; aesthetic review pending')
        if report['design_check']['missing_pages']:print('DESIGN PENDING: '+', '.join(report['design_check']['missing_pages']))
        for error in report['errors']: print('ERROR: '+error)
        return 0 if report['ok'] else 2
    except (OSError,ValueError,KeyError,TypeError,AttributeError) as exc:
        print('ERROR: '+str(exc),file=sys.stderr); return 2


if __name__=='__main__': sys.exit(main())

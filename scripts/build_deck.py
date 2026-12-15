#!/usr/bin/env python3
"""Compile one deck.json into native PPTX and a pre-generation contract.

See references/native-runtime.md. No per-task Python or HTML is needed.
"""
import argparse
import sys
from pathlib import Path
from easy_ppt.contract import digest, read_json, source_units, write_json
from easy_ppt.themes import load_theme, runtime_hash
from easy_ppt.layout import compile_deck
from easy_ppt.backend import build
from easy_ppt.qa import inspect_pptx
from easy_ppt.style_selection import validate_selection, validate_lock
from easy_ppt.page_design import require_designs,inspect_design
from easy_ppt.document import read_input


def discipline_gate(scenes, raw, strict=True, units=None, outline_text=None):
    """Structural gate before writing. On by default; ``--no-strict`` turns it off."""
    if not strict:
        return []
    from easy_ppt.visual_discipline import gate_errors,normalize_motif
    motif = normalize_motif((raw.get('style') or {}).get('motif')) if isinstance(raw.get('style'), dict) else None
    return gate_errors(scenes, motif, units, outline_text)


def prepare(path, selection=None, value=None):
    path=Path(path).resolve(); spec=read_input(path) if value is None else value
    outline=(path.parent/spec['outline']).resolve()
    units=source_units(outline)
    if spec.get('version')==3:
        from easy_ppt.planning import resolve_content
        from easy_ppt.design_style import load_style
        theme=load_style(spec.get('style',{'language':'editorial'}),path.parent)
        selected_ids={('P'+s.strip().lstrip('P')) for s in selection.split(',')} if selection else None
        spec=resolve_content(spec,units,selected_ids=selected_ids)
    else:theme=load_theme(spec.get('theme','journal'))
    from easy_ppt.page_style import resolve_page_style
    spec['base_dir']=str(path.parent)
    for page in spec['pages']:
        page['_page_style']=resolve_page_style(theme,page)
        page['_base_dir']=str(path.parent)
        if page.get('composition')=='auto-canvas':
            from easy_ppt.page_style import body_area
            pid=page['id']
            page['_canvas_area']=(0,0,1280,720) if page['canvas']['frame']=='page' else body_area(page['_page_style'],page.get('title',units.get(pid+'.title','')),page.get('lead',units.get(pid+'.lead','')))
        if page.get('composition')=='auto-compose':
            from easy_ppt.page_style import body_area
            pid=page['id']
            page['_body_area']=body_area(page['_page_style'],page.get('title',units.get(pid+'.title','')),page.get('lead',units.get(pid+'.lead','')))
    scenes,warnings=compile_deck(spec,theme,units,path.parent,selection)
    return spec,outline,theme,scenes,warnings


def selected_pages(value,scenes):
    if not value: return scenes
    ids=[('P'+s.strip().lstrip('P')) for s in value.split(',')]
    if len(ids)!=len(set(ids)) or not set(ids)<={s['id'] for s in scenes}: raise ValueError('无效或重复的 --pages')
    return [s for s in scenes if s['id'] in ids]


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('deck',nargs='?'); p.add_argument('--output'); p.add_argument('--pages')
    p.add_argument('--source-units',metavar='OUTLINE'); p.add_argument('--list-themes',action='store_true')
    p.add_argument('--lock-sample',help='save a lock for the single selected native sample')
    p.add_argument('--preflight',action='store_true',help='check complete source and compile scenes without writing PPTX')
    p.add_argument('--strict',action=argparse.BooleanOptionalAction,default=True,
                   help='enforce visual discipline (carrier/motif/anchor/images) as blocking before writing; on by default, --no-strict opts out')
    args=p.parse_args(argv)
    try:
        if args.list_themes:
            for name in ('journal','drafting','poster'):
                print(name+': '+load_theme(name)['name'])
            return 0
        if args.source_units:
            import json
            print(json.dumps(source_units(args.source_units),ensure_ascii=False,indent=2)); return 0
        if not args.deck: p.error('需要 style.md（兼容 content.json / deck.json）')
        deck=Path(args.deck).resolve()
        spec,outline,theme,scenes,warnings=prepare(deck,args.pages)
        runtime=runtime_hash()
        validate_lock(spec,theme,scenes,deck.parent,runtime)
        chosen=selected_pages(args.pages,scenes)
        raw=read_input(deck)
        # Visual discipline gate runs before any file is written, and is the default.
        # A one-page candidate preview is exempt so authoring a single sample is
        # possible; that exemption is recorded, and a delivery check rejects such a file.
        preview=bool(args.pages and len(chosen)==1)
        state='off' if not args.strict else 'preview' if preview else 'enforced'
        gate=discipline_gate(chosen,raw,args.strict,source_units(outline),outline.read_text(encoding='utf-8-sig'))
        if gate and state=='enforced':
            raise ValueError('视觉纪律未通过：\n'+'\n'.join(gate))
        if gate and state=='preview':
            for item in gate: print('REVIEW (试制页豁免，成品须通过): '+item)
        if raw.get('version')==3 and not args.preflight:
            if args.pages and len(chosen)==1:
                pass  # A single-page candidate remains a preview, even for a one-page deck.
            else:
                validate_selection(raw,theme,deck.parent)
                require_designs(raw)
        if args.lock_sample and (len(chosen)!=1 or args.preflight): raise ValueError('--lock-sample 需要恰好一页实际生成的样板')
        lock_value=None
        if args.lock_sample:
            lock_value={'version':2,'page':chosen[0]['id'],'scene_sha256':chosen[0]['sha256'],'theme_sha256':digest(theme),'runtime_sha256':runtime}
            lock_path=Path(args.lock_sample)
            if lock_path.exists() and read_json(lock_path)!=lock_value:
                raise ValueError('已有不同的样板锁；请使用新文件保留原基准')
        if args.preflight:
            print('Preflight: %d pages; %s'%(len(scenes),'; '.join(warnings) or 'no structural warnings')); return 0
        if not args.output: p.error('需要 --output')
        output=Path(args.output).resolve(); output.parent.mkdir(parents=True,exist_ok=True)
        contract_path=output.with_suffix('.contract.json')
        old=read_json(contract_path) if contract_path.exists() else {}
        previous={s['id']:s['sha256'] for s in old.get('scenes',[])}
        contract={'version':2,'deck':str(deck),'deck_sha256':digest(deck.read_bytes()),'outline':str(outline),
                  'input_snapshot':raw,'page_design_version':1,
                  'purpose':'sample' if args.pages else 'delivery','discipline':state,
                  'style_selection':raw.get('style_selection'),
                  'outline_sha256':digest(outline.read_bytes()),'runtime_sha256':runtime,'theme':theme,'scenes':chosen,
                  'changed_pages':[s['id'] for s in chosen if previous.get(s['id'])!=s['sha256'] or old.get('runtime_sha256')!=runtime],
                  'warnings':warnings,'visual_review':'pending; inspect rendered pages/contact sheet, source meaning and sample fidelity'}
        # Expected scene is saved BEFORE creation, never derived from the final PPTX.
        write_json(contract_path,contract)
        build(chosen,theme,output,state)
        errors=inspect_pptx(output,chosen,theme)
        design_report=inspect_design(output,spec,[s['id'] for s in chosen],source_units(outline))
        errors+=design_report['errors']
        if errors: raise ValueError('\n'.join(errors))
        if lock_value: write_json(Path(args.lock_sample),lock_value)
        print('Built %d editable pages: %s\nContract: %s\nChanged: %s'%(len(chosen),output,contract_path,', '.join(contract['changed_pages']) or 'none'))
        for warning in warnings: print('REVIEW: '+warning)
        if design_report['missing_pages']:print('DESIGN PENDING: '+', '.join(design_report['missing_pages'])+'；这是试制页，不能作为设计已完成的交付')
        return 0
    except (ValueError,KeyError,TypeError,OSError) as exc:
        print('ERROR: '+str(exc),file=sys.stderr); return 2


if __name__=='__main__': sys.exit(main())

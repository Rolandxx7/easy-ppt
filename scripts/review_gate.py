#!/usr/bin/env python3
"""External review controller: seal requirements/runtime, sandbox production, archive review.

Run the controller outside the producing agent. The OS boundary covers commands
launched by `produce`, not arbitrary sibling processes running as the host user.
"""
import argparse
import json
from pathlib import Path
import secrets
import shutil
import subprocess
import sys
import uuid
from easy_ppt.contract import digest,read_json
from easy_ppt.document import read_input,style_config
from easy_ppt.isolation import run_isolated

ROOT=Path(__file__).resolve().parents[1]
DIMENSIONS=('hierarchy','diagram_explanation','readability','space','rhythm')


def exclusive_json(path,value):
    with Path(path).open('x',encoding='utf-8') as f:json.dump(value,f,ensure_ascii=False,indent=2);f.write('\n')


def tree_hash(root):
    root=Path(root);out={}
    for p in sorted(root.rglob('*')):
        if p.is_symlink():raise ValueError('验收目录不接受符号链接：'+str(p))
        if p.is_file():out[p.relative_to(root).as_posix()]=digest(p.read_bytes())
    return out


def freeze(root):
    for p in Path(root).rglob('*'):
        if p.is_file():p.chmod(0o444)
    for p in sorted(Path(root).rglob('*'),reverse=True):
        if p.is_dir():p.chmod(0o555)
    Path(root).chmod(0o555)


def confined(root,path):
    if Path(path).is_absolute():raise ValueError('隔离输入须使用项目内相对路径：'+str(path))
    p=(Path(root)/path).resolve();root=Path(root).resolve()
    if root not in p.parents:raise ValueError('文件必须位于提交项目内：'+str(path))
    return p


def checked_input(project,source):
    project=Path(project).resolve()
    if Path(source).parent!=Path('.'):raise ValueError('source 须为项目根目录下的 style.md/content.json')
    p=confined(project,source);raw=read_input(p)
    if isinstance(raw.get('style'),str):confined(project,raw['style'])
    config=style_config(raw.get('style',{}),project)
    def check(value):
        if isinstance(value,dict):
            for key,v in value.items():
                if key in ('outline','approved_sample','image','path') and isinstance(v,str):confined(project,v)
                else:check(v)
        elif isinstance(value,list):
            for v in value:check(v)
    check(raw);check(config)
    return raw


def check_seal(store):
    store=Path(store).resolve();seal=read_json(store/'seal.json')
    if tree_hash(store/'runtime')!=seal['runtime_files']:raise ValueError('冻结验收器已变化，不能沿用基线')
    for name,sha in seal['input_files'].items():
        if digest((store/name).read_bytes())!=sha:raise ValueError('冻结基线已变化：'+name)
    return seal


def seal_review(store,outline,requirements,reference=None):
    store=Path(store).resolve()
    if store==ROOT or ROOT in store.parents:raise ValueError('验收控制目录须在制作代码工作区之外')
    required=read_json(requirements)
    if (set(required)-{'version','page_count','required_text','comparison','purpose'} or required.get('version')!=1 or
        type(required.get('page_count')) is not int or required['page_count']<1):raise ValueError('requirements 需要 version:1 与正整数 page_count')
    from easy_ppt.contract import source_units
    ids=list(dict.fromkeys(k.split('.')[0] for k in source_units(outline)))
    if ids!=['P'+str(i) for i in range(1,required['page_count']+1)]:raise ValueError('冻结文稿页数/顺序与要求不同')
    text=required.get('required_text',{})
    if not isinstance(text,dict) or set(text)-set(ids) or any(not isinstance(v,list) or any(not isinstance(s,str) or not s for s in v) for v in text.values()):raise ValueError('required_text 按页面 ID 提供必要文字数组')
    comparison=required.get('comparison')
    if comparison is not None and (not isinstance(comparison,dict) or set(comparison)!={'key_pages'} or not isinstance(comparison['key_pages'],list) or not comparison['key_pages'] or len(set(comparison['key_pages']))!=len(comparison['key_pages']) or any(type(n) is not int or not 1<=n<=required['page_count'] for n in comparison['key_pages'])):raise ValueError('comparison.key_pages 须为有效且不重复的关键页序号')
    if reference:
        from pptx import Presentation
        if len(Presentation(reference).slides)!=required['page_count']:raise ValueError('参考稿须先统一页数和内容条件')
    store.mkdir(parents=True,exist_ok=False)
    runtime=store/'runtime';runtime.mkdir()
    for name in ('scripts','assets','schemas'):
        shutil.copytree(ROOT/name,runtime/name,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    shutil.copy2(outline,store/'original-outline.md');shutil.copy2(requirements,store/'requirements.json')
    inputs=['original-outline.md','requirements.json']
    if reference:shutil.copy2(reference,store/'reference.pptx');inputs.append('reference.pptx')
    seal={'version':1,'runtime_files':tree_hash(runtime),'input_files':{n:digest((store/n).read_bytes()) for n in inputs},'dimensions':list(DIMENSIONS),
          'scope':'OS sandboxed producer and frozen verifier; the external controller and host account are trusted'}
    exclusive_json(store/'seal.json',seal);freeze(runtime)
    for n in inputs+['seal.json']:(store/n).chmod(0o444)
    return seal


def produce(store,project,command,timeout=1800):
    store=Path(store).resolve();project=Path(project).resolve();check_seal(store)
    if not command:raise ValueError('produce 需要 -- 后的制作命令')
    if store==project or store in project.parents or project in store.parents:raise ValueError('制作目录与验收目录必须独立')
    project.mkdir(parents=True,exist_ok=True)
    run=store/'production'/uuid.uuid4().hex;run.mkdir(parents=True)
    try:result=run_isolated(command,[project],hidden=[store],cwd=project,timeout=timeout)
    except (OSError,subprocess.SubprocessError) as exc:
        result=subprocess.CompletedProcess(command,124,'',type(exc).__name__+': '+str(exc))
    (run/'stdout.log').write_text(result.stdout);(run/'stderr.log').write_text(result.stderr)
    exclusive_json(run/'receipt.json',{'exit_code':result.returncode,'command':list(command),'project':str(project),'sandbox':'seatbelt' if sys.platform=='darwin' else 'bubblewrap','seal_sha256':digest((store/'seal.json').read_bytes())});freeze(run)
    return result.returncode,run


def verify(store,project,source,pptx,*,sample=False,render=True,timeout=600):
    store=Path(store).resolve();project=Path(project).resolve();seal=check_seal(store)
    if store==project or store in project.parents or project in store.parents:raise ValueError('提交项目与验收目录必须独立')
    raw=checked_input(project,source);confined(project,pptx)
    run=store/'runs'/uuid.uuid4().hex;run.mkdir(parents=True);submission=run/'submission';work=run/'work';work.mkdir()
    shutil.copytree(project,submission,symlinks=True,ignore=shutil.ignore_patterns('.git','.venv','node_modules','__pycache__'))
    checked_input(submission,source);snapshot=tree_hash(submission)
    # Reject absolute asset/source paths instead of reading mutable producer files.
    def portable(value):
        if isinstance(value,dict):
            for k,v in value.items():
                if k in ('outline','approved_sample','image','path','style') and isinstance(v,str) and Path(v).is_absolute():raise ValueError('隔离提交须使用项目内相对路径：'+k)
                portable(v)
        elif isinstance(value,list):
            for v in value:portable(v)
    portable(raw)
    if isinstance(raw.get('style'),str):portable(style_config(raw['style'],submission))
    runtime=store/'runtime';command=[sys.executable,'-s',str(runtime/'scripts/review_worker.py'),'--store',str(store),'--submission',str(submission),'--source',source,'--pptx',pptx,'--original-base',str(project),'--output',str(work)]
    if sample:command.append('--sample')
    try:
        result=run_isolated(command,[work],cwd=work,timeout=timeout,readable=[store])
        (run/'worker.stdout.log').write_text(result.stdout);(run/'worker.stderr.log').write_text(result.stderr)
        report=read_json(work/'mechanical.json') if (work/'mechanical.json').exists() else {'ok':False,'errors':['隔离验收器无法运行：'+result.stderr]}
        if result.returncode not in (0,2):report['ok']=False;report.setdefault('errors',[]).append('隔离验收器执行失败')
        render_complete=render
        if render:
            for label,deck in [('submission',submission/pptx)]+([('reference',store/'reference.pptx')] if 'reference.pptx' in seal['input_files'] else []):
                out=work/('render-'+label)
                cmd=[sys.executable,'-s',str(runtime/'scripts/render_pptx_preview.py'),str(deck),'--output-dir',str(out),'--contact-sheet']
                rendering=run_isolated(cmd,[work],cwd=work,timeout=timeout,readable=[store])
                (run/(label+'-render.log')).write_text(rendering.stdout+'\n'+rendering.stderr)
                if rendering.returncode:
                    render_complete=False;report['ok']=False;report.setdefault('errors',[]).append('实际 PPTX 渲染失败：'+label)
            if render_complete:
                measured=run_isolated(command+['--render-dir',str(work/'render-submission')],[work],cwd=work,timeout=timeout,readable=[store])
                (run/'render-cues.log').write_text(measured.stdout+'\n'+measured.stderr)
                report['render_cues']='measured' if measured.returncode==0 else 'unavailable: install requirements-review.txt for optional NumPy cues'
            if 'reference.pptx' in seal['input_files'] and (work/'render-reference/render-context.json').exists() and (work/'render-submission/render-context.json').exists():
                a,b=('submission','reference') if secrets.randbits(1) else ('reference','submission')
                for name,label in [('A',a),('B',b)]:
                    dest=run/'comparison'/name;dest.mkdir(parents=True)
                    for png in (work/('render-'+label)).glob('*.png'):shutil.copy2(png,dest/png.name)
                count=read_json(store/'requirements.json')['page_count']
                html=['<!doctype html><meta charset="utf-8"><title>Anonymous A/B review</title><style>body{font-family:system-ui;margin:24px}section{display:grid;grid-template-columns:1fr 1fr;gap:20px;margin:32px 0}img{width:100%}h2{grid-column:1/-1}</style><h1>实际页面 A/B 对照</h1><p>核对固定要求，并按 hierarchy / diagram_explanation / readability / space / rhythm 记录 A、B 或 equal。页面来自本轮 PPTX。</p>']
                for page in range(1,count+1):html.append('<section><h2>第 %d 页</h2><div>A<img src="A/page-%d.png"></div><div>B<img src="B/page-%d.png"></div></section>'%(page,page,page))
                (run/'comparison/index.html').write_text('\n'.join(html),encoding='utf-8')
                shutil.copy2(store/'requirements.json',run/'comparison/requirements.json');shutil.copy2(store/'original-outline.md',run/'comparison/original-outline.md')
                exclusive_json(run/'comparison-map.json',{'A':a,'B':b})
        if tree_hash(submission)!=snapshot:report['ok']=False;report.setdefault('errors',[]).append('验收期间提交快照发生变化')
        check_seal(store)
        report.update(aesthetic_acceptance='pending-user-review',sample=sample,rendered=render_complete,
                      seal_sha256=digest((store/'seal.json').read_bytes()),submission_files=snapshot,source=source,pptx=pptx,
                      logs_scope='all failures and renders retained; this receipt never certifies aesthetic superiority')
    except Exception as exc:report={'ok':False,'errors':[type(exc).__name__+': '+str(exc)],'aesthetic_acceptance':'pending-user-review'}
    exclusive_json(run/'receipt.json',report)
    if seal.get('input_files') and (store/'requirements.json').exists():
        template={'dimensions':{d:'pending' for d in DIMENSIONS},'key_pages':{str(n):'pending' for n in read_json(store/'requirements.json').get('comparison',{}).get('key_pages',[])},'evidence':''}
        exclusive_json(run/'judgement-template.json',template)
    freeze(run);return report,run


def record_judgement(store,run_id,judgement):
    store=Path(store).resolve();check_seal(store)
    if not run_id or Path(run_id).name!=run_id:raise ValueError('run 须为回执目录 ID')
    run=store/'runs'/run_id;receipt=read_json(run/'receipt.json');required=read_json(store/'requirements.json');value=read_json(judgement)
    if set(value)!={'dimensions','key_pages','evidence'} or set(value['dimensions'])!=set(DIMENSIONS):raise ValueError('评估须覆盖五个固定维度')
    keys={str(n) for n in required.get('comparison',{}).get('key_pages',[])}
    if not keys or set(value['key_pages'])!=keys:raise ValueError('评估须覆盖冻结关键页')
    if any(v not in ('A','B','equal') for v in list(value['dimensions'].values())+list(value['key_pages'].values())) or not isinstance(value['evidence'],str) or not value['evidence'].strip():raise ValueError('评估需要实际页证据及 A/B/equal 结论')
    mapping=read_json(run/'comparison-map.json') if (run/'comparison-map.json').is_file() else {}
    def relative(v):return 'equal' if v=='equal' else 'better' if mapping.get(v)=='submission' else 'worse'
    dimensions={k:relative(v) for k,v in value['dimensions'].items()};key_pages={k:relative(v) for k,v in value['key_pages'].items()}
    verdict=bool(receipt['ok'] and not receipt.get('sample') and receipt.get('rendered') and (run/'comparison-map.json').is_file() and
                 'worse' not in dimensions.values() and 'worse' not in key_pages.values() and
                 list(dimensions.values()).count('better')>=3 and any(dimensions[d]=='better' for d in ('hierarchy','diagram_explanation')))
    output=store/'assessments'/(run_id+'-'+uuid.uuid4().hex+'.json');output.parent.mkdir(exist_ok=True)
    exclusive_json(output,{'run':run_id,'receipt_sha256':digest((run/'receipt.json').read_bytes()),'judgement':value,'submission_relative_dimensions':dimensions,'meets_fixed_criteria':verdict,'authority':'external-controller supplied review; human identity is not authenticated by this CLI'});output.chmod(0o444)
    return output


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='action',required=True)
    seal=sub.add_parser('seal');seal.add_argument('--store',required=True);seal.add_argument('--outline',required=True);seal.add_argument('--requirements',required=True);seal.add_argument('--reference')
    production=sub.add_parser('produce');production.add_argument('--store',required=True);production.add_argument('--project',required=True);production.add_argument('command',nargs=argparse.REMAINDER)
    review=sub.add_parser('verify');review.add_argument('--store',required=True);review.add_argument('--project',required=True);review.add_argument('--source',default='style.md');review.add_argument('--pptx',required=True);review.add_argument('--sample',action='store_true');review.add_argument('--no-render',action='store_true')
    record=sub.add_parser('record');record.add_argument('--store',required=True);record.add_argument('--run',required=True);record.add_argument('--judgement',required=True)
    a=p.parse_args(argv)
    try:
        if a.action=='seal':seal_review(a.store,a.outline,a.requirements,a.reference);print('Sealed: '+a.store);return 0
        if a.action=='produce':
            code,path=produce(a.store,a.project,a.command[1:] if a.command[:1]==['--'] else a.command);print(path);return code
        if a.action=='record':print(record_judgement(a.store,a.run,a.judgement));return 0
        report,path=verify(a.store,a.project,a.source,a.pptx,sample=a.sample,render=not a.no_render);print(json.dumps({'ok':report['ok'],'receipt':str(path/'receipt.json'),'aesthetic_acceptance':report['aesthetic_acceptance']},ensure_ascii=False));return 0 if report['ok'] else 2
    except (OSError,ValueError,KeyError,TypeError,subprocess.SubprocessError) as exc:print('ERROR: '+str(exc),file=sys.stderr);return 2
if __name__=='__main__':sys.exit(main())

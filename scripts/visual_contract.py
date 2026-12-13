"""Enforce explicit graphic plans and inspect their actual editable PPTX objects.

Checks declared structure, not semantic truth or aesthetic quality. A rendered
reading test remains model work; no self-declared `kind=diagram` is proof.
"""
import json
from pathlib import Path
from content_contract import normalize

EXCEPTIONS = {'cover', 'quote', 'verbatim', 'evidence-table', 'evidence-image', 'no-supported-relation'}
RELATIONS = {'left-to-right', 'top-to-bottom', 'contains', 'separate'}


def visual_plan_issues(plan, units):
    if plan.get('mode') == 'verbatim':
        return [] if str(plan.get('verbatim_basis', '')).strip() else ['逐字模式必须记录用户明确要求原文上屏的依据（verbatim_basis）']
    issues = []
    for page in plan.get('pages', []):
        number = page['page']
        prefix = 'P%d ' % number
        visual = page.get('visual')
        if not isinstance(visual, dict):
            issues.append(prefix + '缺少逐页图形转译设计 visual；不能仅声明 kind=diagram')
            continue
        if 'exception' in visual:
            exception = visual['exception']
            if not isinstance(exception, dict) or exception.get('type') not in EXCEPTIONS or not str(exception.get('basis', '')).strip():
                issues.append(prefix + '文字例外需要明确页型与本稿/用户依据')
            continue
        objects = {obj['id']: obj for obj in page.get('objects', [])}
        primary = objects.get(visual.get('object_id'))
        if not primary or primary.get('kind') not in ('diagram', 'chart'):
            issues.append(prefix + '主视觉必须对应实际 diagram/chart 信息对象')
            continue
        for key in ('message', 'form'):
            if not isinstance(visual.get(key), str) or not visual[key].strip():
                issues.append(prefix + '缺少图形要独立传达的判断或图形原型：' + key)
        replaces = visual.get('replaces', [])
        if not isinstance(replaces, list) or not replaces or not set(replaces) <= set(primary.get('source_ids', [])):
            issues.append(prefix + 'replaces 必须明确指出主图替代表达的原稿信息单元')
        bindings = visual.get('bindings', [])
        if not isinstance(bindings, list) or not bindings or any(
                not isinstance(s,str) or not s.startswith(('name:', 'id:')) for s in bindings) or len(set(bindings)) != len(bindings):
            issues.append(prefix + '主图缺少唯一的实际 PPTX 对象绑定')
            continue
        relations = visual.get('relations', [])
        if primary['kind'] == 'diagram' and not relations:
            issues.append(prefix + '示意图必须定义图形如何通过空间关系承载信息')
        for relation in relations:
            members = relation.get('members', [])
            if relation.get('type') not in RELATIONS or not isinstance(members,list) or len(members)<2 or len(set(members))!=len(members) or not set(members)<=set(bindings):
                issues.append(prefix + '空间编码必须引用已绑定的不同对象，并指定支持的关系类型')
        # This narrow signal catches copied long paragraphs beside a declared
        # graphic. It is not a general measure of paraphrase or information loss.
        visible = normalize(''.join(t for obj in page.get('objects', []) if obj.get('id')!=primary.get('id') for t in obj.get('visible_text', [])))
        protected = [normalize(t) for t in plan.get('verbatim_phrases', [])]
        sources = [normalize(units.get(number, {}).get(sid, '')) for sid in replaces if isinstance(replaces,list)]
        unprotected = [source for source in sources if source and not any(source in p for p in protected)]
        if len(unprotected)>1 and sum(map(len,unprotected))>=48 and all(source in visible for source in unprotected):
            issues.append(prefix + '声明被主图替代的多条信息仍在主图外全部原样上屏；不能以原文卡片副本代替转译')
        for sid in replaces if isinstance(replaces,list) else []:
            source = normalize(units.get(number, {}).get(sid, ''))
            if len(source) >= 48 and source in visible and not any(source in p for p in protected):
                issues.append(prefix + '主图声明替代的长段仍在主图外整段上屏：' + sid + '；应转译为图形和标签，或保留明确逐字依据')
    return issues


def visual_review_issues(plan, rows):
    if plan.get('mode') == 'verbatim':
        return []
    by_page = {row.get('page'):row for row in rows}
    issues = []
    for page in plan.get('pages', []):
        visual = page.get('visual', {})
        if not isinstance(visual,dict):
            continue
        review = by_page.get(page['page'], {}).get('visual_reading')
        if 'exception' in visual:
            if not isinstance(review,dict) or not str(review.get('exception_checked','')).strip():
                issues.append('P%d 缺少对文字例外必要性的实际复核' % page['page'])
            continue
        if not isinstance(review,dict) or not str(review.get('observed_message','')).strip():
            issues.append('P%d 缺少遮住解释段落后的实际主图读图结论' % page['page'])
            continue
        if set(review.get('graphic_selectors', [])) != set(visual.get('bindings', [])) or set(review.get('replaced_source_ids', [])) != set(visual.get('replaces', [])):
            issues.append('P%d 读图复核没有覆盖实际图形绑定与替代的信息' % page['page'])
    return issues


def check_graphics(pptx, plan_path, *, min_graphics=2):
    """Confirm graphic primitives and declared spatial encodings exist in PPTX."""
    from pptx import Presentation
    from validate_layout import inventory
    plan = plan_path if isinstance(plan_path,dict) else json.loads(Path(plan_path).read_text(encoding='utf-8'))
    if plan.get('mode') == 'verbatim':
        return []
    prs = Presentation(pptx)
    geometry = inventory(pptx)['pages']
    issues = []
    for page in plan.get('pages', []):
        number = page['page']
        if not 1<=number<=len(prs.slides):
            continue  # page-count mismatch is checked by the caller
        visual = page.get('visual', {})
        if not isinstance(visual,dict) or 'exception' in visual:
            continue
        metadata = {}
        def collect(shapes):
            descendants = set()
            for shape in shapes:
                key = 'id:' + str(shape.shape_id)
                children = collect(shape.shapes) if getattr(shape,'shape_type',None)==6 else set()
                # Auto-shapes/freeforms/connectors are real graphical objects;
                # text boxes do not become graphics by being named "diagram".
                kind = int(shape.shape_type)
                graphic = kind in (1, 5, 9)
                if kind in (1,5):
                    try:
                        graphic = not (shape.fill.type == 5 and shape.line.fill.type == 5)
                    except AttributeError:
                        pass
                metadata[key] = {'children':children, 'graphic':graphic,
                                 'chart':bool(getattr(shape,'has_chart',False) and len(shape.chart.series) and any(v is not None for series in shape.chart.series for v in series.values)), 'picture':kind==13}
                descendants.add(key);descendants.update(children)
            return descendants
        collect(prs.slides[number-1].shapes)
        resolved = {}
        for selector in visual.get('bindings', []):
            matches = [s for s in geometry[number-1] if s['id']==selector or 'name:'+s['name']==selector]
            if len(matches)!=1 or matches[0]['unverified']:
                issues.append('P%d 主视觉对象不存在、不唯一或变换未验证：%s' % (number,selector))
            else:
                resolved[selector]=matches[0]
        actual_ids = [r['id'] for r in resolved.values()]
        if len(actual_ids)!=len(set(actual_ids)):
            issues.append('P%d 主图用不同选择器重复绑定了同一对象' % number)
        expanded = set(actual_ids)
        for key in actual_ids:
            expanded.update(metadata[key]['children'])
        graphic_ids = [key for key in expanded if metadata[key]['graphic']]
        chart_ids = [key for key in expanded if metadata[key]['chart']]
        picture_ids = [key for key in expanded if metadata[key]['picture']]
        primary = next((obj for obj in page.get('objects',[]) if obj['id']==visual.get('object_id')), {})
        if primary.get('kind')=='chart':
            if not chart_ids:
                issues.append('P%d 声明的原生图表在实际 PPTX 中不存在' % number)
        else:
            if len(graphic_ids)<min_graphics and not (picture_ids and graphic_ids and len(expanded)>=3):
                issues.append('P%d 主图缺少实际图形构件：纯文本框、单个装饰图标或单图不能证明图形转译' % number)
            for key in picture_ids:
                row=next(r for r in geometry[number-1] if r['id']==key)
                if row['bbox'][2]*row['bbox'][3]>.8:
                    issues.append('P%d 主图使用接近整页的图片；不能以整页位图代替可编辑语义结构' % number)
        for relation in visual.get('relations', []):
            members=relation.get('members', [])
            if not members or any(s not in resolved for s in members):
                continue
            boxes=[resolved[s]['bbox'] for s in members]
            mode=relation.get('type')
            good=True
            if mode in ('left-to-right','top-to-bottom'):
                axis=0 if mode=='left-to-right' else 1
                centers=[b[axis]+b[axis+2]/2 for b in boxes]
                good=all(b-a>.002 for a,b in zip(centers,centers[1:]))
            elif mode=='contains':
                outer=boxes[0]
                good=all(outer[0]-.002<=b[0] and outer[1]-.002<=b[1] and b[0]+b[2]<=outer[0]+outer[2]+.002 and b[1]+b[3]<=outer[1]+outer[3]+.002 for b in boxes[1:])
            elif mode=='separate':
                good=all(min(a[0]+a[2],b[0]+b[2])-max(a[0],b[0])<=.002 or min(a[1]+a[3],b[1]+b[3])-max(a[1],b[1])<=.002 for i,a in enumerate(boxes) for b in boxes[i+1:])
            if not good:
                issues.append('P%d 实际主图未实现声明的空间编码 %s：%s' % (number,mode,','.join(members)))
    return issues

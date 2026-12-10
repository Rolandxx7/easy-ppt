#!/usr/bin/env python3
"""Freeze a selected visual; check its editable pilot and final representative page.

Hashes establish provenance/freshness, bounds detect composition drift. Neither
proves that a model inspected an image or that its aesthetic judgment is correct.
All paths in JSON are relative to that JSON file, not the shell working directory.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path

from validate_layout import inventory, rect, union


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def artifact(base, value):
    if not isinstance(value, dict) or not nonempty(value.get('path')):
        raise ValueError('Artifact needs path and sha256')
    path = Path(base).parent / value['path']
    if not path.is_file() or digest(path) != value.get('sha256'):
        raise ValueError('Missing or changed artifact: ' + str(path))
    return path


def image(path):
    from PIL import Image
    with Image.open(path) as source:
        source.verify()


def validate_anchor(value):
    if type(value.get('page')) is not int or value['page'] < 1:
        raise ValueError('Anchor page must be the selected representative manuscript page')
    for key in ('selection_basis', 'intent'):
        if not nonempty(value.get(key)):
            raise ValueError('Anchor needs actual user choice/delegation and visual intent: ' + key)
    features = value.get('critical_features')
    if not isinstance(features, list) or not features or not all(nonempty(f) for f in features):
        raise ValueError('Record the visual features whose loss would change the selected design')
    anchors = value.get('anchors')
    if not isinstance(anchors, list) or not anchors:
        raise ValueError('Anchor needs meaningful visual regions, not only a whole-page background')
    ids = set()
    for row in anchors:
        if not nonempty(row.get('id')) or row['id'] in ids or not nonempty(row.get('meaning')):
            raise ValueError('Anchor region IDs must be unique with semantic roles')
        ids.add(row['id'])
        x, y, w, h = rect(row.get('bbox'))
        if x < 0 or y < 0 or x+w > 1.000001 or y+h > 1.000001 or w*h > .9:
            raise ValueError('Anchor regions use normalized meaningful bounds within the canvas')
        tolerance = row.get('tolerance')
        if type(tolerance) not in (int, float) or not math.isfinite(tolerance) or not 0 <= tolerance <= .05:
            raise ValueError('Anchor tolerance must be explicit, normalized, and at most .05')


def freeze(spec, style, reference, output):
    """Create once; a revised user choice needs a new version, never overwrite."""
    value = read(spec)
    validate_anchor(value)
    image(reference)
    output = Path(output)
    if output.exists():
        raise ValueError('Anchor already exists; preserve it and create a new choice version')
    data = Path(reference).read_bytes()
    assets = output.parent / (output.stem + '-assets')
    assets.mkdir(parents=True, exist_ok=True)
    copied = assets / (hashlib.sha256(data).hexdigest() + Path(reference).suffix.lower())
    if copied.exists() and copied.read_bytes() != data:
        raise ValueError('Reference snapshot collision')
    copied.write_bytes(data)
    value.update(version=1, style_sha256=digest(style),
                 reference={'path': os.path.relpath(copied, output.parent), 'sha256': digest(copied)})
    # Exclusive creation prevents accidentally replacing the independent benchmark.
    with output.open('x', encoding='utf-8') as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
    return value


def geometry(pptx, page, anchor, bindings):
    actual = inventory(pptx)
    issues = []
    if type(page) is not int or not 1 <= page <= len(actual['pages']):
        return ['样板页码无效']
    rows = actual['pages'][page-1]
    # Native tables may faithfully implement a multi-region layout. Address their
    # actual cells instead of forcing a rebuild as separate shapes just for QA.
    from pptx import Presentation
    def cells(shapes):
        for shape in shapes:
            if shape.shape_type == 6:
                cells(shape.shapes)
            if not shape.has_table:
                continue
            parent = next(r for r in rows if r['id'] == 'id:'+str(shape.shape_id))
            table = shape.table
            widths = [c.width for c in table.columns]
            heights = [r.height for r in table.rows]
            if not sum(widths) or not sum(heights):
                continue
            x,y,w,h = parent['bbox']
            for ri,row in enumerate(table.rows):
                for ci,cell in enumerate(row.cells):
                    if cell.is_spanned:
                        continue
                    suffix = '/cell:%d:%d' % (ri,ci)
                    rows.append(dict(id=parent['id']+suffix, name=parent['name']+suffix,
                        unverified=parent['unverified'], bbox=[
                            x+w*sum(widths[:ci])/sum(widths), y+h*sum(heights[:ri])/sum(heights),
                            w*sum(widths[ci:ci+cell.span_width])/sum(widths),
                            h*sum(heights[ri:ri+cell.span_height])/sum(heights)]))
    cells(Presentation(pptx).slides[page-1].shapes)
    if not isinstance(bindings, dict) or set(bindings) != {a['id'] for a in anchor['anchors']}:
        return ['未绑定原样板全部关键区域']
    role_objects = set()
    for spec in anchor['anchors']:
        selectors = bindings[spec['id']]
        if not isinstance(selectors, list) or not selectors or any(not nonempty(s) for s in selectors):
            raise ValueError('Every anchor role needs actual object selectors')
        objects = []
        for selector in selectors:
            matches = [r for r in rows if selector == r['id'] or selector == 'name:'+r['name']]
            if len(matches) != 1 or matches[0]['unverified']:
                issues.append('原样板区域 %s 对象缺失、不唯一或几何未验证：%s' % (spec['id'], selector))
            else:
                objects.append(matches[0])
        ids = [r['id'] for r in objects]
        if len(set(ids)) != len(ids) or role_objects.intersection(ids):
            issues.append('不同样板区域重复使用同一实际对象：' + spec['id'])
        role_objects.update(ids)
        if len(objects) != len(selectors):
            continue
        bounds = union([r['bbox'] for r in objects])
        # Compare each edge, so a large wrapper cannot hide a shrunken body.
        def edges(b): return [b[0], b[1], b[0]+b[2], b[1]+b[3]]
        if any(abs(a-b) > spec['tolerance'] for a,b in zip(edges(bounds), edges(spec['bbox']))):
            issues.append('原样板区域 %s 构图偏离：实际 %s，基准 %s' % (spec['id'], bounds, spec['bbox']))
    reference = anchor.get('_reference')
    if reference:
        from PIL import Image
        with Image.open(reference) as source:
            if abs(actual['aspect_ratio'] / (source.width/source.height) - 1) > .02:
                issues.append('实际 PPTX 画幅与确认样板不同')
    return issues


def comparison(value, label):
    issues = []
    if not isinstance(value, dict):
        return [label + ' 缺少与原确认样板的看图对照记录']
    for key in ('composition', 'hierarchy', 'graphic_language', 'spacing_color'):
        if not nonempty(value.get(key)):
            issues.append(label + ' 缺少具体观察：' + key)
    # Resolved secondary differences are documented; material changes require a
    # newly approved anchor, not a self-issued exception or a high similarity score.
    if not isinstance(value.get('differences'), list) or any(not nonempty(s) for s in value['differences']):
        issues.append(label + ' 须记录已处理的次要差异（无差异为 []）')
    if value.get('unresolved') != []:
        issues.append(label + ' 有未处理或未记录的样板差异')
    return issues


def check_style(anchor_path, realization_path, style, pptx=None, review_path=None):
    if not anchor_path or not realization_path:
        return ['缺少独立原样板及可编辑实现记录（--anchor / --realization）；逐页布局不能代替原样板验收']
    anchor = read(anchor_path)
    validate_anchor(anchor)
    anchor['_reference'] = artifact(anchor_path, anchor['reference'])
    image(anchor['_reference'])
    issues = []
    if anchor.get('style_sha256') != digest(style):
        issues.append('确认后的 style.md 已变化；核对原选择并建立明确的新版本')
    realized = read(realization_path)
    if realized.get('anchor_sha256') != digest(anchor_path):
        issues.append('可编辑样板未绑定当前原确认样板')
    pilot = artifact(realization_path, realized.get('pptx'))
    rendered = artifact(realization_path, realized.get('render'))
    image(rendered)
    if realized.get('rendered_pptx_sha256') != digest(pilot):
        issues.append('可编辑样板的渲染记录已过期')
    if not nonempty(realized.get('rebuild')) or not realized.get('implementation'):
        issues.append('缺少可复用实现及重建命令/宿主调用说明')
    for source in realized.get('implementation', []):
        artifact(realization_path, source)
    issues.extend(geometry(pilot, realized.get('page'), anchor, realized.get('bindings')))
    # Pilot must contain editable content; this is a lower-bound object check.
    from pptx import Presentation
    prs = Presentation(pilot)
    page = realized.get('page')
    if type(page) is int and 1 <= page <= len(prs.slides):
        def editable(shapes):
            return sum(editable(s.shapes) if s.shape_type == 6 else
                       int(s.shape_type != 13 and (s.has_text_frame or s.has_table or s.has_chart))
                       for s in shapes)
        if editable(prs.slides[page-1].shapes) < 2:
            issues.append('代表页没有足够的可编辑内容对象；不能用整页图片代替实现')
    issues.extend(comparison(realized.get('comparison'), '可编辑样板'))
    if pptx is None:
        return issues
    if not review_path:
        return issues + ['缺少最终逐页原样板对照记录']
    review = read(review_path)
    for key, file in (('style_anchor_sha256', anchor_path), ('style_realization_sha256', realization_path),
                      ('pptx_sha256', pptx)):
        if review.get(key) != digest(file):
            issues.append('原样板复核记录过期：' + key)
    rows = review.get('pages', [])
    count = len(inventory(pptx)['pages'])
    if [r.get('page') for r in rows] != list(range(1, count+1)):
        issues.append('原样板对照记录未覆盖全部成品页')
    for row in rows:
        issues.extend(comparison(row.get('style_comparison'), 'P%s' % row.get('page')))
        rendered = artifact(review_path, {'path': row.get('render'), 'sha256': row.get('render_sha256')})
        image(rendered)
    # The same confirmed manuscript page must survive in the final deck. Other
    # page families use their own layout; do not impose the sample's diagram on all.
    sample = next((r for r in rows if r.get('page') == anchor['page']), {})
    issues.extend(geometry(pptx, anchor['page'], anchor, sample.get('anchor_bindings')))
    return issues


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--spec', help='model-authored anchor draft; see sample-fidelity.md')
    ap.add_argument('--style', required=True)
    ap.add_argument('--reference', help='original selected image, never the later implementation')
    ap.add_argument('--output')
    ap.add_argument('--check-pilot', action='store_true')
    ap.add_argument('--anchor')
    ap.add_argument('--realization')
    args = ap.parse_args()
    try:
        if args.check_pilot:
            issues = check_style(args.anchor, args.realization, args.style)
            for issue in issues:
                print('ERROR:', issue)
            print('Pilot mechanical checks; recorded visual judgment is not automated proof.')
            return 2 if issues else 0
        if not all((args.spec, args.reference, args.output)):
            ap.error('freezing requires --spec, --reference and --output')
        freeze(args.spec, args.style, args.reference, args.output)
        print('Saved independent visual reference; actual editable/rendered QA is still required.')
        return 0
    except (OSError, ValueError, TypeError, KeyError) as exc:
        print('ERROR:', exc)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())

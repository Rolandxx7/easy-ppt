#!/usr/bin/env python3
"""Check actual PPTX geometry against the style-derived per-page composition.

This measures object bounds, not visible ink, optical balance or aesthetic quality.
Inventory selectors are stable shape IDs or unique names, not text matching.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def rect(value, allow_zero=False):
    if not isinstance(value, list) or len(value) != 4 or any(
            isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) for v in value):
        raise ValueError('Rectangle must be four finite numbers: x, y, width, height')
    if any(v < 0 if allow_zero else v <= 0 for v in value[2:]):
        raise ValueError('Rectangle width and height must be positive (zero only for individual line objects)')
    return value


def inventory(pptx, canvas=None):
    from pptx import Presentation
    prs = Presentation(pptx)
    sw, sh = float(prs.slide_width), float(prs.slide_height)
    cw, ch = canvas or (1, 1)
    pages = []

    def collect(shapes, result, transform=(0, 0, 1, 1), inherited=None):
        tx, ty, sx, sy = transform
        for shape in shapes:
            reason = inherited
            if abs(shape.rotation % 360) > .001:
                reason = 'rotated object/group: geometry needs visual verification'
            box = [(tx + sx * shape.left) / sw * cw, (ty + sy * shape.top) / sh * ch,
                   sx * shape.width / sw * cw, sy * shape.height / sh * ch]
            result.append({'id': 'id:' + str(shape.shape_id), 'name': shape.name,
                           'bbox': box, 'unverified': reason})
            if getattr(shape, 'shape_type', None) == 6:
                xfrm = shape._element.xfrm
                if xfrm.get('flipH') in ('1', 'true') or xfrm.get('flipV') in ('1', 'true'):
                    reason = 'flipped group: child geometry needs visual verification'
                if xfrm.chExt is None or xfrm.chExt.cx == 0 or xfrm.chExt.cy == 0:
                    reason = 'group coordinate system unavailable'
                    child_transform = transform
                else:
                    gx, gy = shape.width / xfrm.chExt.cx, shape.height / xfrm.chExt.cy
                    child_transform = (tx + sx * (shape.left - gx * xfrm.chOff.x),
                                       ty + sy * (shape.top - gy * xfrm.chOff.y), sx * gx, sy * gy)
                collect(shape.shapes, result, child_transform, reason)
    for slide in prs.slides:
        rows = []
        collect(slide.shapes, rows)
        pages.append(rows)
    return {'aspect_ratio': sw / sh, 'pages': pages}


def union(boxes):
    left, top = min(b[0] for b in boxes), min(b[1] for b in boxes)
    right, bottom = max(b[0]+b[2] for b in boxes), max(b[1]+b[3] for b in boxes)
    return [left, top, right-left, bottom-top]


def evaluate_page(spec, actual, canvas):
    issues, metrics, groups = [], [], {}
    width, height = canvas
    def fail(message):
        issues.append('P%s %s' % (spec['page'], message))
    for group in spec.get('groups', []):
        gid = group.get('id')
        if not isinstance(gid, str) or not gid or gid in groups:
            raise ValueError('Layout group IDs must be nonempty and unique within a page')
        region = rect(group['region'])
        if region[0] < 0 or region[1] < 0 or region[0]+region[2] > width or region[1]+region[3] > height:
            raise ValueError('Layout region is outside the page canvas')
        if not group.get('rationale') or not group.get('style_rule'):
            raise ValueError('Layout group needs a style rule reference and composition rationale')
        selectors = group.get('shapes', [])
        if not selectors or not isinstance(selectors, list) or len(set(selectors)) != len(selectors):
            raise ValueError('Layout group needs distinct shape selectors')
        boxes = []
        for selector in selectors:
            matches = [s for s in actual if s['id'] == selector or 'name:' + s['name'] == selector]
            if len(matches) != 1:
                fail('%s 对象选择器不存在或不唯一：%s' % (gid, selector))
            elif matches[0]['unverified']:
                fail('%s 几何未验证：%s' % (gid, matches[0]['unverified']))
            else:
                boxes.append(rect(matches[0]['bbox'], allow_zero=True))
        if len(boxes) != len(selectors):
            continue
        box = rect(union(boxes))
        groups[gid] = box
        tolerance = float(group.get('tolerance', 4))
        if not math.isfinite(tolerance) or tolerance < 0 or tolerance > min(region[2:]) * .1:
            raise ValueError('Tolerance must be finite, nonnegative and at most 10% of region size')
        space = {'left': box[0]-region[0], 'top': box[1]-region[1],
                 'right': region[0]+region[2]-box[0]-box[2], 'bottom': region[1]+region[3]-box[1]-box[3]}
        if min(space.values()) < -tolerance:
            fail('%s 主体超出指定区域' % gid)
        for axis, modes, origin, size in [('horizontal', ('left','center','right','free'), 0, 2),
                                         ('vertical', ('top','center','bottom','free'), 1, 3)]:
            mode = group.get(axis)
            if mode not in modes:
                raise ValueError(axis + ' alignment is required: ' + ', '.join(modes))
            if mode == 'free':
                continue
            index = modes.index(mode)
            delta = box[origin] + index * box[size] / 2 - region[origin] - index * region[size] / 2
            if abs(delta) > tolerance:
                fail('%s %s=%s 偏移 %.1f（容差 %.1f）' % (gid, axis, mode, delta, tolerance))
        fill = group.get('min_fill', [0, 0])
        if not isinstance(fill, list) or len(fill) != 2 or any(not isinstance(v,(int,float)) or not 0<=v<=1 for v in fill):
            raise ValueError('min_fill must be width/height ratios between zero and one')
        ratios = [box[2]/region[2], box[3]/region[3]]
        if any(actual < minimum for actual, minimum in zip(ratios,fill)):
            fail('%s 主体尺度不足：区域宽高占比 %.2f / %.2f，要求至少 %.2f / %.2f' % (gid,*ratios,*fill))
        metrics.append({'group':gid,'bounds':box,'region':region,'free_space':space,'fill':ratios})
    if not spec.get('groups'):
        raise ValueError('Every page needs at least one meaningful layout group')
    for relation in spec.get('relationships', []):
        ids = relation.get('groups', [])
        if len(ids)<2 or len(set(ids))!=len(ids) or any(g not in groups for g in ids):
            fail('间距/对齐关系引用无效或未验证的组')
            continue
        axis = relation.get('axis')
        if axis not in ('x','y'):
            raise ValueError('Relationship axis must be x or y')
        tolerance = float(relation.get('tolerance',4))
        if not math.isfinite(tolerance) or not 0<=tolerance<=min(width,height)*.1:
            raise ValueError('Relationship tolerance is invalid')
        boxes = [groups[g] for g in ids]
        k = 0 if axis=='x' else 1
        gaps = [b[k]-a[k]-a[k+2] for a,b in zip(boxes,boxes[1:])]
        if any(g < -tolerance for g in gaps):
            fail('组排列顺序错误或非预期重叠：'+','.join(ids))
        gap = relation.get('gap')
        if gap is not None:
            if len(gap)!=2 or not 0<=gap[0]<=gap[1] or not all(math.isfinite(v) for v in gap):
                raise ValueError('gap must be an ordered nonnegative finite range')
            if any(g<gap[0]-tolerance or g>gap[1]+tolerance for g in gaps):
                fail('组间距超出约定：%s，实际 %s' % (','.join(ids),gaps))
        equal = relation.get('equal_gap_tolerance')
        if equal is not None:
            if not isinstance(equal,(int,float)) or not math.isfinite(equal) or equal<0:
                raise ValueError('equal_gap_tolerance must be finite and nonnegative')
            if max(gaps)-min(gaps)>equal:
                fail('同级组间距不均：%s，实际 %s' % (','.join(ids),gaps))
        mode = relation.get('align')
        if mode is not None:
            perpendicular = 1-k
            allowed = ('top','middle','bottom') if axis=='x' else ('left','center','right')
            if mode not in allowed:
                raise ValueError('Relationship alignment must be '+','.join(allowed))
            factor=allowed.index(mode)/2
            anchors=[b[perpendicular]+factor*b[perpendicular+2] for b in boxes]
            if max(anchors)-min(anchors)>tolerance:
                fail('同级组未按 %s 对齐：%s' % (mode,','.join(ids)))
    return issues,metrics


def check_deck(pptx, layout, plan, style):
    spec=json.loads(Path(layout).read_text(encoding='utf-8'))
    issues=[]
    for key,path in [('plan_sha256',plan),('style_sha256',style)]:
        if spec.get(key)!=digest(path):
            issues.append('布局规范已过期：'+key)
    canvas=spec['canvas']
    if not isinstance(canvas,list) or len(canvas)!=2 or any(not isinstance(v,(int,float)) or not math.isfinite(v) or v<=0 for v in canvas):
        raise ValueError('canvas must be two positive finite numbers')
    actual=inventory(pptx,canvas)
    if abs(actual['aspect_ratio']/(canvas[0]/canvas[1])-1)>.001:
        issues.append('实际 PPTX 与布局规范的画幅比例不同')
    specs=spec.get('pages',[])
    if [s.get('page') for s in specs]!=list(range(1,len(actual['pages'])+1)):
        issues.append('布局规范未按顺序覆盖实际 PPTX 全部页面')
    metrics=[]
    for page in specs:
        number=page['page']
        if type(number) is not int or not 1<=number<=len(actual['pages']):
            issues.append('无效布局页码：'+str(number));continue
        problems,rows=evaluate_page(page,actual['pages'][number-1],canvas)
        issues.extend(problems)
        metrics.append({'page':number,'groups':rows})
    return {'pptx_sha256':digest(pptx),'layout_sha256':digest(layout),'issues':issues,'pages':metrics,
            'scope':'object geometry only; optical balance and rendered text require model visual review'}


def main():
    import sys
    if '--deck' in sys.argv or '--contract' in sys.argv:
        from check_deck import main as native_main
        return native_main(sys.argv[1:])
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('pptx')
    ap.add_argument('--inventory',action='store_true',help='list shape selectors and normalized bounds')
    ap.add_argument('--layout')
    ap.add_argument('--plan')
    ap.add_argument('--style')
    ap.add_argument('--report')
    args=ap.parse_args()
    try:
        if args.inventory:
            print(json.dumps(inventory(args.pptx),ensure_ascii=False,indent=2));return 0
        if not all((args.layout,args.plan,args.style)):
            ap.error('--layout, --plan and --style are required for checking')
        report=check_deck(args.pptx,args.layout,args.plan,args.style)
        if args.report:
            Path(args.report).write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
        for issue in report['issues']:
            print('ERROR:',issue)
        print('Geometry check: '+('FAILED' if report['issues'] else 'PASSED')+'; actual visual review still required')
        return 2 if report['issues'] else 0
    except (OSError,ValueError,TypeError,KeyError,AttributeError) as exc:
        print('ERROR:',exc);return 2


if __name__=='__main__':
    raise SystemExit(main())

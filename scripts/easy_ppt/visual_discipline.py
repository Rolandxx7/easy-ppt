"""Visual discipline: turn the four visual root causes into enforced structure.

This module is deliberately separate from ``design_risks``. Risk items stay as
review cues (never an aesthetic verdict); discipline checks are *structural
contracts* enforced by default by ``build_deck.py`` / ``check_deck.py`` (opt out
with ``--no-strict``). They read declared design and compiled native objects,
never the finished PPTX, so a failed check blocks generation *before* a file is
written.

The four checks correspond to the four observed root causes:

1. carrier plan -- require graphic-bearing objects (path/icon/chart/table/image)
   on content pages instead of letting every substantive object fall back to
   ``text``. Decoration and structural text never count as graphic carriers.
2. motif grid -- one reusable page frame (header/title/body/footer bands, a
   single origin and a fixed type scale) declared once per deck, so pages do
   not reinvent coordinates. All content pages must use it; cover/ending may
   opt out.
3. strict gate -- callers promote these contracts from review to blocking at
   generation time (the default), not post-hoc at delivery.
4. anchor -- each content page must declare and actually place one display-level
   object (real number, key word or main graphic) as its visual centre.
"""
import math
import re
from pathlib import Path

# The default motif: reusable frame + type scale, expressed as fractions of the
# 1280x720 logical page and as px sizes. A deck may declare its own motif in
# style.md; these are the seeded defaults, not an aesthetic claim.
DEFAULT_MOTIF = {
    'frame': [1280, 720],
    'origin': [64, 60],
    'bands': {
        'header': [0, 0, 1280, 84],
        'title': [0, 84, 1280, 165],
        'body': [64, 189, 1152, 457],
        'footer': [0, 670, 1280, 50],
    },
    'type_scale': {
        'display': 88, 'title': 36, 'body': 20, 'caption': 14,
    },
    'page_number': True,
    'header_rule': True,
}
BAND_KEYS = ('header', 'title', 'body', 'footer')
GRAPHIC_KINDS = ('chart', 'image', 'table', 'vector', 'shape')  # icon/path compile to vector; shape = native diagram node boxes
SEMANTIC_LINE_KINDS = ('line',)
STRUCTURAL_TEXT = ('title', 'lead', 'footer', 'kicker', 'page-number')
DISPLAY_ROLES = ('display',)
# A graphic carrier must cover at least this share of the body band (2% of 1152x457 is
# roughly 100x100px); smaller icons are list bullets, not carriers.
MIN_CARRIER_SHARE = 0.02
# An unwired panel is a carrier only when it holds real content. A tile whose whole text is a
# name ("产品介绍") is a label, not information: the page then reads as a list in boxes.
MIN_PANEL_CHARS = 16
# Authored text under this fraction of its role's deck scale is undersized.
TYPE_FLOOR = 0.85
# Secondary roles have no style-level scale; these are the smallest deck scales the
# engine itself treats as normal for them (a 12px caption is 9pt on a 1280x720 page).
SECONDARY_SCALE = {'caption': 16, 'code': 18}
# An outlined shape/vector this large (share of the page) that holds nothing is an
# empty frame: it reads as an unexplained box. Smaller outlines may be marks or glyphs.
EMPTY_FRAME_SHARE = 0.02
# An image brief saying one of these means the page deliberately has no image.
NO_IMAGE = ('无', '不需要', '不配图', '不用', 'none')


def _local(node_id):
    return str(node_id).split('.')[-1]


def page_role(scene):
    """Resolve the page role from compiled scene metadata."""
    style = scene.get('page_style') or {}
    if isinstance(style, dict) and style.get('page_role'):
        return style['page_role']
    design = scene.get('design') or {}
    if isinstance(design, dict) and design.get('role'):
        return design['role']
    return scene.get('role') or 'content'


def _substantive(nodes):
    """Content carriers only: no decoration, furniture, structural text or lines."""
    out = []
    for n in nodes:
        if n.get('decorative') or n.get('text_role') in STRUCTURAL_TEXT:
            continue
        if _local(n['id']) in ('title', 'lead', 'subtitle', 'footer', 'page-number',
                              'header-rule', 'marker', 'kicker'):
            continue
        if any(t in n['id'] for t in ('.furniture.', '.header-rule', '.page-number')):
            continue
        if n['kind'] in ('line',) and not n.get('arrow'):
            continue  # decorative rules
        out.append(n)
    return out


def carrier_mix(nodes, motif=None):
    """Count real graphic carriers vs text on one page (root cause 1).

    A graphic carrier has to be readable at body-band scale and has to carry information.
    Three loopholes let text pages pass as graphic pages: bullet-sized icons in front of each
    text row (the icon+text list), one icon scaled just past the area floor, and card panels
    that only sit behind a name. Icons are symbols and never count, whatever their size.
    Graphics below ``MIN_CARRIER_SHARE`` of the body band do not count. On a page without
    semantic connectors a shape counts only when it hosts at least ``MIN_PANEL_CHARS`` of
    text; wired node boxes always count so native diagrams still pass.
    """
    motif = motif or DEFAULT_MOTIF
    items = _substantive(nodes)
    bx, by, bw, bh = _body_band(motif)
    floor = MIN_CARRIER_SHARE * bw * bh
    texts = [n for n in items if n['kind'] == 'text' and n.get('text')]
    # A semantic diagram may be drawn from native node boxes + connector lines
    # rather than a single vector. Count connectors as graphic evidence when a
    # node-box diagram exists, so legitimate diagrams are not read as text walls.
    connectors = [n for n in items if n['kind'] in SEMANTIC_LINE_KINDS and
                  ('edge' in n['id'] or 'connector' in n['id'] or n.get('arrow'))]
    wired = bool(connectors)
    icons, label_panels = [], []

    def is_carrier(n):
        if n['kind'] not in GRAPHIC_KINDS or 'furniture' in n['id']:
            return False
        if n['kind'] == 'vector' and n.get('icon'):
            return False  # an icon names a thing; it does not carry the page's information
        x, y, w, h = n.get('box', [0, 0, 0, 0])
        if w * h < floor:
            return False
        if n['kind'] == 'shape' and not wired:
            # Without connectors a shape is a container; it earns carrier status
            # only by holding content, not by holding a label.
            if sum(len(t['text']) for t in hosted_text(n, texts)) < MIN_PANEL_CHARS:
                label_panels.append(n['id'])
                return False
        return True

    graphic = [n for n in items if is_carrier(n)]
    graphic_total = len(graphic) + (len(connectors) if len(graphic) >= 2 else 0)
    carriers = len(texts) + len(graphic) + len(connectors)
    return {
        'total': len(items),
        'graphic': graphic_total,
        'graphic_ids': [n['id'] for n in graphic] + [n['id'] for n in connectors],
        'text': len(texts),
        'text_ids': [n['id'] for n in texts],
        'connectors': len(connectors),
        'icons': [n['id'] for n in items if n['kind'] == 'vector' and n.get('icon')],
        'label_panels': label_panels,
        'text_ratio': round(len(texts) / max(1, carriers), 3),
        'below_scale': [n['id'] for n in items if n['kind'] in GRAPHIC_KINDS and n not in graphic and
                        n['kind'] != 'shape' and 'furniture' not in n['id']],
    }


def _body_band(motif=None):
    motif = motif or DEFAULT_MOTIF
    return motif.get('bands', DEFAULT_MOTIF['bands'])['body']


def hosted_text(shape, texts):
    """Text objects whose centre lies inside the shape (text hosted by a card/panel)."""
    out = []
    x, y, w, h = shape['box']
    for t in texts:
        tx, ty, tw, th = t['box']
        if x <= tx + tw / 2 <= x + w and y <= ty + th / 2 <= y + h:
            out.append(t)
    return out


def content_panels(nodes):
    """Unwired shapes that hold at least ``MIN_PANEL_CHARS`` of text.

    ``design_risks`` and the strict gate share this so a page cannot be a text wall
    to one check and a graphic page to the other.
    """
    texts = [n for n in _substantive(nodes) if n['kind'] == 'text' and n.get('text')]
    wired = any(n['kind'] in SEMANTIC_LINE_KINDS and ('edge' in n['id'] or 'connector' in n['id'] or n.get('arrow'))
                for n in _substantive(nodes))
    if wired:
        return []
    out = []
    for n in _substantive(nodes):
        if n['kind'] != 'shape' or 'furniture' in n['id']:
            continue
        x, y, w, h = n.get('box', [0, 0, 0, 0])
        if w * h >= MIN_CARRIER_SHARE * _body_band()[2] * _body_band()[3] and \
                sum(len(t['text']) for t in hosted_text(n, texts)) >= MIN_PANEL_CHARS:
            out.append(n)
    return out


def type_floor_issues(scene):
    """Authored text sizes must not drift below the deck's own role scale.

    Per-object ``size`` can undercut the global ``title_px``/``body_px`` with no floor, which
    is how a deck ends up with 20px body text on a 1280x720 canvas. Flag anything under
    ``TYPE_FLOOR`` of its role's declared scale; the fix is a larger object or a new
    arrangement, never smaller type.
    """
    style = scene.get('page_style') or {}
    scale = {'title': style.get('title_px'), 'lead': style.get('lead_px', 26),
             'label': style.get('label_px'), 'body': style.get('body_px')}
    scale.update(SECONDARY_SCALE)
    out = []
    for n in scene['nodes']:
        if n['kind'] != 'text' or n.get('decorative') or '.furniture.' in n['id']:
            continue
        if n.get('text_role') in STRUCTURAL_TEXT or _local(n['id']) in ('footer', 'page-number', 'header-rule'):
            continue  # furniture and navigation text follow the frame, not the content scale
        role = n.get('text_role') or 'body'
        base = scale.get(role)
        size = n.get('size')
        if base and size and size < TYPE_FLOOR * base:
            out.append({'code': 'type-undersized', 'severity': 'blocking',
                        'message': scene['id'] + ' ' + n['id'] + ' 字号 %.0fpx 低于本稿 %s 字阶 %.0fpx 的 %d%%；放大对象或重排，不要缩小文字'
                                  % (size, role, base, round(TYPE_FLOOR * 100)),
                        'evidence': {'role': role, 'size': size, 'scale': base}})
    return out


def empty_frame_issues(scene):
    """A large outline that holds no text or graphic is an unexplained box.

    Observed on a real cover: an empty stroked rectangle in the top-right corner,
    declared as a meaningful object with a source, carrying nothing. Such a frame
    passes every other contract (it is a vector, so it even counts as a carrier).
    A frame counts as filled when the centre of some other non-line object lies
    inside it. Deliberate marks must say so with ``decorative: true``.
    """
    nodes = scene['nodes']
    content = [n for n in nodes if n['kind'] != 'line' and not n.get('decorative')]
    page_area = DEFAULT_MOTIF['frame'][0] * DEFAULT_MOTIF['frame'][1]  # compiled boxes are in 1280x720 px
    out = []
    for n in nodes:
        if n['kind'] not in ('shape', 'vector') or n.get('decorative') or 'furniture' in n['id']:
            continue
        if n['kind'] == 'vector' and n.get('icon'):
            continue
        x, y, w, h = n.get('box', [0, 0, 0, 0])
        if w * h < EMPTY_FRAME_SHARE * page_area:
            continue
        filled = any(o is not n and x <= o['box'][0] + o['box'][2] / 2 <= x + w
                     and y <= o['box'][1] + o['box'][3] / 2 <= y + h for o in content)
        if not filled:
            out.append({'code': 'frame-empty', 'severity': 'blocking',
                        'message': scene['id'] + ' ' + n['id'] + ' 是空轮廓：框内没有文字或图形。放入内容、标为 decorative（decorative: true）或删除',
                        'evidence': {'box': [x, y, w, h]}})
    return out


def _no_image(brief):
    return str(brief).strip().strip('。.，, ').lower() in NO_IMAGE


def _is_preview(node):
    # Candidate previews (option0.preview, preview1) are renders of this deck's own
    # sample pages, not pictures the host had to obtain.
    return any(part in ('option', 'preview') or part.startswith('option') or part.startswith('preview')
               for part in str(node['id']).split('.'))


def deck_image_brief(outline_text):
    """The whole-deck ``配图：`` line written before the first page, if any."""
    for line in (outline_text or '').splitlines():
        if re.match(r'^##\s+P\d+\b', line):
            break
        m = re.match(r'^\s*(?:\*\*)?配图(?:\*\*)?\s*[：:]\s*(.*)$', line)
        if m:
            return m.group(1).strip()
    return None


def image_issues(scenes, units=None, outline_text=None):
    """Images come from the host, so the plan must be written down and then fulfilled.

    A deck whose manuscript says nothing about images is how a ten-page deck ships
    with zero of them. The plan lives in the manuscript the user already confirms:
    a ``配图：`` line under a page (what to get for that page), or one before the
    first page for the whole deck. ``无`` with a reason is a valid plan. A page
    whose brief asks for an image must then carry an ``image`` object, and every
    picture must say where it came from (``origin``) so the report can list it.
    """
    if units is None:
        return []
    briefs = {k.split('.')[0]: v for k, v in units.items() if k.endswith('.image')}
    deck_brief = deck_image_brief(outline_text)
    out = []
    first = scenes[0]['id'] if scenes else 'P1'
    if not briefs and deck_brief is None:
        return [{'code': 'image-plan-missing', 'severity': 'blocking', 'page': first,
                 'message': '文稿没有配图安排：在 outline.md 为需要配图的页写「配图：画什么」，全稿不配图时在首页之前写「配图：无（原因）」',
                 'evidence': {}}]
    for scene in scenes:
        brief = briefs.get(scene['id'])
        pictures = [n for n in scene['nodes'] if n['kind'] == 'image' and not _is_preview(n)]
        if brief is not None and not _no_image(brief) and not pictures:
            out.append({'code': 'image-unfulfilled', 'severity': 'blocking', 'page': scene['id'],
                        'message': scene['id'] + ' 文稿要求配图（' + str(brief)[:40] + '）但画面没有 image 对象；按「用户素材 → 生图 → 图片检索」的顺序取得图片并存入 style-assets/，再在 canvas 引用',
                        'evidence': {'brief': brief}})
        for n in pictures:
            origin = n.get('origin') or {}
            if origin.get('kind') not in ('generated', 'searched', 'user') or (origin.get('kind') == 'searched' and not origin.get('url')):
                out.append({'code': 'image-origin-missing', 'severity': 'blocking', 'page': scene['id'],
                            'message': n['id'] + ' 图片没有记录来源：加 origin（kind 为 generated/searched/user；检索图必须带原网址 url）',
                            'evidence': {'object': n['id']}})
    return out


def image_ledger(scenes, units=None, outline_text=None):
    """What the delivery report says about pictures: the plan, every picture's origin,
    and the notice the host must relay when the deck deliberately ships without any.

    ``notice`` is not an error: whether the host can generate or search images is not
    something the code can see. It is the fixed sentence the user is told at delivery.
    """
    units = units or {}
    briefs = {k.split('.')[0]: v for k, v in units.items() if k.endswith('.image')}
    deck_brief = deck_image_brief(outline_text)
    pictures = []
    for scene in scenes:
        for n in scene['nodes']:
            if n['kind'] != 'image' or _is_preview(n):
                continue
            origin = n.get('origin') or {}
            pictures.append({'page': scene['id'], 'object': n['id'], 'kind': origin.get('kind'),
                             'url': origin.get('url'), 'note': origin.get('note'), 'file': Path(n.get('path', '')).name})
    wanted = [pid for pid, b in briefs.items() if not _no_image(b)]
    plan = {'deck': deck_brief, 'pages': briefs, 'wanted': wanted, 'pictures': len(pictures)}
    notice = None
    if not pictures and (deck_brief is not None or briefs):
        reason = deck_brief if deck_brief is not None else '；'.join(str(b) for b in briefs.values())
        notice = ('本稿没有配图。文稿注明：' + reason[:80] + '。如需配图，可提供自己的素材，或在支持生图/图片检索的环境重新出稿。')
    return {'plan': plan, 'pictures': pictures, 'notice': notice}


def anchor_profile(nodes, motif=None):
    """Find one display-level visual centre on a page (root cause 4).

    A valid anchor is either an authored ``display``-role text whose size leads
    the body scale, or a graphic carrier occupying a large share of the body
    band. Structural numbering (marker/01/02) never qualifies.
    """
    motif = motif or DEFAULT_MOTIF
    scale = motif.get('type_scale', DEFAULT_MOTIF['type_scale'])
    display_min = scale.get('display', 88) * 0.8
    body = _substantive(nodes)
    anchors = []
    for n in body:
        if n['kind'] == 'text' and (n.get('text_role') in DISPLAY_ROLES or
                                    (n.get('size', 0) >= display_min and not n.get('bold_decorative'))):
            anchors.append({'id': n['id'], 'type': 'display', 'size': n.get('size', 0)})
        elif n['kind'] in GRAPHIC_KINDS and 'furniture' not in n['id']:
            x, y, w, h = n.get('box', [0, 0, 0, 0])
            band = motif.get('bands', DEFAULT_MOTIF['bands']).get('body', [64, 189, 1152, 457])
            share = (w * h) / max(1.0, band[2] * band[3])
            if share >= 0.18:
                anchors.append({'id': n['id'], 'type': 'graphic', 'share': round(share, 3)})
    # A native diagram (3+ node boxes wired by connectors) is itself the visual
    # centre even when no single node owns 18% of the body band.
    boxes = [n for n in body if n['kind'] == 'shape' and 'furniture' not in n['id']]
    edges = [n for n in body if n['kind'] in SEMANTIC_LINE_KINDS and
             ('edge' in n['id'] or 'connector' in n['id'] or n.get('arrow'))]
    if len(boxes) >= 3 and edges:
        anchors.append({'id': boxes[0]['id'], 'type': 'diagram',
                        'nodes': len(boxes), 'connectors': len(edges)})
    return anchors


def _declared_carrier(page):
    d = page.get('design') or {}
    return d.get('carrier') if isinstance(d, dict) else None


def _declared_anchor(page):
    d = page.get('design') or {}
    return d.get('anchor') if isinstance(d, dict) else None


def normalize_motif(value):
    """Validate a deck-level motif token; returns a normalized copy."""
    if value is None:
        return None
    if not isinstance(value, dict) or set(value) - set(DEFAULT_MOTIF):
        raise ValueError('motif 含未知字段；允许 ' + ', '.join(sorted(DEFAULT_MOTIF)))
    out = {k: (v if k in ('type_scale', 'bands') else v) for k, v in value.items()}
    if 'frame' in out and (not isinstance(out['frame'], list) or len(out['frame']) != 2 or
                           any(type(v) not in (int, float) or v <= 0 for v in out['frame'])):
        raise ValueError('motif.frame 须为 [宽, 高] 正数')
    if 'origin' in out and (not isinstance(out['origin'], list) or len(out['origin']) != 2 or
                            any(type(v) not in (int, float) for v in out['origin'])):
        raise ValueError('motif.origin 须为 [x, y]')
    if 'bands' in out:
        bands = out['bands']
        if not isinstance(bands, dict) or set(bands) != set(BAND_KEYS):
            raise ValueError('motif.bands 须含 ' + ', '.join(BAND_KEYS))
        for key, box in bands.items():
            if not isinstance(box, list) or len(box) != 4 or any(type(v) not in (int, float) for v in box):
                raise ValueError('motif.bands.' + key + ' 须为 [x, y, w, h]')
    if 'type_scale' in out:
        sc = out['type_scale']
        if not isinstance(sc, dict) or set(sc) - set(DEFAULT_MOTIF['type_scale']):
            raise ValueError('motif.type_scale 含未知角色')
        for key, size in sc.items():
            if type(size) not in (int, float) or not 10 <= size <= 160:
                raise ValueError('motif.type_scale.' + key + ' 须为 10–160')
    for key in ('page_number', 'header_rule'):
        if key in out and type(out[key]) is not bool:
            raise ValueError('motif.' + key + ' 须为布尔值')
    # merge with defaults so callers can specify a partial motif
    merged = dict(DEFAULT_MOTIF)
    merged.update(out)
    merged['bands'] = dict(DEFAULT_MOTIF['bands'], **out.get('bands', {}))
    merged['type_scale'] = dict(DEFAULT_MOTIF['type_scale'], **out.get('type_scale', {}))
    return merged


def _bbox(nodes, kinds=None):
    pts = [n['box'] for n in nodes if kinds is None or n['kind'] in kinds]
    if not pts:
        return None
    x = min(p[0] for p in pts); y = min(p[1] for p in pts)
    r = max(p[0] + p[2] for p in pts); b = max(p[1] + p[3] for p in pts)
    return [round(x, 1), round(y, 1), round(r - x, 1), round(b - y, 1)]


def motif_issues(scene, motif=None):
    """Check one content page actually uses the declared motif (root cause 2)."""
    motif = motif or DEFAULT_MOTIF
    role = page_role(scene)
    if role in ('cover', 'ending', 'section'):
        return []  # these may intentionally break the grid
    nodes = scene['nodes']
    origin = motif.get('origin', DEFAULT_MOTIF['origin'])
    band = motif.get('bands', DEFAULT_MOTIF['bands'])['body']
    issues = []
    # Bounding box of substantive content should live inside the body band with
    # a tolerant margin. This catches pages that invent their own coordinates.
    all_boxes = [n['box'] for n in _body_for_grid(nodes)]
    if all_boxes:
        left = min(b[0] for b in all_boxes); top = min(b[1] for b in all_boxes)
        if abs(left - origin[0]) > 28 and left < band[0] - 60:
            issues.append({'code': 'motif-origin-drift', 'severity': 'blocking',
                           'message': scene['id'] + ' 正文起点偏离母题网格，须复用统一版式骨架',
                           'evidence': {'declared_origin': origin, 'actual_left': round(left, 1)}})
        body_bottom = band[1] + band[3]
        if top < band[1] - 96:
            issues.append({'code': 'motif-band-drift', 'severity': 'blocking',
                           'message': scene['id'] + ' 主体落在标题带内，未使用母题正文带',
                           'evidence': {'body_band': band, 'actual_top': round(top, 1)}})
    if motif.get('header_rule') and not any('header-rule' in n['id'] for n in nodes):
        issues.append({'code': 'motif-header-missing', 'severity': 'review',
                       'message': scene['id'] + ' 缺少母题页眉细线', 'evidence': {}})
    if motif.get('page_number') and not any('page-number' in n['id'] or '.furniture.page' in n['id'] for n in nodes):
        issues.append({'code': 'motif-page-number-missing', 'severity': 'review',
                       'message': scene['id'] + ' 缺少母题页码', 'evidence': {}})
    return issues


def _body_for_grid(nodes):
    out = []
    for n in nodes:
        if n.get('decorative') or n['kind'] in ('line', 'vector') or '.furniture.' in n['id']:
            continue
        name = _local(n['id'])
        if name in STRUCTURAL_TEXT or name in ('header-rule', 'page-number', 'footer'):
            continue
        out.append(n)
    return out


def scene_discipline(scene, motif=None):
    """All discipline checks for one compiled scene.

    ``severity='blocking'`` items are only produced by structural contracts;
    aesthetic judgements remain in ``design_risks`` as review cues.
    """
    motif = motif or DEFAULT_MOTIF
    role = page_role(scene)
    issues = empty_frame_issues(scene)  # grid-free: an unexplained box is wrong on any page
    if role in ('cover', 'ending', 'section'):
        return issues
    mix = carrier_mix(scene['nodes'], motif)
    declared = _declared_carrier(scene)
    # Contract 1: a declared graphic carrier must be actually present, and a
    # text-only content page without a graphic is only allowed when its visual
    # kind is an explicit, justified text exception.
    if declared == 'graphic' and mix['graphic'] == 0:
        detail = '；图标只作标识，' if mix['icons'] else '；'
        if mix['label_panels']:
            detail += '只放了名称的面板'
        else:
            detail += '小图标或文字卡片背景'
        issues.append({'code': 'carrier-unfulfilled', 'severity': 'blocking',
                       'message': scene['id'] + ' 声明图形载体但画面无达到正文尺度的 path/chart/table/image 对象或节点连线图' + detail + '不计为图形载体',
                       'evidence': mix})
    elif declared is None and mix['total'] >= 4 and mix['graphic'] == 0:
        vk = ((scene.get('design') or {}).get('visual') or {}).get('kind')
        basis = ((scene.get('design') or {}).get('visual') or {}).get('basis')
        if vk != 'text' or not isinstance(basis, str) or not basis.strip():
            issues.append({'code': 'carrier-text-default', 'severity': 'blocking',
                           'message': scene['id'] + ' 正文页全部由文字承载，须声明 visual.kind=text 的具体 basis，或补入真实图形载体',
                           'evidence': mix})
    # Contract 4: every content page needs one real display anchor.
    anchors = anchor_profile(scene['nodes'], motif)
    declared_anchor = _declared_anchor(scene)
    if declared_anchor and declared_anchor not in [a['id'] for a in anchors]:
        issues.append({'code': 'anchor-unfulfilled', 'severity': 'blocking',
                       'message': scene['id'] + ' 声明的视觉锚点未在画面形成 display 级对象',
                       'evidence': {'declared': declared_anchor, 'found': anchors}})
    elif not declared_anchor and not anchors:
        issues.append({'code': 'anchor-missing', 'severity': 'blocking',
                       'message': scene['id'] + ' 缺少 display 级视觉锚点（真实数值/关键词/主图），编号标签不计入',
                       'evidence': {'graphic': mix['graphic_ids'], 'text_count': mix['text']}})
    issues += motif_issues(scene, motif)
    issues += type_floor_issues(scene)
    return issues


def deck_discipline(scenes, motif=None, strict=False):
    """Aggregate discipline findings with severity chosen by ``strict``.

    Default (``strict=False``): nothing is blocking -- all findings are review
    cues, preserving the project's 'risks never sign off aesthetics' contract.
    With ``strict=True`` the structural codes above become blocking errors.
    """
    motif = normalize_motif(motif) if motif else DEFAULT_MOTIF
    found = []
    for scene in scenes:
        for issue in scene_discipline(scene, motif):
            found.append(dict(issue, page=scene['id']))
    # Consecutive text-only pages: title/number changes do not excuse a flat
    # rhythm. Reuse carrier composition, not geometry fingerprints.
    mixes = [carrier_mix(s['nodes'], motif) for s in scenes]
    for i in range(len(scenes) - 2):
        group = scenes[i:i + 3]
        if any(page_role(s) in ('cover', 'ending', 'section') for s in group):
            continue
        gm = mixes[i:i + 3]
        if all(m['total'] >= 4 and m['graphic'] == 0 and m['text_ratio'] >= 0.8 for m in gm):
            found.append({'code': 'carrier-flat-sequence', 'severity': 'blocking',
                          'message': group[0]['id'] + '–' + group[-1]['id'] + ' 连续三页无图形载体，须重选至少一页的真实表达载体',
                          'page': group[0]['id'], 'evidence': {'pages': [s['id'] for s in group]}})
    # Three consecutive content pages with the same carrier geometry read as one page
    # with three titles. Repetition is legitimate for genuinely comparable items, so a
    # page may justify it with design.repeat_basis; otherwise it blocks under strict.
    from .design_risks import composition_fingerprint
    for i in range(len(scenes) - 2):
        group = scenes[i:i + 3]
        if any(page_role(s) in ('cover', 'ending', 'section') for s in group):
            continue
        fingerprints = [composition_fingerprint(s) for s in group]
        if not fingerprints[0] or fingerprints[0] != fingerprints[1] or fingerprints[1] != fingerprints[2]:
            continue
        if any(((s.get('design') or {}).get('repeat_basis')) for s in group):
            continue
        found.append({'code': 'composition-repeated', 'severity': 'blocking',
                      'message': group[0]['id'] + '–' + group[-1]['id'] + ' 连续三页构图相同（只换标题/编号）；按各页任务重选主体，或在 design.repeat_basis 写明可比的依据',
                      'page': group[0]['id'], 'evidence': {'pages': [s['id'] for s in group]}})
    if strict:
        return [f for f in found if f['severity'] == 'blocking']
    return []


def gate_errors(scenes, motif=None, units=None, outline_text=None):
    """Hard errors for the generation gate. Kept separate from review warnings.

    ``units``/``outline_text`` come from the manuscript; supply them to include the
    image plan (which pages the host must get images for).
    """
    issues = deck_discipline(scenes, motif=motif, strict=True)
    issues += [i for i in image_issues(scenes, units, outline_text) if i['severity'] == 'blocking']
    return [i['page'] + ': ' + i['code'] + ' — ' + i['message'] for i in issues]

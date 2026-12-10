"""Deterministic, uncropped candidate overview + originals + stable chat options.

Pillow is imported only when packaging actual candidate images. No browser, host
callback, screenshot, clipboard or image-generation service is required.
"""
import hashlib
from io import BytesIO
import json
import math
from pathlib import Path


def validate_style_selection(raw, required=False):
    """Verify a model-authored top-three selection, not the truth of its scores."""
    selection = raw.get('selection')
    if selection is None:
        if required:
            raise ValueError('Missing model-authored manuscript-top3 selection')
        return {}
    if not isinstance(selection, dict) or selection.get('method') != 'manuscript-top3':
        raise ValueError('selection.method must be manuscript-top3')
    if not isinstance(selection.get('basis'), str) or not selection['basis'].strip():
        raise ValueError('Selection must identify current manuscript/context evidence')
    pool = selection.get('pool')
    if not isinstance(pool, list) or len(pool) < 4:
        raise ValueError('Assess more than three styles before selecting the top three')
    ids, names, signatures = set(), set(), set()
    for item in pool:
        for key in ('id', 'name', 'reason'):
            if not isinstance(item.get(key), str) or not item[key].strip():
                raise ValueError('Each assessed style needs id, name and a specific reason')
        if item['id'] in ids or item['name'] in names:
            raise ValueError('Duplicate assessed style ID or name')
        ids.add(item['id']); names.add(item['name'])
        if type(item.get('eligible')) is not bool:
            raise ValueError('Each style needs an explicit hard-constraint eligibility decision')
        confidence = item.get('confidence')
        if type(confidence) not in (int, float) or not math.isfinite(confidence) or not 0 <= confidence <= 1:
            raise ValueError('Style confidence must be a finite model estimate between zero and one')
        evidence = item.get('evidence')
        if not isinstance(evidence, list) or not evidence or any(not isinstance(s,str) or not s.strip() for s in evidence):
            raise ValueError('Each style needs concrete manuscript/context evidence')
        visual = item.get('visual')
        keys = ('typography', 'composition', 'palette', 'semantic_graphics')
        if not isinstance(visual, dict) or any(not isinstance(visual.get(k),str) or not visual[k].strip() for k in keys):
            raise ValueError('A style must describe type, composition, palette and semantic graphics')
        signature = tuple(''.join(visual[k].lower().split()) for k in keys)
        if item['eligible']:
            if signature in signatures:
                raise ValueError('Eligible styles repeat the same visual signature; deduplicate first')
            signatures.add(signature)
        risks = item.get('uncertainties', [])
        if not isinstance(risks, list) or any(not isinstance(s,str) for s in risks):
            raise ValueError('uncertainties must be a list of short assessment notes')
    eligible = [item for item in pool if item['eligible']]
    if len(eligible) < 3:
        raise ValueError('Fewer than three eligible distinct styles; revise the candidate pool')
    # Stable ordering resolves equal model estimates by the recorded pool order.
    top = sorted(eligible, key=lambda item: item['confidence'], reverse=True)[:3]
    candidates = raw.get('candidates', [])
    if [c.get('style_id') for c in candidates] != [item['id'] for item in top]:
        raise ValueError('Displayed candidates must be the three highest-confidence eligible styles in order')
    for candidate, assessed in zip(candidates, top):
        if candidate.get('name') != assessed['name']:
            raise ValueError('Candidate name does not match its ranked style ID')
        concept = candidate.get('concept', {})
        if not isinstance(concept, dict):
            raise ValueError('Sample concept must be an object')
        for key in ('message', 'primary_visual', 'text_replaced', 'composition', 'distinctiveness'):
            if not isinstance(concept.get(key), str) or not concept[key].strip():
                raise ValueError('Each displayed sample needs a concrete visual concept: ' + key)
        review = candidate.get('sample_review', {})
        if not isinstance(review, dict):
            raise ValueError('Sample review must be an object')
        for key in ('graphic_reading', 'hierarchy', 'simplification'):
            if not isinstance(review.get(key), str) or not review[key].strip():
                raise ValueError('Inspect each actual sample before recommending it: ' + key)
        if review.get('unresolved') != []:
            raise ValueError('Resolve sample defects before offering a ranked direction')
    return {item['id']: dict(item, rank=index+1) for index,item in enumerate(top)}


def option_label(index):
    """Excel-style labels also keep the optional full catalog unambiguous."""
    label = ''
    index += 1
    while index:
        index, remainder = divmod(index - 1, 26)
        label = chr(65 + remainder) + label
    return label


def image_info(data):
    from PIL import Image, ImageOps
    with Image.open(BytesIO(data)) as source:
        if source.format not in ('PNG', 'JPEG', 'WEBP'):
            raise ValueError('Candidate must be a decodable PNG, JPEG or WebP')
        source.load()  # Detect truncated/corrupt bytes, not just a valid header.
        fmt = source.format
        image = ImageOps.exif_transpose(source).convert('RGBA')
    return image, {"PNG": '.png', "JPEG": '.jpg', "WEBP": '.webp'}[fmt]


def _fonts(font_path=None):
    from PIL import ImageFont
    candidates = ([str(font_path)] if font_path else []) + [
        '/System/Library/Fonts/PingFang.ttc',
        '/System/Library/Fonts/STHeiti Light.ttc',
        '/System/Library/Fonts/Supplemental/Arial Unicode.ttf',
        'C:/Windows/Fonts/msyh.ttc',
        '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',
        '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc',
    ]
    for path in candidates:
        if Path(path).is_file():
            try:
                ImageFont.truetype(path, 28)
                return lambda size: ImageFont.truetype(path, size), True
            except OSError:
                pass
    if font_path:
        raise ValueError('Unable to load requested overview font: ' + str(font_path))
    # Never emit unreadable Chinese tofu. A/B/C stay visible; names and summaries
    # are supplied in Unicode HTML, manifest and the agent's chat message.
    try:
        ImageFont.truetype('DejaVuSans.ttf', 28)
        return lambda size: ImageFont.truetype('DejaVuSans.ttf', size), False
    except OSError:
        return lambda size: ImageFont.load_default(), False


def wrap_text(text, font, width):
    """Wrap every character without ellipsis or clipping, including long names."""
    lines, line = [], ''
    for char in text:
        if char == '\n':
            lines.append(line)
            line = ''
        elif line and font.getlength(line + char) > width:
            lines.append(line)
            line = char
        else:
            line += char
    return lines + [line]


def package_candidates(entries, output_html, page, canvas=(16, 9), font_path=None):
    from PIL import Image, ImageDraw, ImageOps
    if not 1 <= len(entries) <= 3:
        raise ValueError('Package one to three actual candidate images')
    cw, ch = canvas
    if not (0.25 <= cw / ch <= 4):
        raise ValueError('Canvas ratio must be between 1:4 and 4:1')
    output_html = Path(output_html)
    assets = output_html.parent / (output_html.stem + '-assets')
    overview = output_html.with_suffix('.png')
    manifest_path = output_html.with_suffix('.choices.json')
    if output_html.suffix.lower() != '.html':
        raise ValueError('--output must be an .html path')
    decoded = [image_info(entry['_image_bytes']) for entry in entries]
    targets = [output_html, overview, manifest_path] + [
        assets / (option_label(i) + ext) for i, (_, ext) in enumerate(decoded)]
    inputs = {Path(e['_source_path']).resolve() for e in entries if e.get('_source_path')}
    if any(p.resolve() in inputs for p in targets):
        raise ValueError('Output would overwrite an original candidate; choose another output name')
    assets.mkdir(parents=True, exist_ok=True)
    font, cjk = _fonts(font_path)
    count, gap, margin, card_w = len(entries), 24, 48, 800
    inner_w = card_w - 48
    # One common frame; letterbox every source using contain, never cover/crop.
    frame_w, frame_h = inner_w, round(inner_w * ch / cw)
    name_font, detail_font = font(30), font(23)
    titles = [wrap_text(option_label(i) + '  ' + e['name'] if cjk else 'Direction ' + option_label(i),
                        name_font, inner_w - 120) for i, e in enumerate(entries)]
    descriptions = [wrap_text(e['assessment']['reason'] if e.get('assessment') else e.get('summary', ''), detail_font, inner_w) if cjk else [] for e in entries]
    name_h = max(len(lines) for lines in titles) * 42
    detail_h = max((len(lines) for lines in descriptions), default=0) * 34
    card_h = 24 + name_h + 14 + 28 + 20 + frame_h + 20 + detail_h + 24
    board_w, board_h = margin * 2 + count * card_w + (count - 1) * gap, 142 + card_h + 112
    board = Image.new('RGB', (board_w, board_h), '#f5f6f8')
    draw = ImageDraw.Draw(board)
    draw.text((margin, 30), '同一页内容，不同视觉表达' if cjk else 'SAME CONTENT / DIFFERENT DIRECTIONS',
              font=font(38), fill='#1d2b3c')
    draw.text((margin, 90), ('正文样板 · ' + page + ' · 每张保留完整画幅') if cjk else 'Full slide previews / ' + page,
              font=font(23), fill='#596779')
    directions = []
    for i, (entry, (image, ext)) in enumerate(zip(entries, decoded)):
        label = option_label(i)
        original = assets / (label + ext)
        original.write_bytes(entry['_image_bytes'])  # Preserve full-resolution exact bytes.
        left, top = margin + i * (card_w + gap), 142
        draw.rounded_rectangle((left, top, left + card_w, top + card_h), radius=12,
                               fill='#ffffff', outline='#dde3eb', width=2)
        x, y = left + 24, top + 24
        for line in titles[i]:
            draw.text((x, y), line, font=name_font, fill='#223148')
            y += 42
        if entry.get('recommended'):
            draw.rounded_rectangle((left + card_w - 126, top + 26, left + card_w - 24, top + 66),
                                   radius=6, fill='#edf3ff')
            draw.text((left + card_w - 114, top + 31), '推荐' if cjk else 'Pick', font=detail_font, fill='#2855a2')
        kind = entry['_render_label'] if cjk else entry.get('_render_kind', 'preview')
        for line in wrap_text(kind, font(19), inner_w):
            draw.text((x, top + 24 + name_h + 12), line, font=font(19), fill='#67758a')
        fy = top + 24 + name_h + 14 + 28 + 20
        draw.rectangle((x, fy, x + frame_w, fy + frame_h), fill='#eef0f3')
        fitted = ImageOps.contain(image, (frame_w, frame_h), Image.Resampling.LANCZOS)
        px, py = x + (frame_w - fitted.width) // 2, fy + (frame_h - fitted.height) // 2
        board.paste(fitted, (px, py), fitted)
        sy = fy + frame_h + 20
        for line in descriptions[i]:
            draw.text((x, sy), line, font=detail_font, fill='#596779')
            sy += 34
        directions.append({
            'label': label, 'id': entry['id'], 'name': entry['name'],
            'summary': entry.get('summary', ''), 'recommended': bool(entry.get('recommended')),
            'render_kind': entry.get('_render_kind'), 'render_label': entry['_render_label'],
            'assessment': entry.get('assessment'),
            'concept': entry.get('concept'), 'sample_review': entry.get('sample_review'),
            'original': original.relative_to(output_html.parent).as_posix(),
            'sha256': hashlib.sha256(entry['_image_bytes']).hexdigest(),
            'frame': [x, fy, frame_w, frame_h],
            'placement': [px, py, fitted.width, fitted.height],
        })
    footer = ('请在对话中回复 A / B / C，或说想如何组合、调整。也可上传模板或描述偏好。'
              if cjk else 'Reply in chat with ' + ' / '.join(d['label'] for d in directions) + '; custom references are welcome.')
    if cjk:
        footer = footer.replace('A / B / C', ' / '.join(d['label'] for d in directions))
    for i, line in enumerate(wrap_text(footer, detail_font, board_w - 2 * margin)):
        draw.text((margin, board_h - 76 + i * 30), line, font=detail_font, fill='#4e5e73')
    board.save(overview)
    # Reopen the actual export, check each full image placement, and originals.
    with Image.open(overview) as check:
        check.load()
        if check.size != (board_w, board_h):
            raise ValueError('Overview export dimensions mismatch')
    for direction in directions:
        x, y, w, h = direction['placement']
        fx, fy, fw, fh = direction['frame']
        if not (fx <= x and fy <= y and x + w <= fx + fw and y + h <= fy + fh):
            raise ValueError('Candidate would be clipped in overview')
        if hashlib.sha256((output_html.parent / direction['original']).read_bytes()).hexdigest() != direction['sha256']:
            raise ValueError('Original image copy mismatch')
    prompt = '请在对话中回复 ' + '、'.join(d['label'] for d in directions) + '，也可以组合不同方向、提出修改，或上传喜欢的模板与文字描述。'
    manifest = {'page': page, 'overview': overview.name, 'canvas': [cw, ch],
                'board_size': [board_w, board_h], 'cjk_font': cjk,
                'directions': directions, 'reply_prompt': prompt,
                'selection_transport': 'chat-reply', 'selected': None,
                'style_selection': entries[0].get('_selection'),
                'confidence_scope': 'model self-assessment for ranking, not a calibrated success probability'}
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')
    return manifest

import sys, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from easy_ppt.visual_discipline import (
    carrier_mix, anchor_profile, scene_discipline, deck_discipline,
    gate_errors, normalize_motif, page_role, DEFAULT_MOTIF,
)


def title(role='title'):
    return {'id': 'P1.canvas.title', 'kind': 'text', 'text': '标题', 'box': [64, 44, 1000, 60], 'size': 44, 'text_role': 'title'}


def content_page(pid='P1', nodes=None, design=None, role='content'):
    return {'id': pid, 'role': role, 'page_style': {'page_role': role},
            'design': design or {}, 'nodes': nodes or []}


class VisualDisciplineTests(unittest.TestCase):
    def test_normalize_motif_merges_partial_and_rejects_bad(self):
        m = normalize_motif({'type_scale': {'display': 96}})
        self.assertEqual(m['type_scale']['display'], 96)
        self.assertEqual(m['type_scale']['body'], DEFAULT_MOTIF['type_scale']['body'])
        self.assertEqual(set(m['bands']), set(DEFAULT_MOTIF['bands']))
        with self.assertRaises(ValueError):
            normalize_motif({'bad_key': 1})
        with self.assertRaises(ValueError):
            normalize_motif({'type_scale': {'display': 999}})
        with self.assertRaises(ValueError):
            normalize_motif({'bands': {'only_one': [0, 0, 1, 1]}})

    def test_carrier_mix_counts_native_diagram_not_text_wall(self):
        nodes = [title(),
                 {'id': 'P1.canvas.n0', 'kind': 'shape', 'box': [64, 180, 300, 80]},
                 {'id': 'P1.canvas.n1', 'kind': 'shape', 'box': [400, 180, 300, 80]},
                 {'id': 'P1.canvas.n2', 'kind': 'shape', 'box': [740, 180, 300, 80]},
                 {'id': 'P1.canvas.e0', 'kind': 'line', 'box': [364, 220, 36, 40], 'arrow': True},
                 {'id': 'P1.canvas.l0', 'kind': 'text', 'text': '标签', 'box': [64, 190, 280, 40], 'size': 20},
                 {'id': 'P1.canvas.l1', 'kind': 'text', 'text': '标签', 'box': [400, 190, 280, 40], 'size': 20}]
        mix = carrier_mix(nodes)
        self.assertGreaterEqual(mix['graphic'], 4)
        self.assertLess(mix['text_ratio'], 0.6)

    def test_text_wall_page_is_blocked_and_reports_reasons(self):
        nodes = [title()] + [
            {'id': 'P1.canvas.n%d' % i, 'kind': 'text', 'text': '说明%d' % i,
             'box': [64 + i * 280, 200, 260, 200], 'size': 20} for i in range(4)]
        page = content_page(nodes=nodes)
        codes = {i['code'] for i in scene_discipline(page)}
        self.assertIn('carrier-text-default', codes)
        self.assertIn('anchor-missing', codes)

    def test_text_basis_excuses_carrier_but_not_anchor(self):
        nodes = [title()] + [
            {'id': 'P1.canvas.n%d' % i, 'kind': 'text', 'text': '说明%d' % i,
             'box': [64 + i * 280, 200, 260, 200], 'size': 20} for i in range(4)]
        design = {'visual': {'kind': 'text', 'basis': '无真实关系的密集参考，逐字保留'}}
        codes = {i['code'] for i in scene_discipline(content_page(nodes=nodes, design=design))}
        self.assertNotIn('carrier-text-default', codes)
        self.assertIn('anchor-missing', codes)

    def test_anchor_display_number_and_graphic_both_qualify(self):
        num = {'id': 'P1.canvas.big', 'kind': 'text', 'text': '34',
               'box': [64, 200, 300, 300], 'size': 96, 'text_role': 'display'}
        self.assertTrue(any(a['type'] == 'display' for a in anchor_profile([title(), num])))
        chart = {'id': 'P1.canvas.chart', 'kind': 'chart', 'box': [200, 180, 800, 420]}
        self.assertTrue(any(a['type'] == 'graphic' for a in anchor_profile([title(), chart])))

    def test_marker_number_is_not_an_anchor(self):
        marker = {'id': 'P1.canvas.marker', 'kind': 'text', 'text': '01',
                  'box': [64, 200, 200, 60], 'size': 30, 'text_role': 'marker'}
        self.assertEqual(anchor_profile([title(), marker]), [])

    def test_declared_anchor_must_actually_land(self):
        nodes = [title(), {'id': 'P1.canvas.chart', 'kind': 'chart', 'box': [200, 180, 800, 420]}]
        design = {'anchor': 'P1.canvas.phantom'}
        codes = {i['code'] for i in scene_discipline(content_page(nodes=nodes, design=design))}
        self.assertIn('anchor-unfulfilled', codes)

    def test_declared_graphic_carrier_unfulfilled_when_only_text(self):
        nodes = [title()] + [{'id': 'P1.canvas.n%d' % i, 'kind': 'text', 'text': 'x',
                              'box': [64 + i * 280, 200, 260, 200], 'size': 20} for i in range(4)]
        codes = {i['code'] for i in scene_discipline(content_page(nodes=nodes, design={'carrier': 'graphic'}))}
        self.assertIn('carrier-unfulfilled', codes)

    def test_cover_ending_section_are_exempt(self):
        for role in ('cover', 'ending', 'section'):
            self.assertEqual(scene_discipline(content_page(nodes=[title()], role=role)), [])

    def test_default_mode_never_blocks_but_strict_does(self):
        nodes = [title()] + [{'id': 'P1.canvas.n%d' % i, 'kind': 'text', 'text': 'x',
                              'box': [64 + i * 280, 200, 260, 200], 'size': 20} for i in range(4)]
        pages = [content_page(pid='P%d' % i, nodes=[dict(n, id=n['id'].replace('P1', 'P%d' % i)) for n in nodes]) for i in (1, 2, 3)]
        self.assertEqual(deck_discipline(pages, strict=False), [])
        errors = deck_discipline(pages, strict=True)
        self.assertTrue(any(e['code'] == 'carrier-flat-sequence' for e in errors))
        self.assertTrue(all(e['severity'] == 'blocking' for e in errors))

    def test_gate_errors_returns_readable_messages(self):
        nodes = [title()] + [{'id': 'P1.canvas.n%d' % i, 'kind': 'text', 'text': 'x',
                              'box': [64 + i * 280, 200, 260, 200], 'size': 20} for i in range(4)]
        errors = gate_errors([content_page(nodes=nodes)])
        self.assertTrue(any('P1:' in e and 'anchor' in e for e in errors))

    def test_page_role_reads_compiled_page_style(self):
        self.assertEqual(page_role({'page_style': {'page_role': 'ending'}}), 'ending')
        self.assertEqual(page_role({'design': {'role': 'cover'}}), 'cover')
        self.assertEqual(page_role({}), 'content')

    # --- loopholes observed in a real deck: icon+text lists and card panels passed as graphic ---

    def icon_list(self, pid='P1'):
        nodes = [title()]
        for i in range(4):
            nodes.append({'id': pid + '.canvas.i%d' % i, 'kind': 'vector', 'box': [410, 180 + i * 108, 64, 43]})
            nodes.append({'id': pid + '.canvas.x%d' % i, 'kind': 'text', 'text': '要点说明%d' % i,
                          'box': [512, 173 + i * 100, 691, 79], 'size': 20})
        return nodes

    def test_bullet_sized_icons_are_not_graphic_carriers(self):
        mix = carrier_mix(self.icon_list())
        self.assertEqual(mix['graphic'], 0)
        self.assertEqual(len(mix['below_scale']), 4)
        codes = {i['code'] for i in scene_discipline(content_page(nodes=self.icon_list()))}
        self.assertIn('carrier-text-default', codes)
        self.assertIn('carrier-unfulfilled', {i['code'] for i in scene_discipline(content_page(nodes=self.icon_list(), design={'carrier': 'graphic'}))})

    def test_large_vector_still_counts_as_carrier(self):
        nodes = [title(), {'id': 'P1.canvas.figure', 'kind': 'vector', 'box': [64, 180, 520, 300]},
                 {'id': 'P1.canvas.x', 'kind': 'text', 'text': '说明', 'box': [640, 200, 500, 200], 'size': 20}]
        self.assertGreaterEqual(carrier_mix(nodes)['graphic'], 1)

    def test_text_hosting_panels_without_connectors_are_containers(self):
        nodes = [title()]
        for i in range(3):
            nodes.append({'id': 'P1.canvas.card%d' % i, 'kind': 'shape', 'box': [64 + i * 388, 190, 360, 220], 'fill': 'panel'})
            nodes.append({'id': 'P1.canvas.t%d' % i, 'kind': 'text', 'text': '卡片文字%d' % i, 'box': [84 + i * 388, 210, 320, 180], 'size': 20})
        self.assertEqual(carrier_mix(nodes)['graphic'], 0)
        codes = {i['code'] for i in scene_discipline(content_page(nodes=nodes))}
        self.assertIn('carrier-text-default', codes)

    def test_repeated_composition_blocks_unless_justified(self):
        def page(pid, extra=None):
            design = dict({'message': 'x', 'layout': 'authored', 'visual': {'kind': 'authored'}}, **(extra or {}))
            nodes = [dict(n, id=n['id'].replace('P1', pid)) for n in self.icon_list(pid)]
            return content_page(pid, nodes, design)
        pages = [page('P%d' % i) for i in (1, 2, 3)]
        self.assertTrue(any(e['code'] == 'composition-repeated' for e in deck_discipline(pages, strict=True)))
        justified = [page('P%d' % i, {'repeat_basis': '三个连续阶段确属可比'} if i == 2 else None) for i in (1, 2, 3)]
        self.assertFalse(any(e['code'] == 'composition-repeated' for e in deck_discipline(justified, strict=True)))
        varied = [page('P1'), page('P2'), content_page('P3', [title()])]
        self.assertFalse(any(e['code'] == 'composition-repeated' for e in deck_discipline(varied, strict=True)))

    def test_type_below_deck_scale_is_blocked_but_structural_text_exempt(self):
        style = {'page_role': 'content', 'title_px': 40, 'body_px': 22, 'label_px': 26}
        nodes = [title(),
                 {'id': 'P1.canvas.big', 'kind': 'text', 'text': '34', 'text_role': 'display', 'box': [64, 200, 300, 120], 'size': 96},
                 {'id': 'P1.canvas.body', 'kind': 'text', 'text': '说明', 'box': [400, 200, 500, 60], 'size': 18},
                 {'id': 'P1.canvas.small', 'kind': 'text', 'text': '说明', 'box': [400, 280, 500, 60], 'size': 20},
                 {'id': 'P1.furniture.page', 'kind': 'text', 'text': 'P1', 'box': [1128, 688, 88, 28], 'size': 16},
                 {'id': 'P1.canvas.note', 'kind': 'text', 'text': '注', 'text_role': 'caption', 'box': [400, 360, 500, 40], 'size': 14}]
        def scene():
            s = content_page(nodes=nodes); s['page_style'] = style; return s
        issues = [i for i in scene_discipline(scene()) if i['code'] == 'type-undersized']
        self.assertEqual([i['evidence']['size'] for i in issues], [18])
        nodes[2]['size'] = 19  # 19 >= 0.85*22
        self.assertFalse([i for i in scene_discipline(scene()) if i['code'] == 'type-undersized'])

    def test_engine_footer_satisfies_the_page_number_contract(self):
        nodes = [title(), {'id': 'P1.furniture.page', 'kind': 'text', 'text': 'P1', 'box': [1128, 688, 88, 28], 'size': 16}]
        codes = {i['code'] for i in scene_discipline(content_page(nodes=nodes))}
        self.assertNotIn('motif-page-number-missing', codes)
        self.assertNotIn('motif-band-drift', codes)

    def test_review_cues_do_not_call_a_wired_diagram_a_text_wall(self):
        from easy_ppt.design_risks import scene_risks
        nodes = [title()]
        for i in range(3):
            nodes.append({'id': 'P1.canvas.src%d' % i, 'kind': 'shape', 'box': [64 + i * 300, 180, 240, 80]})
            nodes.append({'id': 'P1.canvas.lbl%d' % i, 'kind': 'text', 'text': '渠道需求', 'box': [64 + i * 300, 200, 240, 40], 'size': 26})
        nodes.append({'id': 'P1.canvas.e0', 'kind': 'line', 'box': [304, 220, 60, 0], 'arrow': True})
        scene = content_page(nodes=nodes)
        scene['edges'] = [{'from': 'canvas.src0', 'to': 'canvas.src1', 'object': 'P1.canvas.e0'}]
        codes = {r['code'] for r in scene_risks(scene)}
        self.assertNotIn('text-wall', codes)
        self.assertNotIn('flat-hierarchy', codes)

    def scaled_icon_page(self, pid='P1'):
        # The 3.9.0 deck passed strict by scaling one icon per page just past the 2% floor.
        nodes = [title(), {'id': pid + '.canvas.hero', 'kind': 'vector', 'icon': 'workflow', 'box': [77, 360, 154, 94]}]
        nodes += [{'id': pid + '.canvas.x%d' % i, 'kind': 'text', 'text': '要点说明%d' % i,
                   'box': [300, 190 + i * 90, 800, 70], 'size': 20} for i in range(4)]
        return nodes

    def test_icon_never_counts_as_a_carrier_whatever_its_size(self):
        mix = carrier_mix(self.scaled_icon_page())
        self.assertEqual(mix['graphic'], 0)
        self.assertEqual(mix['icons'], ['P1.canvas.hero'])
        design = {'carrier': 'graphic', 'anchor': 'P1.canvas.x0'}
        codes = {i['code'] for i in scene_discipline(content_page(nodes=self.scaled_icon_page(), design=design))}
        self.assertIn('carrier-unfulfilled', codes)
        # The review cues agree with the gate instead of calling the page graphic-rich.
        from easy_ppt.design_risks import scene_risks
        self.assertIn('text-wall', {r['code'] for r in scene_risks(content_page(nodes=self.scaled_icon_page()))})

    def test_panel_counts_only_when_it_holds_content(self):
        def page(text):
            nodes = [title(), {'id': 'P1.canvas.card', 'kind': 'shape', 'box': [512, 202, 320, 101], 'fill': 'E8EDF7'},
                     {'id': 'P1.canvas.card-label', 'kind': 'text', 'text': text, 'box': [522, 230, 300, 40], 'size': 24}]
            return nodes
        self.assertEqual(carrier_mix(page('产品介绍'))['graphic'], 0)
        self.assertEqual(carrier_mix(page('产品介绍'))['label_panels'], ['P1.canvas.card'])
        self.assertEqual(carrier_mix(page('向首次接触的用户介绍产品能解决什么问题'))['graphic'], 1)
        design = {'carrier': 'graphic', 'anchor': 'P1.canvas.card-label'}
        issues = scene_discipline(content_page(nodes=page('产品介绍'), design=design))
        self.assertTrue(any(i['code'] == 'carrier-unfulfilled' and '只放了名称的面板' in i['message'] for i in issues))

    def test_containers_nearly_the_page_colour_are_flagged_as_invisible(self):
        from easy_ppt.design_risks import scene_risks
        nodes = [title()]
        for i in range(2):
            nodes.append({'id': 'P1.canvas.col%d' % i, 'kind': 'shape', 'box': [64 + i * 580, 194, 512, 302], 'fill': 'E8EDF7'})
            nodes.append({'id': 'P1.canvas.col-text%d' % i, 'kind': 'text', 'text': '这里是一段足够长的说明文字，用来填满面板', 'box': [84 + i * 580, 214, 470, 200], 'size': 20})
        scene = content_page(nodes=nodes); scene['page_style']['background'] = 'F7F9FC'
        self.assertIn('faint-container', {r['code'] for r in scene_risks(scene)})
        nodes[1]['line'] = 'CCD5E3'
        self.assertNotIn('faint-container', {r['code'] for r in scene_risks(scene)})

    # --- 3.10.1 deck: a 9pt caption, an unexplained empty frame and zero images all passed --strict ---

    def test_caption_and_code_have_a_floor_too(self):
        style = {'page_role': 'content', 'title_px': 40, 'body_px': 22, 'label_px': 26}
        def scene(size):
            nodes = [title(),
                     {'id': 'P1.canvas.big', 'kind': 'text', 'text': '34', 'text_role': 'display', 'box': [64, 200, 300, 120], 'size': 96},
                     {'id': 'P1.canvas.note', 'kind': 'text', 'text': '数据来源：年度报告', 'text_role': 'caption', 'box': [400, 200, 500, 40], 'size': size}]
            s = content_page(nodes=nodes); s['page_style'] = style; return s
        self.assertEqual([i['evidence']['size'] for i in scene_discipline(scene(12)) if i['code'] == 'type-undersized'], [12])
        self.assertFalse([i for i in scene_discipline(scene(14)) if i['code'] == 'type-undersized'])

    def test_large_outline_that_holds_nothing_is_an_empty_frame(self):
        frame = {'id': 'P1.canvas.frame1', 'kind': 'vector', 'box': [794, 29, 461, 245]}  # 62,4,36,34% of the page
        label = {'id': 'P1.canvas.name', 'kind': 'text', 'text': '产品名', 'box': [896, 100, 200, 60], 'size': 24}
        for role in ('cover', 'content'):
            codes = {i['code'] for i in scene_discipline(content_page(nodes=[title(), frame], role=role))}
            self.assertIn('frame-empty', codes)
            if role == 'cover':self.assertEqual(codes, {'frame-empty'})  # checked on every page, not only content pages
            self.assertNotIn('frame-empty', {i['code'] for i in scene_discipline(content_page(nodes=[title(), frame, label], role=role))})
        marked = dict(frame, decorative=True)
        self.assertNotIn('frame-empty', {i['code'] for i in scene_discipline(content_page(nodes=[title(), marked], role='cover'))})
        small = dict(frame, id='P1.canvas.mark', box=[794, 29, 51, 51])
        self.assertNotIn('frame-empty', {i['code'] for i in scene_discipline(content_page(nodes=[title(), small], role='cover'))})
        # The real 3.10.1 cover declared the same box decorative: that is legal, so it is a
        # looking cue in the review report rather than a blocked build.
        from easy_ppt.design_risks import scene_risks
        codes = {r['code'] for r in scene_risks(content_page(nodes=[title(), marked], role='cover'))}
        self.assertEqual(codes, {'decorative-frame'})
        self.assertNotIn('decorative-frame', {r['code'] for r in scene_risks(content_page(nodes=[title(), dict(marked, fill='accent')], role='cover'))})

    def test_manuscript_image_brief_is_not_body_text(self):
        import tempfile
        from easy_ppt.contract import source_units
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'outline.md'
            path.write_text('## P1 封面\n先写清每页要讲什么。\n配图：深色底上的抽象几何插画，不含文字\n\n## P2 步骤\n- 第一步\n', encoding='utf-8')
            units = source_units(path)
        self.assertEqual(units['P1.image'], '深色底上的抽象几何插画，不含文字')
        self.assertEqual([k for k in units if k.startswith('P1.body.')], ['P1.body.1'])
        self.assertNotIn('P2.image', units)

    def test_image_plan_must_be_written_down_and_then_fulfilled(self):
        from easy_ppt.visual_discipline import image_issues
        cover = content_page('P1', [title()], role='cover')
        body = content_page('P2', [title()])
        self.assertEqual([i['code'] for i in image_issues([cover, body], {'P1.title': 'x'})], ['image-plan-missing'])
        self.assertEqual(image_issues([cover, body], None), [])  # no manuscript supplied: nothing to check
        self.assertEqual(image_issues([cover, body], {'P1.title': 'x'}, '配图：无（宿主没有生图能力）\n## P1 封面\n'), [])
        units = {'P1.image': '几何插画', 'P2.image': '无'}
        self.assertEqual([i['code'] for i in image_issues([cover, body], units)], ['image-unfulfilled'])
        bare = content_page('P1', [title(), {'id': 'P1.canvas.photo', 'kind': 'image', 'box': [0, 0, 50, 100]}], role='cover')
        # A picture nobody can trace is as blocking as a missing one; a searched one must name its URL.
        self.assertEqual([i['code'] for i in image_issues([bare, body], units)], ['image-origin-missing'])
        searched = content_page('P1', [title(), {'id': 'P1.canvas.photo', 'kind': 'image', 'box': [0, 0, 50, 100], 'origin': {'kind': 'searched'}}], role='cover')
        self.assertEqual([i['code'] for i in image_issues([searched, body], units)], ['image-origin-missing'])
        with_image = content_page('P1', [title(), {'id': 'P1.canvas.photo', 'kind': 'image', 'box': [0, 0, 50, 100],
                                                   'origin': {'kind': 'searched', 'url': 'https://example.com/a.jpg'}}], role='cover')
        self.assertEqual(image_issues([with_image, body], units), [])
        # Candidate previews are renders of this deck's own sample pages, not host pictures.
        preview = content_page('P2', [title(), {'id': 'P2.option0.preview', 'kind': 'image', 'box': [0, 0, 50, 100]}])
        self.assertEqual(image_issues([with_image, preview], units), [])
        errors = gate_errors([cover, body], units=units)
        self.assertTrue(any(e.startswith('P1: image-unfulfilled') for e in errors), errors)
        self.assertTrue(any(e.startswith('P1: image-origin-missing') for e in gate_errors([bare, body], units=units)), errors)

    def test_image_ledger_lists_origins_and_flags_a_deck_without_pictures(self):
        from easy_ppt.visual_discipline import image_ledger
        cover = content_page('P1', [title()], role='cover'); body = content_page('P2', [title()])
        none = image_ledger([cover, body], {'P1.title': 'x'}, '配图：无（宿主没有生图能力）\n## P1 封面\n')
        self.assertEqual(none['pictures'], []);self.assertIn('宿主没有生图能力', none['notice']);self.assertIn('没有配图', none['notice'])
        # Nothing said about images at all: the gate blocks, so there is no delivery notice to write.
        self.assertIsNone(image_ledger([cover, body], {'P1.title': 'x'})['notice'])
        photo = {'id': 'P1.canvas.photo', 'kind': 'image', 'box': [0, 0, 50, 100], 'path': '/tmp/style-assets/cover.png',
                 'origin': {'kind': 'generated', 'note': 'host image tool'}}
        found = image_ledger([content_page('P1', [title(), photo], role='cover'), body], {'P1.image': '几何插画'})
        self.assertEqual(found['notice'], None);self.assertEqual(found['plan']['wanted'], ['P1'])
        self.assertEqual([(p['page'], p['kind'], p['file']) for p in found['pictures']], [('P1', 'generated', 'cover.png')])


if __name__ == '__main__':
    unittest.main()

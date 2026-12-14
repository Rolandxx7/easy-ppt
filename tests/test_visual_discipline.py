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


if __name__ == '__main__':
    unittest.main()

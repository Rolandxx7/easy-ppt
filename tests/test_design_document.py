"""Exercise the unified Markdown source through real build/selection/check paths."""
import copy
import json
from contextlib import redirect_stdout, redirect_stderr
from io import StringIO
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from easy_ppt.contract import read_json, write_json
from easy_ppt.document import read_input, write_input
from build_deck import prepare, main as build_main
from check_deck import check
from confirm_style import main as confirm_main
from plan_deck import main as plan_main
from make_style_samples import main as sample_main


class DesignDocumentTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / 'outline.md').write_text('## P1 信息主次\n- 主要结论。\n- 支持依据。\n- 必要条件。\n', encoding='utf-8')
        self.source = self.root / 'style.md'
        self.raw = {'version': 3, 'outline': 'outline.md', 'style': {'language': 'editorial'},
                    'style_selection': {'status': 'pending'}, 'pages': [{'id': 'P1',
                    'points': [{'ref': n, 'label': label} for n, label in enumerate(('主要结论', '支持依据', '必要条件'), 1)],
                    'design': {'message': '主要结论与支持说明形成主次', 'layout': 'focus-left', 'focus': 1,
                               'visual': {'kind': 'text', 'basis': '以结论和必要解释表达，重点为第一项'}}}]}
        write_input(self.source, self.raw, introduction='# 本稿设计\n\n保留本段设计依据。')

    def call(self, function, args):
        output = StringIO()
        with redirect_stdout(output), redirect_stderr(output):
            code = function(list(map(str, args)))
        return code, output.getvalue()

    def authorize(self):
        code, message = self.call(confirm_main, [self.source, '--style', self.source, '--delegate',
                                                '--evidence', 'Synthetic test-only visual delegation.'])
        self.assertEqual(code, 0, message)

    def test_json_and_markdown_have_identical_compiled_scenes(self):
        legacy = self.root / 'content.json'
        write_json(legacy, self.raw)
        self.assertEqual(read_input(self.source), self.raw)
        self.assertEqual(prepare(self.source)[2:], prepare(legacy)[2:])

    def test_authorization_design_snapshot_and_file_mutation_remain_checked(self):
        deck = self.root / 'result.pptx'
        self.assertEqual(self.call(build_main, [self.source, '--output', deck, '--no-strict'])[0], 2)
        self.authorize()
        code, message = self.call(build_main, [self.source, '--output', deck, '--no-strict'])
        self.assertEqual(code, 0, message)
        self.assertTrue(check(deck, require_full=True, strict=False)['ok'])
        self.assertEqual(read_json(deck.with_suffix('.contract.json'))['input_snapshot'], read_input(self.source))
        self.assertIn('保留本段设计依据。', self.source.read_text())
        first = prepare(self.source)[3][0]['nodes']
        value = read_input(self.source)
        value['pages'][0]['design']['layout'] = 'focus-right'
        write_input(self.source, value)
        self.assertNotEqual(first, prepare(self.source)[3][0]['nodes'])
        self.assertFalse(check(deck, require_full=True, strict=False)['ok'])
        self.assertIn('保留本段设计依据。', self.source.read_text())

    def test_pending_design_and_preview_cannot_become_full_delivery(self):
        value = copy.deepcopy(self.raw)
        value['pages'][0]['design'] = {'status': 'pending'}
        write_input(self.source, value)
        self.authorize()
        deck = self.root / 'draft.pptx'
        self.assertEqual(self.call(build_main, [self.source, '--output', deck, '--no-strict'])[0], 2)
        self.assertEqual(self.call(build_main, [self.source, '--pages', '1', '--output', deck])[0], 0)
        self.assertFalse(check(deck, require_full=True, strict=False)['ok'])

    def test_duplicate_or_conflicting_sources_are_rejected(self):
        text = self.source.read_text()
        self.source.write_text(text + '\n```easy-ppt-page\n' + json.dumps(self.raw['pages'][0]) + '\n```\n')
        with self.assertRaisesRegex(ValueError, '不重复'):
            read_input(self.source)
        self.source.write_text(text.replace('"outline": "outline.md",', '"outline": "outline.md", "pages": [],'))
        with self.assertRaisesRegex(ValueError, '各自代码块'):
            read_input(self.source)

    def test_merge_rebases_assets_and_inlines_style_without_changing_scene(self):
        old_style = self.root / 'legacy-style.md'
        old_style.write_text('```easy-ppt-style\n{"language":"editorial"}\n```\n')
        legacy = self.root / 'content.json'
        value = copy.deepcopy(self.raw)
        value['style'] = old_style.name
        write_json(legacy, value)
        target = self.root / 'merged' / 'style.md'
        code, message = self.call(plan_main, ['--merge', legacy, '--output', target])
        self.assertEqual(code, 0, message)
        self.assertEqual(read_input(target)['outline'], '../outline.md')
        self.assertIsInstance(read_input(target)['style'], dict)
        self.assertEqual(prepare(target)[2:], prepare(legacy)[2:])
        self.assertEqual(self.call(plan_main, ['--merge', legacy, '--output', target])[0], 2)

    def test_candidate_markdown_and_selected_design_survive_into_delivery(self):
        directions = self.root / 'directions.json'
        alternate = copy.deepcopy(self.raw['pages'][0]['design'])
        alternate['layout'] = 'focus-right'
        write_json(directions, {'directions': [{'name': '结论在右', 'summary': '右侧突出结论，左侧保留依据与条件',
                                              'reason': '用于检验明确的主次构图', 'style': {'language': 'editorial'}, 'design': alternate}]})
        folder = self.root / 'candidates'

        def publish_fixture(out, source, index, manifest, backend):
            # Rendering is covered separately. Build real native candidates here;
            # this synthetic fixture records no claim about visual acceptance.
            write_json(out / 'sample-index.json', index)
            return 0

        with patch('make_style_samples.publish', side_effect=publish_fixture):
            code, message = self.call(sample_main, [self.source, '--page', '1', '--directions', directions, '--output-dir', folder])
        self.assertEqual(code, 0, message)
        candidate = folder / 'A' / 'style.md'
        self.assertEqual(read_input(candidate)['pages'][0]['design'], alternate)
        self.assertTrue((candidate.parent / 'sample.pptx').is_file())
        self.assertFalse((candidate.parent / 'content.json').exists())
        code, message = self.call(confirm_main, [self.source, '--index', folder / 'sample-index.json', '--option', 'A',
                                                '--evidence', 'Synthetic fixture: choose the right-focus sample.'])
        self.assertEqual(code, 0, message)
        self.assertEqual(read_input(self.source)['pages'][0]['design'], alternate)
        self.assertIsInstance(read_input(self.source)['style'], dict)
        deck = self.root / 'selected.pptx'
        code, message = self.call(build_main, [self.source, '--output', deck, '--no-strict'])
        self.assertEqual(code, 0, message)
        self.assertTrue(check(deck, require_full=True, strict=False)['ok'])
        sample_scene = read_json((candidate.parent / 'sample.contract.json'))['scenes']
        self.assertEqual(sample_scene, read_json(deck.with_suffix('.contract.json'))['scenes'])


if __name__ == '__main__':
    unittest.main()

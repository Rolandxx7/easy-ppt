"""Keep art direction executable, preserve chronology and isolate Windows subprocesses."""
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

from easy_ppt.design_style import load_style
from easy_ppt.layout import compile_deck
from easy_ppt.planning import resolve_content
from easy_ppt.process import run_tool
from make_style_samples import composition, similar_composition
from render_pptx_preview import libreoffice_environment


class CandidateCompositionsTest(unittest.TestCase):
    def scene(self, style, kind='steps', illustrated=True):
        subjects = ['文稿', '样板', '成品']
        units = {'P1.title': '制作过程'}
        items = []
        for i, (subject, visual) in enumerate(zip(subjects, ['manuscript', 'style-sheet', 'editable-slide']), 1):
            units[f'P1.body.{i}'] = subject
            item = {'ref': i, 'label': subject}
            if illustrated:
                item['visual'] = visual
            items.append(item)
        raw = {'version': 3, 'outline': 'outline.md', 'pages': [{'id': 'P1', kind: items}]}
        return compile_deck(resolve_content(raw, units), load_style(style, ROOT), units, ROOT)[0][0]

    def test_outcome_focus_changes_hierarchy_without_changing_the_sequence(self):
        for illustrated in (True, False):
            with self.subTest(illustrated=illustrated):
                regular = self.scene({'language': 'editorial'}, illustrated=illustrated)
                outcome = self.scene({'language': 'editorial', 'process_view': 'outcome'}, illustrated=illustrated)
                self.assertFalse(similar_composition(composition(regular), composition(outcome)))
                self.assertEqual([(e['from'], e['to']) for e in outcome['edges']],
                                 [('step0', 'step1'), ('step1', 'step2')])
                texts = lambda scene: sorted(n['text'] for n in scene['nodes'] if 'text' in n and '.number' not in n['id'])
                self.assertEqual(texts(regular), texts(outcome))
                if illustrated:
                    boxes = {n['id']: n['box'] for n in outcome['nodes']}
                    self.assertGreater(boxes['P1.object2.paper'][2], 1.5 * boxes['P1.object0.paper'][2])
                    self.assertGreater(boxes['P1.object1.rule'][1], sum(boxes['P1.object1.type'][1::2]))

    def test_palette_changes_are_not_a_new_composition(self):
        first = self.scene({'language': 'editorial'})
        second = self.scene({'language': 'editorial', 'overrides': {'accent': '9E2C29'}})
        self.assertTrue(similar_composition(composition(first), composition(second)))

    def test_non_process_pages_keep_peer_relationships(self):
        first = self.scene({'language': 'editorial'}, 'points')
        second = self.scene({'language': 'editorial', 'process_view': 'outcome'}, 'points')
        self.assertEqual(first['nodes'], second['nodes'])

    def test_windows_tools_do_not_inherit_console_input_or_change_parent_env(self):
        env = {'PATH': 'tools'}
        with patch('sys.platform', 'win32'), patch.object(subprocess, 'CREATE_NO_WINDOW', 0x08000000, create=True), patch('subprocess.run') as run:
            office = libreoffice_environment(env)
            self.assertEqual(office, dict(env, SAL_DISABLE_PRINTERLIST='1', SAL_DISABLE_DEFAULTPRINTER='1'))
            self.assertEqual(env, {'PATH': 'tools'})
            run_tool(['soffice', '--version'], env=office)
            run.assert_called_once_with(['soffice', '--version'], stdin=subprocess.DEVNULL,
                                        capture_output=True, creationflags=0x08000000, env=office)

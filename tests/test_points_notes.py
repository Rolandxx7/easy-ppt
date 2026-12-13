"""Page-wide qualifications must remain visible without becoming peer columns."""
import copy
import sys
import tempfile
import unittest
from pathlib import Path

from pptx import Presentation

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from easy_ppt.planning import resolve_content
from easy_ppt.design_style import load_style
from easy_ppt.layout import compile_deck
from easy_ppt.backend import build
from easy_ppt.qa import inspect_pptx


class PointsNotesTest(unittest.TestCase):
    def setUp(self):
        self.units={'P1.title':'内容组织',
                    **{f'P1.body.{i}':label for i,label in enumerate(
                        ['主题起步','核对信息','集中改稿','组织表达'],1)},
                    'P1.body.5':'默认标题页计入总页数。'}
        self.raw={'version':3,'outline':'outline.md','pages':[{'id':'P1',
                  'points':[{'ref':i,'label':self.units[f'P1.body.{i}'],'detail':'保留对应的具体信息。'} for i in range(1,5)],
                  'notes':[{'ref':5,'label':'说明','detail':self.units['P1.body.5']}]}]}

    def scene(self,raw=None,language='editorial'):
        theme=load_style({'language':language},ROOT)
        scene=compile_deck(resolve_content(raw or self.raw,self.units),theme,self.units,ROOT)[0][0]
        return scene,theme

    def test_note_is_subordinate_separate_and_native_in_every_language(self):
        for language in ('editorial','blueprint','signal'):
            with self.subTest(language=language),tempfile.TemporaryDirectory() as tmp:
                scene,theme=self.scene(language=language)
                note=next(n for n in scene['nodes'] if n['id']=='P1.note0')
                body=[n for n in scene['nodes'] if n['id'].startswith('P1.item') and n['kind']=='text']
                self.assertIn(self.units['P1.body.5'],note['text'])
                self.assertLess(note['size'],theme['body_px'])
                self.assertEqual(note['color'],theme['muted'])
                self.assertLessEqual(note['box'][1]+note['box'][3],654.01)
                self.assertTrue(all(n['box'][1]+n['box'][3]+20<=note['box'][1] for n in body))
                self.assertEqual(len([n for n in body if n['id'].endswith('.label')]),4)
                deck=Path(tmp)/'notes.pptx';build([scene],theme,deck)
                self.assertEqual(inspect_pptx(deck,[scene],theme),[])
                shape=next(s for s in Presentation(deck).slides[0].shapes if s.name=='P1.note0')
                self.assertEqual(shape.text,note['text'])

    def test_note_source_cannot_be_omitted_or_taken_from_another_page(self):
        raw=copy.deepcopy(self.raw);del raw['pages'][0]['notes']
        with self.assertRaisesRegex(ValueError,'来源映射缺失'):self.scene(raw)
        raw=copy.deepcopy(self.raw);raw['pages'][0]['notes'][0]['ref']='P2.body.1'
        with self.assertRaisesRegex(ValueError,'无效或越页来源'):self.scene(raw)

    def test_excessive_notes_fail_without_dropping_text_or_shrinking(self):
        raw=copy.deepcopy(self.raw);raw['pages'][0]['notes'][0]['detail']='必须保留的说明。'*300
        before=copy.deepcopy(raw)
        with self.assertRaisesRegex(ValueError,'补充说明占用过多'):self.scene(raw)
        self.assertEqual(raw,before)

    def test_note_icon_is_rendered_without_forcing_icons_on_main_content(self):
        raw=copy.deepcopy(self.raw);raw['pages'][0]['notes'][0]['icon']='file-text'
        scene,_=self.scene(raw)
        self.assertEqual([n['id'] for n in scene['nodes'] if n['kind']=='vector'],['P1.note0.icon'])


if __name__=='__main__':unittest.main()

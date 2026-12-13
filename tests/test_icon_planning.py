"""Model-selected icons must survive planning, native output and peer layout."""
import copy
import sys
import tempfile
import unittest
from pathlib import Path

from pptx import Presentation

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from easy_ppt.backend import build
from easy_ppt.design_style import load_style
from easy_ppt.layout import compile_deck
from easy_ppt.planning import bind,resolve_content
from easy_ppt.qa import inspect_pptx


class IconPlanningTest(unittest.TestCase):
    def setUp(self):
        self.items=[
            {'ref':1,'label':'真实正文打样','detail':'展示构图、图文关系、留白和配色差异','icon':'palette'},
            {'ref':2,'label':'由你决定方向','detail':'可选方向，或提供模板、截图、链接','icon':'mouse-pointer-2'},
            {'ref':3,'label':'明确选择才继续','detail':'用户确认后进入全稿生成','icon':'check-check'},
            {'ref':4,'label':'样板成品同源','detail':'复用同一生成实现','icon':'layers'},
        ]
        self.units={'P1.title':'风格选择',**{f'P1.body.{i}':item['label'] for i,item in enumerate(self.items,1)}}

    def raw(self,items=None,kind='points'):
        return {'version':3,'outline':'outline.md','pages':[{'id':'P1',kind:copy.deepcopy(self.items if items is None else items)}]}

    def scene(self,raw,style=None):
        theme=load_style(style or {'language':'editorial'},ROOT)
        scene=compile_deck(resolve_content(raw,self.units),theme,self.units,ROOT)[0][0]
        return scene,theme

    def test_words_do_not_select_icons_and_explicit_semantics_win(self):
        for item in self.items:
            plain={k:v for k,v in item.items() if k!='icon'}
            self.assertNotIn('icon',bind(plain,'P1',self.units))
            self.assertEqual(bind(item,'P1',self.units)['icon'],item['icon'])

    def test_partial_groups_and_invalid_names_are_rejected(self):
        for kind in ('points','steps','cycle','timeline','pairs'):
            items=copy.deepcopy(self.items)
            if kind=='pairs':
                for item in items:item.update(left=item['label'],right=item.pop('detail'))
            del items[2]['icon']
            with self.subTest(kind=kind),self.assertRaisesRegex(ValueError,'同组图标不完整.*第3项'):
                resolve_content(self.raw(items,kind),self.units)
        for name in ('','not-an-icon','palette.svg'):
            items=copy.deepcopy(self.items);items[2]['icon']=name
            with self.subTest(name=name),self.assertRaisesRegex(ValueError,'未知图标'):
                resolve_content(self.raw(items),self.units)

    def test_text_only_group_remains_text_only(self):
        items=[{k:v for k,v in item.items() if k!='icon'} for item in self.items]
        scene,_=self.scene(self.raw(items))
        self.assertFalse(any(node['kind']=='vector' for node in scene['nodes']))

    def test_four_model_icons_reach_editable_pptx_in_every_language(self):
        for language in ('editorial','blueprint','signal'):
            with self.subTest(language=language),tempfile.TemporaryDirectory() as tmp:
                scene,theme=self.scene(self.raw(),{'language':language})
                vectors=[n for n in scene['nodes'] if n['kind']=='vector']
                self.assertEqual([n['icon'] for n in vectors],[i['icon'] for i in self.items])
                deck=Path(tmp)/'icons.pptx';build([scene],theme,deck)
                self.assertEqual(inspect_pptx(deck,[scene],theme),[])
                prs=Presentation(deck);slide=prs.slides[0]
                for node in vectors:
                    shape=next(s for s in slide.shapes if s.name==node['id'])
                    self.assertTrue(shape._element.xpath('.//a:custGeom'))
                # A missing actual icon must fail the native read-back check.
                shape=next(s for s in slide.shapes if s.name==vectors[-1]['id'])
                shape._element.getparent().remove(shape._element)
                prs.save(deck)
                self.assertTrue(any('对象缺失' in error for error in inspect_pptx(deck,[scene],theme)))

    def test_legacy_mixed_columns_keep_peer_titles_aligned(self):
        spec=resolve_content(self.raw(),self.units)
        del spec['pages'][0]['items'][2]['icon'];del spec['pages'][0]['items'][3]['icon']
        theme=load_style({'language':'editorial'},ROOT)
        scene=compile_deck(spec,theme,self.units,ROOT)[0][0]
        tops=[n['box'][1] for n in scene['nodes'] if n['id'].endswith('.label')]
        self.assertEqual(len(tops),4)
        columns=int(scene['design_decision']['layout'].rsplit('-',1)[1])
        for row in range(0,len(tops),columns):self.assertEqual(len(set(tops[row:row+columns])),1)

    def test_step_icons_survive_horizontal_vertical_and_outcome_layouts(self):
        raw=self.raw(self.items[:3],'steps')
        del self.units['P1.body.4']
        for style in ({'language':'editorial'},{'language':'blueprint'},
                      {'language':'signal'},{'language':'editorial','process_view':'outcome'}):
            with self.subTest(style=style):
                scene,_=self.scene(raw,style)
                self.assertEqual([n['icon'] for n in scene['nodes'] if n['kind']=='vector'],
                                 [i['icon'] for i in self.items[:3]])

    def test_object_illustrations_do_not_stack_a_second_icon(self):
        items=copy.deepcopy(self.items[:2]);items[0]['visual']='style-sheet'
        with self.assertRaisesRegex(ValueError,'不再叠加 icon'):
            resolve_content(self.raw(items),self.units)

    def test_unrendered_caption_roles_do_not_silently_drop_icons(self):
        raw=self.raw();raw['pages'][0]={'id':'P1','alternatives':{
            'options':self.items[:2], 'decision':self.items[2]}}
        with self.assertRaisesRegex(ValueError,'图标请放在 options'):
            resolve_content(raw,self.units)


if __name__=='__main__':unittest.main()

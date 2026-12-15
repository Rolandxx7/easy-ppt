"""Exercise design control and rejection through the default native entry points."""
import copy
from contextlib import redirect_stdout,redirect_stderr
from io import StringIO
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from easy_ppt.contract import source_units,read_json,write_json,digest
from easy_ppt.design_style import load_style
from easy_ppt.planning import resolve_content,scaffold
from easy_ppt.layout import compile_deck
from easy_ppt.backend import build
from easy_ppt.page_design import inspect_design
from build_deck import main as generate,prepare
from check_deck import check
from confirm_style import main as confirm
from visual_contract import check_graphics


class PageDesignTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);self.source=self.root/'content.json';self.output=self.root/'deck.pptx'
        (self.root/'outline.md').write_text('## P1 设计表达\n- 重点信息。\n- 支持信息。\n- 必要条件。\n',encoding='utf-8')
        self.units=source_units(self.root/'outline.md')
        self.raw={'version':3,'outline':'outline.md','style':{'language':'editorial'},'pages':[{'id':'P1',
            'points':[{'ref':i,'label':label,'detail':'保留必要的信息与限定。'} for i,label in enumerate(['重点信息','支持信息','必要条件'],1)],
            'design':{'message':'重点有明确的从属说明','layout':'focus-left','focus':1,
                      'visual':{'kind':'text','basis':'主张与支持说明，不添加虚构因果'}}}]}
        write_json(self.source,self.raw)

    def call(self,fn,args):
        out=StringIO()
        with redirect_stdout(out),redirect_stderr(out):code=fn(list(map(str,args)))
        return code,out.getvalue()

    def save(self,raw=None):write_json(self.source,self.raw if raw is None else raw)

    def compile(self,raw=None):
        self.save(raw);return prepare(self.source)

    def authorize_fixture(self):
        # Synthetic fixture metadata, never a real-user approval or live action.
        theme=load_style(self.raw['style'],self.root)
        self.raw['style_selection']={'status':'confirmed','scope':'visual-style','method':'delegated',
            'evidence':'Synthetic test-only visual delegation','theme_sha256':digest(theme)}
        self.save()

    def test_design_changes_actual_geometry_and_is_preserved_in_snapshot(self):
        self.authorize_fixture()
        code,msg=self.call(generate,[self.source,'--output',self.output,'--no-strict']);self.assertEqual(code,0,msg)
        first=read_json(self.output.with_suffix('.contract.json'))
        raw=copy.deepcopy(self.raw);raw['pages'][0]['design']['layout']='focus-right'
        self.save(raw)
        code,msg=self.call(generate,[self.source,'--output',self.output,'--no-strict']);self.assertEqual(code,0,msg)
        second=read_json(self.output.with_suffix('.contract.json'))
        self.assertNotEqual(first['scenes'][0]['nodes'],second['scenes'][0]['nodes'])
        self.assertEqual(second['input_snapshot'],raw)
        report=check(self.output,require_full=True,strict=False)
        self.assertTrue(report['ok'],report);self.assertEqual(report['design_check']['status'],'checked')
        self.assertIn('pending',report['acceptance_scope'])

    def test_missing_design_is_draft_only_even_after_visual_authorization(self):
        del self.raw['pages'][0]['design'];self.authorize_fixture()
        code,msg=self.call(generate,[self.source,'--output',self.output,'--no-strict'])
        self.assertEqual(code,2);self.assertIn('逐页设计尚未完成',msg);self.assertFalse(self.output.exists())
        code,msg=self.call(generate,[self.source,'--pages','1','--output',self.output])
        self.assertEqual(code,0,msg);self.assertEqual(check(self.output)['design_check']['status'],'missing')
        self.assertFalse(check(self.output,require_full=True,strict=False)['ok'])
        draft=scaffold('outline.md',self.units,False)
        self.assertEqual(draft['pages'][0]['design'],{'status':'pending'})

    def test_explicit_columns_grid_and_stack_do_not_follow_global_style_preference(self):
        scenes=[]
        for layout in ('columns','grid','stack'):
            raw=copy.deepcopy(self.raw);raw['pages'][0]['design'].update(layout=layout)
            raw['pages'][0]['design'].pop('focus')
            scenes.append(self.compile(raw)[3][0])
        self.assertEqual(len({digest(s['nodes']) for s in scenes}),3)

    def test_unsupported_or_contradictory_design_is_not_silently_ignored(self):
        for mutate in ('layout','visual','focus','refs'):
            raw=copy.deepcopy(self.raw);d=raw['pages'][0]['design']
            if mutate=='layout':d['layout']='make-it-beautiful'
            elif mutate=='visual':d['visual']={'kind':'diagram','refs':[1,2,3]}
            elif mutate=='focus':d['focus']=0
            else:d['visual']={'kind':'image','refs':['P2.body.1']}
            with self.subTest(mutate=mutate),self.assertRaises(ValueError):self.compile(raw)

    def test_explicit_horizontal_overflow_does_not_fall_back_to_vertical(self):
        raw=copy.deepcopy(self.raw);p=raw['pages'][0];p['steps']=p.pop('points')
        p['steps'][0]['detail']='保留每一项来源与必要解释。'*80
        p['design']={'message':'顺序关系','layout':'horizontal','visual':{'kind':'diagram','refs':[1,2,3]}}
        before=copy.deepcopy(raw)
        with self.assertRaisesRegex(ValueError,'不会静默改成纵向'):self.compile(raw)
        self.assertEqual(raw,before)

    def test_legacy_graphic_inspection_is_called_by_default_generate_and_check(self):
        raw=copy.deepcopy(self.raw);p=raw['pages'][0];p['steps']=p.pop('points')
        p['design']={'message':'真实步骤顺序','layout':'horizontal','visual':{'kind':'diagram','refs':[1,2,3]}}
        self.raw=raw;self.authorize_fixture()
        with patch('visual_contract.check_graphics',wraps=check_graphics) as graphic_check:
            code,msg=self.call(generate,[self.source,'--output',self.output,'--no-strict']);self.assertEqual(code,0,msg)
            self.assertGreater(graphic_check.call_count,0)
            before=graphic_check.call_count
            self.assertTrue(check(self.output,require_full=True,strict=False)['ok'])
            self.assertGreater(graphic_check.call_count,before)

    def test_bad_geometry_cannot_pass_by_recompiling_the_same_bad_plan(self):
        self.authorize_fixture();spec,outline,theme,scenes,warnings=prepare(self.source)
        # Simulate a generator bug that flattened the focus into an equal column.
        wrong=copy.deepcopy(self.raw);wrong['pages'][0]['design'].update(layout='columns')
        wrong['pages'][0]['design'].pop('focus')
        bad=compile_deck(resolve_content(wrong,self.units),theme,self.units,self.root)[0]
        build(bad,theme,self.output)
        self.call(generate,[self.source,'--output',self.root/'good.pptx','--no-strict'])
        contract=read_json((self.root/'good.pptx').with_suffix('.contract.json'))
        contract['scenes']=bad;write_json(self.output.with_suffix('.contract.json'),contract)
        with patch('check_deck.prepare',return_value=(spec,outline,theme,bad,warnings)):
            report=check(self.output,require_full=True,strict=False)
        self.assertFalse(report['ok']);self.assertTrue(report['design_check']['errors'])
        self.assertTrue(any('焦点' in e for e in report['design_check']['errors']))

    def test_image_position_and_actual_native_artifact_types_are_checked(self):
        Image.new('RGB',(200,100),'white').save(self.root/'evidence.png')
        raw=copy.deepcopy(self.raw);raw['pages'][0]={'id':'P1','evidence':{
            'image':{'ref':1,'path':'evidence.png'},'points':[{'refs':[2,3],'label':'解释证据','detail':'保留范围与条件'}]},
            'design':{'message':'证据与说明互补','layout':'image-right','visual':{'kind':'image','ref':1}}}
        spec,outline,theme,scenes,_=self.compile(raw);build(scenes,theme,self.output)
        self.assertFalse(inspect_design(self.output,spec,['P1'],self.units)['errors'])
        from pptx import Presentation
        prs=Presentation(self.output);image=next(s for s in prs.slides[0].shapes if s.name=='P1.evidence')
        image.left=0;prs.save(self.output)
        self.assertTrue(inspect_design(self.output,spec,['P1'],self.units)['errors'])

    def test_same_scene_wrong_direction_is_rejected_during_preflight(self):
        raw=copy.deepcopy(self.raw);p=raw['pages'][0];p['design'].update(layout='stack');p['design'].pop('focus')
        from easy_ppt import design
        original=design.points
        def wrong(s,content,area):
            requested=s.page['design']['layout'];s.page['design']['layout']='columns'
            try:return original(s,content,area)
            finally:s.page['design']['layout']=requested
        with patch('easy_ppt.design.points',side_effect=wrong),self.assertRaisesRegex(ValueError,'stack'):
            self.compile(raw)

    def test_design_metadata_cannot_hide_a_source_missing_from_visible_content(self):
        raw=copy.deepcopy(self.raw);raw['pages'][0]['points']=raw['pages'][0]['points'][:2]
        raw['pages'][0]['design']['visual']['refs']=[3]
        with self.assertRaisesRegex(ValueError,'不能用设计说明代替信息上屏'):self.compile(raw)

    def test_merge_orientation_and_cover_alignment_are_executable(self):
        scenes=[]
        for layout in ('converge-right','converge-down'):
            raw=copy.deepcopy(self.raw);items=raw['pages'][0]['points']
            raw['pages'][0]={'id':'P1','merge':{'inputs':items[:2],'output':items[2]},
                'design':{'message':'两路信息汇入一个产物','layout':layout,'visual':{'kind':'diagram','refs':[1,2,3]}}}
            spec,_,theme,scene,_=self.compile(raw);build(scene,theme,self.output)
            self.assertFalse(inspect_design(self.output,spec,['P1'],self.units)['errors'])
            scenes.append(scene[0]['nodes'])
        self.assertNotEqual(scenes[0],scenes[1])
        for layout in ('cover-left','cover-center'):
            raw=copy.deepcopy(self.raw);raw['pages'][0]={'id':'P1','cover':True,
                'design':{'message':'说明演示主题','layout':layout,'visual':{'kind':'text','basis':'封面以标题承载'}}}
            spec,_,theme,scene,_=self.compile(raw);build(scene,theme,self.output)
            self.assertFalse(inspect_design(self.output,spec,['P1'],self.units)['errors'])

    def test_artifact_focus_and_native_graphics_are_checked(self):
        raw=copy.deepcopy(self.raw)
        for item,visual in zip(raw['pages'][0]['points'],('manuscript','style-sheet','editable-slide')):item['visual']=visual
        raw['pages'][0]['design'].update(focus=2,visual={'kind':'artifacts','refs':[1,2,3]})
        spec,_,theme,scenes,_=self.compile(raw);build(scenes,theme,self.output)
        self.assertFalse(inspect_design(self.output,spec,['P1'],self.units)['errors'])
        from pptx import Presentation
        prs=Presentation(self.output);slide=prs.slides[0]
        paper=next(s for s in slide.shapes if s.name=='P1.object1.paper')
        box=(paper.left,paper.top,paper.width,paper.height)
        paper._element.getparent().remove(paper._element)
        fake=slide.shapes.add_textbox(*box);fake.name='P1.object1.paper';fake.text='not a native graphic'
        prs.save(self.output)
        self.assertTrue(inspect_design(self.output,spec,['P1'],self.units)['errors'])

    def test_repetition_warning_uses_executed_layout_not_content_type(self):
        raw=copy.deepcopy(self.raw);raw['pages']=[];units={}
        for i,layout in enumerate(('focus-left','focus-right','stack'),1):
            page=copy.deepcopy(self.raw['pages'][0]);page['id']='P'+str(i)
            page['design']['layout']=layout
            if layout=='stack':page['design'].pop('focus')
            raw['pages'].append(page)
            units.update({k.replace('P1.',page['id']+'.'):v for k,v in self.units.items()})
        theme=load_style(raw['style'],self.root)
        _,warnings=compile_deck(resolve_content(raw,units),theme,units,self.root)
        self.assertFalse(any('连续相同构图' in w for w in warnings))
        for p in raw['pages']:p['design']=copy.deepcopy(self.raw['pages'][0]['design'])
        _,warnings=compile_deck(resolve_content(raw,units),theme,units,self.root)
        self.assertTrue(any('连续相同构图' in w for w in warnings))


if __name__=='__main__':unittest.main()

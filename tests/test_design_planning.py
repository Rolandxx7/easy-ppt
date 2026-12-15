"""Minimal-model input, reusable language adapter and negative-contract tests."""
import copy
import hashlib
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from pptx import Presentation
from pptx.dml.color import RGBColor

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from easy_ppt.contract import source_units,read_json,write_json
from easy_ppt.planning import resolve_content,scaffold
from easy_ppt.design_style import load_style,style_document,LIBRARY
from easy_ppt.layout import compile_deck
from easy_ppt.backend import build
from easy_ppt.qa import inspect_pptx
from build_deck import prepare,main as build_main
from check_deck import check


class DesignPlanningTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.base=Path(self.tmp.name)
        self.outline=self.base/'outline.md'
        self.outline.write_text('## P1 示例\n保留详细内容，按关系表达。\n\n## P2 处理过程\n- 输入：登记材料。\n- 处理：按来源组织信息。\n- 检查：核对实际对象。\n',encoding='utf-8')
        self.units=source_units(self.outline)
        self.raw={'version':3,'outline':'outline.md','style':{'language':'editorial'},'pages':[{'id':'P1','cover':True},{'id':'P2','steps':[1,2,3]}]}
        self.theme=load_style(self.raw['style'],self.base)

    def scenes(self,raw=None,theme=None):
        spec=resolve_content(raw or self.raw,self.units)
        return compile_deck(spec,theme or self.theme,self.units,self.base)[0]

    def test_minimal_steps_choose_relation_and_layout_without_design_fields(self):
        scenes=self.scenes();p=scenes[1]
        self.assertEqual(p['relation'],'sequence');self.assertEqual(p['design_decision']['layout'],'vertical')
        self.assertEqual([(e['from'],e['to']) for e in p['edges']],[('step0','step1'),('step1','step2')])
        self.assertFalse(any(n['kind']=='vector' for n in self.scenes({**self.raw,'pages':[self.raw['pages'][0],{'id':'P2','points':[1,2,3]}]})[1]['nodes']))

    def test_flexible_scaffold_does_not_synthesize_leads(self):
        raw=scaffold('outline.md',self.units)
        self.assertEqual(raw['version'],3)
        self.assertNotIn('lead',raw['pages'][0]);self.assertNotIn('recipe',raw['pages'][1])
        self.assertNotIn('P1.lead',self.units)

    def test_conflicting_relationship_fields_rejected(self):
        raw=copy.deepcopy(self.raw);raw['pages'][1]['points']=[1,2,3]
        with self.assertRaisesRegex(ValueError,'只选一种'):resolve_content(raw,self.units)

    def test_unknown_technical_fields_not_silently_ignored(self):
        raw=copy.deepcopy(self.raw);raw['pages'][1]['composition']='arbitrary'
        with self.assertRaisesRegex(ValueError,'不认识'):resolve_content(raw,self.units)

    def test_model_cannot_masquerade_input_as_an_option_role(self):
        raw=copy.deepcopy(self.raw);raw['pages'][1]={'id':'P2','alternatives':{'options':[{'ref':1,'label':'方向甲','role':'input'},{'ref':2,'label':'方向乙'}],'decision':{'ref':3,'label':'选择或修改'}}}
        with self.assertRaisesRegex(ValueError,'未知内容字段'):resolve_content(raw,self.units)

    def test_references_are_separate_from_actual_options(self):
        raw=copy.deepcopy(self.raw);raw['pages'][1]={'id':'P2','alternatives':{'options':[{'ref':1,'label':'方向甲'},{'ref':2,'label':'方向乙'}],'decision':{'ref':3,'label':'选择或修改'},'references':[{'ref':1,'label':'用户参考资料'}]}}
        p=resolve_content(raw,self.units)['pages'][1]
        self.assertEqual([i['role'] for i in p['options']],['option','option']);self.assertEqual(p['inputs'][0]['role'],'input')

    def test_cross_page_and_missing_refs_rejected(self):
        for item in ({'ref':'P1.body.1','label':'输入'},{'label':'没有来源'},{'refs':[]}):
            raw=copy.deepcopy(self.raw);raw['pages'][1]['steps'][0]=item
            with self.assertRaises(ValueError):resolve_content(raw,self.units)

    def test_source_values_checked_per_item_not_only_across_page(self):
        units={'P1.title':'指标','P1.body.1':'收入为32万元。','P1.body.2':'回款率为92%。'}
        raw={'version':3,'outline':'outline.md','pages':[{'id':'P1','metrics':[{'ref':1,'value':92,'unit':'%','label':'收入'},{'ref':2,'value':32,'unit':'万元','label':'回款率'}]}]}
        with self.assertRaisesRegex(ValueError,'缺少其来源中的数值'):resolve_content(raw,units)

    def test_feedback_source_is_bound_to_visible_return_label(self):
        raw=copy.deepcopy(self.raw);raw['pages'][1]={'id':'P2','cycle':[1,2],'feedback':{'ref':3,'label':'核对实际对象后返回修正'}}
        scene=self.scenes(raw)[1]
        self.assertTrue(any(n.get('text')=='核对实际对象后返回修正' for n in scene['nodes']))
        self.assertIn(('step1','step0'),[(e['from'],e['to']) for e in scene['edges']])

    def test_roles_dont_change_across_design_languages(self):
        scenes=[self.scenes(theme=load_style({'language':n},self.base))[1] for n in ('editorial','blueprint','signal')]
        self.assertEqual(scenes[0]['edges'],scenes[1]['edges']);self.assertEqual(scenes[1]['edges'],scenes[2]['edges'])
        self.assertNotEqual(scenes[0]['design_decision']['layout'],scenes[1]['design_decision']['layout'])

    def test_long_points_choose_measured_grid(self):
        units={'P1.title':'密集内容',**{'P1.body.'+str(i):'信息说明' for i in range(1,5)}}
        raw={'version':3,'outline':'outline.md','pages':[{'id':'P1','points':[{'ref':i,'label':'判断条件','detail':'需要保留背景、范围和限定条件，避免误读。'*6} for i in range(1,5)]}]}
        theme=load_style({'language':'editorial','density':'dense'},self.base)
        scenes,_=compile_deck(resolve_content(raw,units),theme,units,self.base)
        self.assertEqual(scenes[0]['design_decision']['layout'],'columns-2')

    def test_cover_avoids_orphan_line_without_rewriting_title(self):
        from easy_ppt.design import balanced_cover_width
        title='事件处理方案：从输入到可观测闭环'
        self.assertGreater(balanced_cover_width(title,896,58,1114),896)
        self.assertLess(balanced_cover_width(title,1120,76,1152),1000)
        units={'P1.title':title}
        raw={'version':3,'outline':'outline.md','pages':[{'id':'P1','cover':True}]}
        scenes,_=compile_deck(resolve_content(raw,units),self.theme,units,self.base)
        self.assertEqual(next(n['text'] for n in scenes[0]['nodes'] if n['id']=='P1.title'),title)

    def test_overflow_never_mutates_copy(self):
        raw=copy.deepcopy(self.raw);raw['pages'][1]['steps'][0]={'ref':1,'label':'输入','detail':'需要保留的事实'*500}
        before=copy.deepcopy(raw)
        with self.assertRaises(ValueError):self.scenes(raw)
        self.assertEqual(raw,before)

    def test_empty_text_cannot_pass_by_only_binding_source(self):
        raw=copy.deepcopy(self.raw);raw['pages'][1]['steps'][0]={'ref':1,'label':'','detail':''}
        with self.assertRaisesRegex(ValueError,'不能为空'):resolve_content(raw,self.units)

    def test_explicit_empty_lead_must_move_unique_information(self):
        units=dict(self.units);units['P2.lead']='保留这个独有条件'
        raw=copy.deepcopy(self.raw);raw['pages'][1]['lead']=''
        with self.assertRaisesRegex(ValueError,'不能静默删除'):resolve_content(raw,units)
        raw['pages'][1]['steps'][2]={'refs':[3,'P2.lead'],'label':'检查','detail':'核对实际对象，保留这个独有条件'}
        resolve_content(raw,units)

    def test_style_comments_do_not_invalidate_identical_visual_sample(self):
        path=self.base/'style.md';path.write_text(style_document('editorial'))
        first=load_style('style.md',self.base)
        path.write_text(path.read_text()+'\n用户选择已经记录。\n')
        self.assertEqual(first,load_style('style.md',self.base))
        self.assertEqual(first,load_style({'language':'editorial','density':'comfortable'},self.base))
        self.assertEqual(first,load_style({'language':'editorial'},self.base))

    def test_embedded_chart_timestamps_do_not_invalidate_visual_cache(self):
        from io import BytesIO
        import zipfile
        from render_pptx_preview import rendered_part_hash
        def package(year,values):
            b=BytesIO()
            with zipfile.ZipFile(b,'w') as z:
                z.writestr(zipfile.ZipInfo('xl/worksheets/sheet1.xml',(year,1,1,0,0,0)),values)
                z.writestr('docProps/core.xml',str(year))
            return b.getvalue()
        a=rendered_part_hash('ppt/embeddings/chart.xlsx',package(2020,'12,25'))
        self.assertEqual(a,rendered_part_hash('ppt/embeddings/chart.xlsx',package(2026,'12,25')))
        self.assertNotEqual(a,rendered_part_hash('ppt/embeddings/chart.xlsx',package(2026,'12,99')))

    def test_style_markdown_is_executable_and_strict(self):
        path=self.base/'style.md';path.write_text(style_document('blueprint'))
        theme=load_style('style.md',self.base)
        self.assertEqual(theme['design']['language'],'blueprint')
        path.write_text(path.read_text()+path.read_text())
        with self.assertRaisesRegex(ValueError,'仅含一个'):load_style('style.md',self.base)
        with self.assertRaisesRegex(ValueError,'未知 token'):load_style({'language':'editorial','overrides':{'magic_style':True}},self.base)

    def test_contrast_failure_actionable(self):
        with self.assertRaisesRegex(ValueError,'对比不足'):load_style({'language':'editorial','overrides':{'ink':'FFFFFF','background':'FFFFFF'}},self.base)

    def test_pinned_design_manifests_and_layouts_are_intact(self):
        manifest=read_json(LIBRARY/'provenance.json')
        for f in manifest['files']:self.assertEqual(hashlib.sha256((LIBRARY/f['local']).read_bytes()).hexdigest(),f['sha256'])
        layout=read_json(LIBRARY/'image-layouts.json')['editorial']['image_text']['land']
        self.assertEqual(layout['image'],[0,0,.56,1]);self.assertEqual(layout['col'],[.62,.14,.32,.72])

    def test_sample_can_render_before_other_pages_assets_are_ready(self):
        raw=copy.deepcopy(self.raw);raw['pages'][1]={'id':'P2','evidence':{'image':{'ref':1,'path':'not-ready.png'},'points':[{'refs':[2,3],'label':'说明'}]}}
        path=self.base/'content.json';write_json(path,raw)
        _,_,_,scenes,_=prepare(path,'1');self.assertEqual(len(scenes),1)
        with self.assertRaises(ValueError):prepare(path)

    def test_full_delivery_check_rejects_sample_and_detects_style_changes(self):
        path=self.base/'content.json';style=self.base/'style.md';style.write_text(style_document('editorial'))
        self.raw['style']='style.md';write_json(path,self.raw);deck=self.base/'sample.pptx'
        self.assertEqual(build_main([str(path),'--pages','2','--output',str(deck)]),0)
        self.assertTrue(check(deck,strict=False)['ok']);self.assertFalse(check(deck,require_full=True,strict=False)['ok'])
        style.write_text(style.read_text().replace('"comfortable"','"dense"'))
        self.assertFalse(check(deck)['ok'])

    def test_dark_native_chart_background_and_series_checked(self):
        units={'P1.title':'数据','P1.body.1':'甲为12，乙为25。'}
        raw={'version':3,'outline':'outline.md','pages':[{'id':'P1','chart':{'ref':1,'categories':['甲','乙'],'series':[{'name':'数据','values':[12,25]}]}}]}
        theme=load_style({'language':'signal'},self.base);scenes,_=compile_deck(resolve_content(raw,units),theme,units,self.base)
        deck=self.base/'chart.pptx';build(scenes,theme,deck);self.assertEqual(inspect_pptx(deck,scenes,theme),[])
        prs=Presentation(deck);chart=next(s.chart for s in prs.slides[0].shapes if s.has_chart)
        chart.series[0].format.fill.fore_color.rgb=RGBColor.from_string('000000');prs.save(deck)
        self.assertTrue(any('图表系列色变化' in e for e in inspect_pptx(deck,scenes,theme)))


if __name__=='__main__':unittest.main()

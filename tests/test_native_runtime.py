"""Regression tests for semantic compilation, native objects and independent QA."""
import copy
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from pptx import Presentation
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Pt
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from build_deck import main as build_main, prepare
from check_deck import check
from easy_ppt.contract import read_json, write_json, source_units
from easy_ppt.layout import compile_page, compile_deck
from easy_ppt.themes import load_theme
from easy_ppt.backend import build
from easy_ppt.qa import inspect_pptx
from render_pptx_preview import page_keys


class NativeRuntimeTest(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        shutil.copy(ROOT/'examples/outline.md',self.root/'outline.md')
        self.spec=read_json(ROOT/'examples/deck.json')
        # Generated sample images are not needed for isolated unit tests.
        for p in self.spec['pages']:
            for item in p.get('options',[]): item.pop('image',None)
        self.deck=self.root/'deck.json'; self.output=self.root/'deck.pptx'
        write_json(self.deck,self.spec)
        self.theme=load_theme('drafting'); self.units=source_units(self.root/'outline.md')

    def generate(self,extra=None):
        self.assertEqual(build_main([str(self.deck),'--output',str(self.output),'--no-strict']+(extra or [])),0)
        return Presentation(self.output)

    def test_native_units_exact_copy_and_no_inherited_effects(self):
        self.spec['theme']={'id':'drafting','overrides':{'title_px':40}}
        write_json(self.deck,self.spec); prs=self.generate()
        shape=next(s for s in prs.slides[1].shapes if s.name=='P2.title')
        self.assertEqual(shape.text,self.units['P2.title'])
        self.assertEqual(shape.text_frame.paragraphs[0].runs[0].font.size.pt,30)
        for slide in prs.slides:
            for sh in slide.shapes:
                self.assertFalse(sh._element.xpath('./p:style | .//a:outerShdw'))
        self.assertTrue(check(self.output,strict=False)['ok'])

    def test_unit_ids_and_markdown_separator(self):
        outline=self.root/'raw.md'
        outline.write_text('## P1\n标题：可编辑 PPTX\n导语：\n正文：\n- A / B，保留空格。\n---\n',encoding='utf-8')
        self.assertEqual(source_units(outline),{'P1.title':'可编辑 PPTX','P1.body.1':'A / B，保留空格。'})

    def test_mislabelled_choice_role_and_relation_rejected(self):
        page=copy.deepcopy(self.spec['pages'][5]); page['options'][0]['role']='input'
        with self.assertRaisesRegex(ValueError,'role=option'): compile_page(page,self.theme,self.units,self.root)
        page=copy.deepcopy(self.spec['pages'][3]);page['relation']='choice'
        with self.assertRaisesRegex(ValueError,'不匹配'): compile_page(page,self.theme,self.units,self.root)

    def test_source_mapping_and_protected_phrase(self):
        page=copy.deepcopy(self.spec['pages'][1]);page['items'][0]['source']=[]
        with self.assertRaisesRegex(ValueError,'来源映射缺失'):compile_page(page,self.theme,self.units,self.root)
        page=copy.deepcopy(self.spec['pages'][6]);page['protected']=['可编辑 PPTX']
        scene=compile_page(page,self.theme,self.units,self.root)
        self.assertIn('可编辑 PPTX',[n.get('text') for n in scene['nodes']])
        page['artifact']['label']='可编辑PPTX'
        with self.assertRaisesRegex(ValueError,'逐字保留'):compile_page(page,self.theme,self.units,self.root)

    def test_number_cannot_be_preserved_by_decorative_page_number(self):
        page=copy.deepcopy(self.spec['pages'][1]);units=copy.deepcopy(self.units)
        units['P2.body.1']='有 2 项重要事实'
        with self.assertRaisesRegex(ValueError,'缺少原稿数值'):compile_page(page,self.theme,units,self.root)

    def test_cycle_edges_are_native_and_return_to_real_target(self):
        scene=compile_page(self.spec['pages'][8],self.theme,self.units,self.root)
        self.assertIn({'from':'step2','to':'step0','object':'P9.return-up'},scene['edges'])
        build([scene],self.theme,self.output)
        prs=Presentation(self.output)
        connector=next(s for s in prs.slides[0].shapes if s.name=='P9.return-up')
        self.assertLess(connector.end_y,connector.begin_y)
        self.assertTrue(connector._element.xpath('.//a:tailEnd[@type="triangle"]'))

    def test_theme_changes_appearance_not_semantic_graph(self):
        page=self.spec['pages'][6]
        scenes=[compile_page(page,load_theme(t),self.units,self.root) for t in ('journal','drafting','poster')]
        self.assertEqual(scenes[0]['edges'],scenes[1]['edges'])
        self.assertEqual(scenes[1]['edges'],scenes[2]['edges'])
        self.assertNotEqual(scenes[0]['sha256'],scenes[2]['sha256'])

    def test_sample_and_full_page_identical_then_lock_prevents_drift(self):
        lock=self.root/'sample.lock.json'
        self.generate(['--pages','4','--lock-sample',str(lock)])
        sample=read_json(self.output.with_suffix('.contract.json'))['scenes'][0]
        self.spec['approved_sample']='sample.lock.json';write_json(self.deck,self.spec)
        self.generate()
        self.assertEqual(sample,read_json(self.output.with_suffix('.contract.json'))['scenes'][3])
        self.spec['pages'][3]['items'][0]['label']='修改样板';write_json(self.deck,self.spec)
        self.assertEqual(build_main([str(self.deck),'--output',str(self.output),'--no-strict']),2)

    def test_actual_object_tampering_is_detected(self):
        variants=('text','font','box','shadow','line')
        for variant in variants:
            with self.subTest(variant=variant):
                prs=self.generate()
                sh=next(s for s in prs.slides[1].shapes if s.name=='P2.title')
                if variant=='text':sh.text='伪造标题'
                if variant=='font':sh.text_frame.paragraphs[0].runs[0].font.size=Pt(40)
                if variant=='box':sh.left+=100000
                if variant=='shadow':sh._element.append(OxmlElement('p:style'))
                if variant=='line':
                    sh=next(s for s in prs.slides[3].shapes if s.name.startswith('P4.edge'))
                    sh._element.xpath('.//a:tailEnd')[0].set('type','none')
                prs.save(self.output)
                self.assertFalse(check(self.output,strict=False)['ok'])

    def test_contract_rewrite_and_stale_source_do_not_pass(self):
        self.generate();cpath=self.output.with_suffix('.contract.json');c=read_json(cpath)
        c['scenes'][0]['nodes'][0]['box']=[0,0,0,0];write_json(cpath,c)
        self.assertFalse(check(self.output,strict=False)['ok'])
        self.generate()
        outline=self.root/'outline.md';outline.write_text(outline.read_text().replace('起草','重新起草')+'\n')
        self.assertFalse(check(self.output,strict=False)['ok'])

    def test_page_cache_and_change_manifest_only_mark_changed_page(self):
        self.generate();keys=page_keys(self.output)
        self.spec['pages'][1]['items'][0]['right']='帮你整理逐页详细文稿';write_json(self.deck,self.spec)
        self.generate();changed=read_json(self.output.with_suffix('.contract.json'))['changed_pages']
        self.assertEqual(changed,['P2'])
        current=page_keys(self.output)
        self.assertEqual([i for i in keys if keys[i]!=current[i]],[2])

    def test_overflow_is_error_not_automatic_shrinking(self):
        page=copy.deepcopy(self.spec['pages'][2]);page['items'][0]['detail']='重要内容'*100
        with self.assertRaisesRegex(ValueError,'溢出'):compile_page(page,self.theme,self.units,self.root)

    def test_background_theme_change_invalidates_every_scene(self):
        scenes,_=compile_deck(self.spec,self.theme,self.units,self.root)
        changed=copy.deepcopy(self.theme);changed['background']='FFFFFF'
        other,_=compile_deck(self.spec,changed,self.units,self.root)
        self.assertTrue(all(a['sha256']!=b['sha256'] for a,b in zip(scenes,other)))

    def test_incompatible_lock_does_not_overwrite_output(self):
        lock=self.root/'sample.lock.json'
        self.generate(['--pages','4','--lock-sample',str(lock)])
        previous=self.output.read_bytes()
        self.spec['pages'][3]['items'][0]['label']='新的样板';write_json(self.deck,self.spec)
        self.assertEqual(build_main([str(self.deck),'--pages','4','--output',str(self.output),'--lock-sample',str(lock)]),2)
        self.assertEqual(self.output.read_bytes(),previous)

    def test_remaining_native_components_and_real_chart_data(self):
        units={'P1.title':'数据与关系','P1.body.1':'原始信息'}
        Image.new('RGB',(300,100),'blue').save(self.root/'asset.png')
        recipes=[
            {'recipe':'merge','relation':'convergence','inputs':[{'role':'input','label':x,'source':['P1.body.1']} for x in ('输入甲','输入乙')],'output':{'label':'产物','source':['P1.body.1']}},
            {'recipe':'chart','relation':'quantitative','chart':{'type':'column','categories':['甲','乙'],'series':[{'name':'真实数据','values':[12,25]}],'source':['P1.body.1']}},
            {'recipe':'table','relation':'matrix','table':{'rows':[['类别','数值'],['甲','12']],'source':['P1.body.1']}},
            {'recipe':'image_text','relation':'illustration','image':{'path':'asset.png','source':['P1.body.1']},'items':[{'label':'图片说明','source':['P1.body.1']}]}
        ]
        for page in recipes:
            page['id']='P1'
            scene=compile_page(page,self.theme,units,self.root)
            build([scene],self.theme,self.output)
            self.assertEqual(inspect_pptx(self.output,[scene],self.theme),[])
            prs=Presentation(self.output)
            if page['recipe']=='chart':
                from pptx.chart.data import CategoryChartData
                chart=next(s.chart for s in prs.slides[0].shapes if s.has_chart)
                data=CategoryChartData();data.categories=['甲','乙'];data.add_series('真实数据',[12,99]);chart.replace_data(data);prs.save(self.output)
                self.assertIn('P1.chart: 图表数据变化',inspect_pptx(self.output,[scene],self.theme))

    def test_unknown_fields_are_not_silently_ignored(self):
        spec=copy.deepcopy(self.spec);spec['pages'][0]['layout']='free'
        with self.assertRaisesRegex(ValueError,'未知'):compile_deck(spec,self.theme,self.units,self.root)


if __name__=='__main__':unittest.main()

"""Visual approval, candidate/delivery separation and selected-style regressions.

Replies in these fixtures are synthetic and are not evidence of user approval.
"""
import copy
from contextlib import redirect_stdout, redirect_stderr
from io import StringIO
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from pptx import Presentation
from pptx.util import Pt

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from easy_ppt.contract import read_json,write_json,digest,source_units
from easy_ppt.planning import scaffold,source_draft
from easy_ppt.design_style import style_document,load_style
from build_deck import main as build_main
from check_deck import check
from confirm_style import main as confirm_main
from make_style_samples import directions
from easy_ppt.style_selection import content_basis


class StyleSelectionTest(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup)
        self.root=Path(temp.name);self.content=self.root/'content.json'
        self.outline=self.root/'outline.md'
        self.outline.write_text('## P1 项目介绍\n清晰表达信息。\n\n## P2 处理流程\n- 输入：收集材料。\n- 处理：组织内容。\n- 检查：核对结果。\n',encoding='utf-8')
        self.raw={'version':3,'outline':'outline.md','style':{'language':'editorial'},
                  'style_selection':{'status':'pending'},
                  'pages':[{'id':'P1','cover':True},{'id':'P2','steps':[1,2,3]}]}
        self.raw['pages'][0]['design']={'message':'项目介绍','layout':'cover-left','visual':{'kind':'text','basis':'封面以标题说明主题'}}
        self.raw['pages'][1]['design']={'message':'输入、处理、检查按实际顺序发生','layout':'vertical','visual':{'kind':'diagram','refs':[1,2,3]}}
        write_json(self.content,self.raw)
        self.output=self.root/'result.pptx'

    def call(self,fn,args):
        out,err=StringIO(),StringIO()
        with redirect_stdout(out),redirect_stderr(err): code=fn([str(a) for a in args])
        return code,out.getvalue()+err.getvalue()

    def sample(self,language='blueprint'):
        style=self.root/'style.md';style.write_text(style_document(language),encoding='utf-8')
        value=copy.deepcopy(self.raw);value['style']='style.md'
        path=self.root/'candidate.json';write_json(path,value)
        deck=self.root/'sample.pptx';lock=self.root/'sample.lock.json'
        code,msg=self.call(build_main,[path,'--pages','2','--output',deck,'--lock-sample',lock])
        self.assertEqual(code,0,msg)
        index=self.root/'sample-index.json'
        write_json(index,{'content_sha256':digest(self.content.read_bytes()),
                          'content_basis_sha256':content_basis(self.raw,self.root),'selection':{'status':'pending'},
                          'options':[{'option':'B','name':'精密线序','style':'style.md','lock':lock.name}]})
        return index,deck,lock

    def choose(self):
        index,deck,lock=self.sample()
        code,msg=self.call(confirm_main,[self.content,'--index',index,'--option','B',
                                        '--evidence','Synthetic visual-stage fixture: choose B.'])
        self.assertEqual(code,0,msg)
        return deck,lock

    def test_default_and_manuscript_approval_cannot_generate_full_deck(self):
        value=scaffold('outline.md',source_units(self.outline))
        self.assertEqual(value['style_selection'],{'status':'pending'})
        code,msg=self.call(build_main,[self.content,'--output',self.output,'--no-strict'])
        self.assertEqual(code,2);self.assertIn('风格尚未确认',msg)
        self.assertFalse(self.output.exists());self.assertFalse(self.output.with_suffix('.contract.json').exists())
        self.raw['style_selection']={'status':'confirmed','scope':'manuscript','method':'user-choice','evidence':'文稿可以，继续'}
        write_json(self.content,self.raw)
        code,msg=self.call(build_main,[self.content,'--output',self.output,'--no-strict'])
        self.assertEqual(code,2);self.assertIn('视觉风格',msg)

    def test_preflight_and_single_sample_are_allowed_but_multiple_pages_are_not_a_bypass(self):
        self.assertEqual(self.call(build_main,[self.content,'--preflight','--no-strict'])[0],0)
        self.assertEqual(self.call(build_main,[self.content,'--pages','1','--output',self.output])[0],0)
        self.assertFalse(check(self.output,require_full=True,strict=False)['ok'])
        output=self.root/'unapproved.pptx'
        code,msg=self.call(build_main,[self.content,'--pages','1,2','--output',output])
        self.assertEqual(code,2);self.assertFalse(output.exists())

    def test_single_page_preview_is_not_a_delivery_even_if_it_is_the_whole_deck(self):
        self.raw['pages']=self.raw['pages'][:1]
        self.outline.write_text('## P1 项目介绍\n清晰表达信息。\n',encoding='utf-8')
        write_json(self.content,self.raw)
        self.assertEqual(self.call(build_main,[self.content,'--pages','1','--output',self.output])[0],0)
        result=check(self.output,require_full=True,strict=False)
        self.assertFalse(result['ok']);self.assertTrue(any('样板预览' in e for e in result['errors']))

    def test_actual_option_binds_style_and_sample_into_full_generation(self):
        sample,_=self.choose()
        current=read_json(self.content)
        self.assertEqual(current['style_selection']['name'],'精密线序')
        self.assertEqual(load_style(current['style'],self.root)['design']['language'],'blueprint')
        code,msg=self.call(build_main,[self.content,'--output',self.output,'--no-strict']);self.assertEqual(code,0,msg)
        self.assertTrue(check(self.output,require_full=True,strict=False)['ok'])
        pilot=read_json(sample.with_suffix('.contract.json'))['scenes'][0]
        final=next(s for s in read_json(self.output.with_suffix('.contract.json'))['scenes'] if s['id']=='P2')
        self.assertEqual(pilot,final)  # The chosen native scene survives unchanged.

    def test_creating_a_sample_does_not_record_a_user_choice(self):
        before=self.content.read_bytes();index,_,_=self.sample()
        self.assertEqual(before,self.content.read_bytes())
        self.assertEqual(read_json(index)['selection']['status'],'pending')
        self.assertEqual(self.call(build_main,[self.content,'--output',self.output,'--no-strict'])[0],2)

    def test_stale_round_and_unknown_letter_cannot_be_confirmed(self):
        index,_,_=self.sample()
        self.assertEqual(self.call(confirm_main,[self.content,'--index',index,'--option','A','--evidence','Fixture choice A'])[0],2)
        self.outline.write_text(self.outline.read_text().replace('收集材料','收集并检查材料'))
        code,msg=self.call(confirm_main,[self.content,'--index',index,'--option','B','--evidence','Fixture choice B'])
        self.assertEqual(code,2);self.assertIn('旧轮次',msg)
        self.assertEqual(read_json(self.content)['style_selection']['status'],'pending')

    def test_choice_can_be_changed_in_the_same_round_without_changing_the_manuscript(self):
        index,_,_=self.sample()
        args=[self.content,'--index',index,'--option','B','--evidence','Synthetic visual choice B']
        self.assertEqual(self.call(confirm_main,args)[0],0)
        # Approval metadata changes the file hash, but is not a new manuscript.
        self.assertEqual(self.call(confirm_main,args)[0],0)

    def test_explicit_visual_delegation_is_supported_without_redundant_confirmation(self):
        style=self.root/'delegated.md';style.write_text(style_document('signal'))
        code,msg=self.call(confirm_main,[self.content,'--style',style,'--delegate',
                                        '--evidence','Synthetic prior visual authorization: 风格你定，不用再选。'])
        self.assertEqual(code,0,msg)
        code,msg=self.call(build_main,[self.content,'--output',self.output,'--no-strict']);self.assertEqual(code,0,msg)
        self.assertTrue(check(self.output,require_full=True,strict=False)['ok'])

    def text_choice(self,*extra):
        return self.call(confirm_main,[self.content,'--text','--name','Warm editorial system',
                                     '--description','Warm neutral background, dark sans-serif text, restrained orange emphasis, editable semantic graphics, varied page compositions.',
                                     '--evidence','Synthetic global-style test choice only; not a real user reply.',*extra])

    def test_text_global_choice_precedes_page_design_and_needs_no_sample(self):
        value=source_draft('outline.md',source_units(self.outline));write_json(self.content,value)
        with patch('build_deck.prepare',side_effect=AssertionError('Global text approval must not compile pages')):
            code,msg=self.text_choice()
        self.assertEqual(code,0,msg)
        current=read_json(self.content);choice=current['style_selection']
        self.assertEqual(choice['method'],'text-choice');self.assertIn('description',choice)
        self.assertEqual(current['pages'],value['pages'])
        self.assertNotIn('approved_sample',current)
        for key in ('sample_lock_sha256','preview_renderer','preview_page','index_sha256'):self.assertNotIn(key,choice)
        self.assertFalse(list(self.root.glob('*.pptx')))
        self.assertEqual(self.call(build_main,[self.content,'--output',self.output,'--no-strict'])[0],2)
        import jsonschema
        jsonschema.validate(current,read_json(ROOT/'schemas/content.schema.json'))

    def test_text_global_choice_allows_full_native_build_and_page_recomposition(self):
        code,msg=self.text_choice();self.assertEqual(code,0,msg)
        value=read_json(self.content);choice=copy.deepcopy(value['style_selection'])
        value['pages'][0]['design']['layout']='cover-center'
        value['pages'][1]['design']['layout']='horizontal';write_json(self.content,value)
        self.assertEqual(self.call(build_main,[self.content,'--output',self.output,'--no-strict'])[0],0)
        self.assertTrue(check(self.output,require_full=True,strict=False)['ok'])
        self.assertEqual(len(Presentation(self.output).slides),2)
        value['pages'][1]['design']['layout']='vertical';write_json(self.content,value)
        self.assertEqual(self.call(build_main,[self.content,'--output',self.output,'--no-strict'])[0],0)
        self.assertTrue(check(self.output,require_full=True,strict=False)['ok'])
        self.assertEqual(read_json(self.content)['style_selection'],choice)

    def test_explicit_text_choice_releases_old_sample_binding_without_deleting_it(self):
        _,lock=self.choose();old_lock=lock.read_bytes();pages=copy.deepcopy(read_json(self.content)['pages'])
        code,msg=self.text_choice();self.assertEqual(code,0,msg)
        value=read_json(self.content)
        self.assertEqual(value['pages'],pages);self.assertNotIn('approved_sample',value)
        self.assertEqual(lock.read_bytes(),old_lock)
        value['pages'][1]['design']['layout']='horizontal';write_json(self.content,value)
        self.assertEqual(self.call(build_main,[self.content,'--output',self.output,'--no-strict'])[0],0)
        self.assertTrue(check(self.output,require_full=True,strict=False)['ok'])

    def test_text_choice_requires_concrete_description_and_rejects_sample_flags(self):
        before=self.content.read_bytes()
        cases=[['--evidence','Fixture'],['--name','Only a name','--evidence','Fixture'],
               ['--name','Name','--description','Description','--evidence','Fixture','--option','A'],
               ['--name','Name','--description','Description','--evidence','Fixture','--sample','unused.lock.json']]
        for args in cases:
            with self.subTest(args=args):
                self.assertEqual(self.call(confirm_main,[self.content,'--text',*args])[0],2)
                self.assertEqual(self.content.read_bytes(),before)

    def test_text_choice_still_rejects_expired_global_style_and_false_sample_metadata(self):
        self.assertEqual(self.text_choice()[0],0);original=read_json(self.content)
        import jsonschema
        schema=read_json(ROOT/'schemas/content.schema.json')
        for defect in ('theme','description','sample','preview','scope'):
            value=copy.deepcopy(original)
            if defect=='theme':value['style']['density']='dense'
            elif defect=='description':value['style_selection'].pop('description')
            elif defect=='sample':value['approved_sample']='old.lock.json'
            elif defect=='preview':value['style_selection']['preview_page']={'number':1,'pixels':'a'*64}
            else:value['style_selection']['scope']='manuscript'
            write_json(self.content,value)
            with self.subTest(defect=defect):
                self.assertEqual(self.call(build_main,[self.content,'--output',self.output,'--no-strict'])[0],2)
                if defect!='theme':
                    with self.assertRaises(jsonschema.ValidationError):jsonschema.validate(value,schema)

    def test_text_visual_delegation_records_actual_delegation_without_sample(self):
        code,msg=self.text_choice('--delegate');self.assertEqual(code,0,msg)
        value=read_json(self.content);self.assertEqual(value['style_selection']['method'],'delegated')
        self.assertIn('description',value['style_selection']);self.assertNotIn('approved_sample',value)
        self.assertEqual(self.call(build_main,[self.content,'--output',self.output,'--no-strict'])[0],0)
        self.assertTrue(check(self.output,require_full=True,strict=False)['ok'])

    def test_style_changes_or_removed_sample_cannot_reuse_old_confirmation(self):
        _,lock=self.choose();approved=self.content.read_bytes()
        value=read_json(self.content);value.pop('approved_sample');write_json(self.content,value)
        self.assertEqual(self.call(build_main,[self.content,'--output',self.output,'--no-strict'])[0],2)
        self.content.write_bytes(approved)
        style=self.root/'style.md';style.write_text(style.read_text().replace('"comfortable"','"dense"'))
        self.assertEqual(self.call(build_main,[self.content,'--output',self.output,'--no-strict'])[0],2)

    def test_rewriting_the_sample_lock_does_not_reset_the_chosen_benchmark(self):
        _,lock=self.choose();value=read_json(lock);value['scene_sha256']='new-output'
        write_json(lock,value)
        self.assertEqual(self.call(build_main,[self.content,'--output',self.output,'--no-strict'])[0],2)

    def test_actual_font_size_drift_is_detected_after_selected_sample_build(self):
        self.choose()
        self.assertEqual(self.call(build_main,[self.content,'--output',self.output,'--no-strict'])[0],0)
        prs=Presentation(self.output)
        run=next(run for shape in prs.slides[1].shapes if shape.has_text_frame
                 for paragraph in shape.text_frame.paragraphs for run in paragraph.runs if run.text)
        run.font.size=Pt(run.font.size.pt*4/3)  # Regression: px accidentally treated as pt.
        prs.save(self.output)
        self.assertFalse(check(self.output,require_full=True,strict=False)['ok'])

    def test_directions_describe_visual_styles_and_keep_content_specific_names(self):
        proposal={'name':'清透留白','summary':'细线关系图，标题集中，轻量色面。',
                  'reason':'本稿流程关系清楚，适合沿视线连续阅读。','style':{'language':'editorial'}}
        self.assertEqual(directions({'directions':[proposal]})[0]['name'],'清透留白')
        for name in ('可编辑版','Editable PPT','不可编辑型'):
            with self.assertRaises(ValueError):directions({'directions':[{**proposal,'name':name}]})
        with self.assertRaises(ValueError):directions({'directions':[{**proposal,'reason':''}]})

    def test_task_specific_renderer_cannot_be_injected_through_content_input(self):
        self.raw['renderer']='task_builder.py';write_json(self.content,self.raw)
        code,msg=self.call(build_main,[self.content,'--preflight','--no-strict'])
        self.assertEqual(code,2);self.assertIn('未知字段',msg)
        self.assertFalse(self.output.exists())


if __name__=='__main__':unittest.main()

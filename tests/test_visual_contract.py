"""Regressions for text-only outputs that used to pass a graphics-led plan."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from pptx import Presentation
from pptx.util import Inches
from pptx.enum.shapes import MSO_AUTO_SHAPE_TYPE
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from visual_contract import visual_plan_issues, check_graphics, visual_review_issues


class VisualContractTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.path=self.root/'plan.json';self.deck=self.root/'test.pptx'
        self.plan={'mode':'visual','pages':[{'page':1,'objects':[
            {'id':'main','kind':'diagram','source_ids':['P1.S3'],'visible_text':['输入','输出']}],
            'visual':{'object_id':'main','message':'输入经过处理得到输出','form':'输入输出关系',
                      'replaces':['P1.S3'],'bindings':['name:input','name:output'],
                      'relations':[{'type':'left-to-right','members':['name:input','name:output']}]}}]}
        self.units={1:{'P1.S3':'输入经过处理得到输出'}}
        self.prs=Presentation();self.slide=self.prs.slides.add_slide(self.prs.slide_layouts[6])

    def save(self):
        self.path.write_text(json.dumps(self.plan),encoding='utf-8');self.prs.save(self.deck)
        return check_graphics(self.deck,self.path)

    def node(self,name,x,kind='shape'):
        args=(Inches(x),Inches(2),Inches(2),Inches(1))
        shape=self.slide.shapes.add_textbox(*args) if kind=='text' else self.slide.shapes.add_shape(MSO_AUTO_SHAPE_TYPE.RECTANGLE,*args)
        shape.name=name;shape.text=name
        return shape

    def test_mode_visual_cannot_be_only_text_or_a_kind_label(self):
        del self.plan['pages'][0]['visual']
        self.assertTrue(visual_plan_issues(self.plan,self.units))
        self.plan['pages'][0]['objects'][0]['kind']='text'
        self.assertTrue(visual_plan_issues(self.plan,self.units))

    def test_declared_diagram_with_only_text_boxes_fails_actual_file_check(self):
        self.node('input',1,'text');self.node('output',5,'text')
        self.assertFalse(visual_plan_issues(self.plan,self.units))
        self.assertTrue(any('纯文本框' in issue for issue in self.save()))

    def test_native_graphic_parts_and_spatial_encoding_pass_mechanical_check(self):
        self.node('input',1);self.node('output',5)
        self.assertFalse(self.save())
        self.slide.shapes[1].left=Inches(.5)
        self.assertTrue(any('空间编码' in issue for issue in self.save()))

    def test_one_icon_and_text_is_not_a_relationship_diagram(self):
        self.node('input',1);self.node('output',5,'text')
        self.assertTrue(any('图形构件' in issue for issue in self.save()))

    def test_nested_native_parts_are_checked_and_not_mistaken_for_one_text_box(self):
        group=self.slide.shapes.add_group_shape();group.name='composite'
        for name,x in [('input',1),('output',5)]:
            shape=group.shapes.add_shape(MSO_AUTO_SHAPE_TYPE.RECTANGLE,Inches(x),Inches(2),Inches(2),Inches(1))
            shape.name=name
        visual=self.plan['pages'][0]['visual']
        visual['bindings']=['name:composite','name:input']
        visual['relations']=[{'type':'contains','members':['name:composite','name:input']}]
        self.assertFalse(self.save())

    def test_a_claimed_chart_requires_a_real_populated_chart(self):
        visual=self.plan['pages'][0]['visual'];visual['bindings']=['name:plot'];visual['relations']=[]
        self.plan['pages'][0]['objects'][0]['kind']='chart'
        fake=self.node('plot',1,'text')
        self.assertTrue(any('原生图表' in issue for issue in self.save()))
        fake.name='unrelated'
        from pptx.chart.data import CategoryChartData
        from pptx.enum.chart import XL_CHART_TYPE
        data=CategoryChartData();data.categories=['A','B'];data.add_series('series',[2,4])
        shape=self.slide.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED,Inches(1),Inches(2),Inches(6),Inches(3),data)
        shape.name='plot'
        self.assertFalse(self.save())

    def test_large_page_bitmap_cannot_replace_editable_visual_structure(self):
        from PIL import Image
        path=self.root/'fixture.png';Image.new('RGB',(100,75),'white').save(path)
        picture=self.slide.shapes.add_picture(str(path),0,0,width=self.prs.slide_width,height=self.prs.slide_height)
        picture.name='whole-page'
        self.node('input',1);self.node('output',5,'text')
        visual=self.plan['pages'][0]['visual']
        visual['bindings']=['name:whole-page','name:input','name:output']
        self.assertTrue(any('整页' in issue for issue in self.save()))

    def test_aliased_or_missing_objects_fail(self):
        first=self.node('input',1);self.node('output',5)
        visual=self.plan['pages'][0]['visual']
        visual['bindings']=['name:input','id:'+str(first.shape_id)]
        self.assertTrue(any('同一对象' in issue for issue in self.save()))
        visual['bindings']=['name:missing','name:output']
        self.assertTrue(any('不存在' in issue for issue in self.save()))

    def test_long_original_paragraph_cannot_be_claimed_as_replaced_and_copied_again(self):
        text='来自不同渠道的输入需要集中整理，并明确各个阶段的责任角色，持续跟踪处理状态，发现问题后及时反馈与修正，从而保留完整的输入处理输出信息。'
        self.units[1]['P1.S3']=text
        self.plan['pages'][0]['objects'].append({'id':'paragraph','kind':'text','source_ids':['P1.S3'],'visible_text':[text]})
        self.assertTrue(any('整段上屏' in issue for issue in visual_plan_issues(self.plan,self.units)))
        self.plan['verbatim_phrases']=[text]
        self.assertFalse(visual_plan_issues(self.plan,self.units))

    def test_copying_several_short_bullets_into_cards_is_also_flagged(self):
        sources=['各渠道的信息需要汇聚，统一登记后才进入后续处理流程。',
                 '每个处理环节均需明确相应责任角色，并持续跟踪进度。']
        self.units={1:{'P1.S3':sources[0],'P1.S4':sources[1]}}
        self.plan['pages'][0]['objects'][0]['source_ids']=['P1.S3','P1.S4']
        self.plan['pages'][0]['objects'].append({'id':'cards','kind':'text','source_ids':['P1.S3','P1.S4'],'visible_text':sources})
        self.plan['pages'][0]['visual']['replaces']=['P1.S3','P1.S4']
        self.assertTrue(any('原文卡片' in issue for issue in visual_plan_issues(self.plan,self.units)))

    def test_needed_graphic_labels_are_not_forced_to_shorten_just_to_hit_a_word_ratio(self):
        text='输入对象的准确名称与限定条件需要在图中保留，输出对象也须准确标注来源和范围，不能只为了减少文字删去独有信息。'
        self.units[1]['P1.S3']=text
        self.plan['pages'][0]['objects'][0]['visible_text']=[text]
        self.assertFalse(visual_plan_issues(self.plan,self.units))

    def test_real_reading_record_must_reference_the_actual_graph_and_replaced_information(self):
        self.assertTrue(visual_review_issues(self.plan,[{'page':1}]))
        rows=[{'page':1,'visual_reading':{'observed_message':'fixture only',
               'graphic_selectors':['name:input','name:output'],'replaced_source_ids':['P1.S3']}}]
        self.assertFalse(visual_review_issues(self.plan,rows))
        rows[0]['visual_reading']['replaced_source_ids']=[]
        self.assertTrue(visual_review_issues(self.plan,rows))

    def test_text_exception_is_explicit_and_does_not_implicitly_apply_to_other_pages(self):
        self.plan['pages'][0]['visual']={'exception':{'type':'quote','basis':'本页是明确要求保留的完整引语。'}}
        self.assertFalse(visual_plan_issues(self.plan,self.units))
        self.assertTrue(visual_review_issues(self.plan,[{'page':1}]))
        self.assertFalse(visual_review_issues(self.plan,[{'page':1,'visual_reading':{'exception_checked':'fixture quote review'}}]))
        self.plan['mode']='verbatim'
        self.assertTrue(visual_plan_issues(self.plan,self.units))
        self.plan['verbatim_basis']='用户明确要求原文上屏'
        self.assertFalse(visual_plan_issues(self.plan,self.units))


if __name__=='__main__':unittest.main()

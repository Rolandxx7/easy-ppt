"""Actual PPTX bounds: prevent top-heavy layouts without forcing all styles centered."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from pptx import Presentation
from pptx.util import Inches
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from validate_layout import check_deck, digest, evaluate_page, inventory


class LayoutTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.prs=Presentation();self.prs.slide_width=Inches(12.8);self.prs.slide_height=Inches(7.2)
        self.slide=self.prs.slides.add_slide(self.prs.slide_layouts[6])
        self.shape=self.slide.shapes.add_textbox(Inches(2),Inches(3.3),Inches(8.8),Inches(1.8))
        self.shape.name='main';self.shape.text='主体'
        # Full-slide backdrop and footer must not conceal content imbalance.
        self.slide.shapes.add_shape(1,0,0,self.prs.slide_width,self.prs.slide_height).name='background'
        self.slide.shapes.add_textbox(Inches(.5),Inches(6.6),Inches(10),Inches(.3)).name='footer'
        self.deck=self.root/'test.pptx';self.prs.save(self.deck)
        self.plan=self.root/'render-plan.json';self.plan.write_text('{}')
        self.style=self.root/'style.md';self.style.write_text('正文区居中；文字页可按样板上对齐。',encoding='utf-8')
        self.spec={'plan_sha256':digest(self.plan),'style_sha256':digest(self.style),'canvas':[1280,720],
                   'pages':[{'page':1,'groups':[{'id':'body','shapes':['name:main'],
                        'region':[80,200,1120,440],'horizontal':'center','vertical':'center',
                        'min_fill':[.6,.35],'tolerance':4,'style_rule':'L1','rationale':'主图在正文区居中，保持标题和页脚。'}]}]}
        self.path=self.root/'layout.json'

    def check(self):
        self.path.write_text(json.dumps(self.spec,ensure_ascii=False),encoding='utf-8')
        return check_deck(self.deck,self.path,self.plan,self.style)

    def test_centered_body_passes_and_top_heavy_body_fails(self):
        report=self.check();self.assertEqual(report['issues'],[])
        spaces=report['pages'][0]['groups'][0]['free_space']
        self.assertAlmostEqual(spaces['top'],spaces['bottom'])
        self.shape.top=Inches(2);self.prs.save(self.deck)
        self.assertTrue(any('vertical=center' in s for s in self.check()['issues']))

    def test_intentional_top_alignment_passes_and_small_main_visual_fails(self):
        self.shape.top=Inches(2);self.prs.save(self.deck)
        self.spec['pages'][0]['groups'][0]['vertical']='top'
        self.assertFalse(self.check()['issues'])
        self.shape.width=Inches(2);self.prs.save(self.deck)
        self.assertTrue(any('尺度不足' in s for s in self.check()['issues']))

    def test_nested_scaled_group_coordinates_are_measured_in_slide_space(self):
        group=self.slide.shapes.add_group_shape()
        child=group.shapes.add_textbox(Inches(1),Inches(1),Inches(2),Inches(1));child.name='nested'
        group.left=Inches(3);group.top=Inches(4);group.width=Inches(4);group.height=Inches(2)
        self.prs.save(self.deck)
        shape=next(x for x in inventory(self.deck,[1280,720])['pages'][0] if x['name']=='nested')
        for actual,expected in zip(shape['bbox'],[300,400,400,200]):self.assertAlmostEqual(actual,expected)
        group.rotation=15;self.prs.save(self.deck)
        self.spec['pages'][0]['groups'][0]['shapes']=['name:nested']
        self.assertTrue(any('未验证' in s for s in self.check()['issues']))

    def test_zero_height_connectors_can_belong_to_a_real_content_group(self):
        from pptx.enum.shapes import MSO_CONNECTOR
        connector=self.slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT,
            Inches(2),Inches(4.2),Inches(10.8),Inches(4.2))
        connector.name='wire';self.prs.save(self.deck)
        self.spec['pages'][0]['groups'][0]['shapes'].append('name:wire')
        self.assertFalse(self.check()['issues'])

    def test_stale_plan_missing_selector_and_wrong_canvas_fail(self):
        self.plan.write_text('{"changed":true}')
        self.spec['pages'][0]['groups'][0]['shapes']=['name:missing']
        self.spec['canvas']=[1000,1000]
        self.spec['pages'][0]['groups'][0]['region']=[80,200,800,440]
        issues=self.check()['issues']
        self.assertTrue(any('过期' in s for s in issues))
        self.assertTrue(any('比例不同' in s for s in issues))
        self.assertTrue(any('选择器' in s for s in issues))

    def test_duplicate_names_cannot_silently_bind_the_wrong_object(self):
        self.slide.shapes.add_textbox(0,0,Inches(1),Inches(1)).name='main';self.prs.save(self.deck)
        self.assertTrue(any('不唯一' in s for s in self.check()['issues']))
        self.spec['pages'][0]['groups'][0]['shapes']=['id:'+str(self.shape.shape_id)]
        self.assertFalse(self.check()['issues'])

    def test_alignment_and_equal_spacing_use_actual_peer_bounds(self):
        rows=[{'id':'id:'+str(i),'name':str(i),'bbox':[x,y,100,100],'unverified':None}
              for i,(x,y) in enumerate([(100,200),(250,200),(400,200)],1)]
        groups=[{'id':str(i),'shapes':['id:'+str(i)],'region':[0,0,1000,700],
                 'horizontal':'free','vertical':'free','style_rule':'grid','rationale':'peer test'} for i in range(1,4)]
        spec={'page':1,'groups':groups,'relationships':[{'groups':['1','2','3'],'axis':'x','align':'top',
                                                       'gap':[45,55],'equal_gap_tolerance':4}]}
        self.assertFalse(evaluate_page(spec,rows,[1000,700])[0])
        rows[2]['bbox'][0]+=30;rows[2]['bbox'][1]+=20
        issues=evaluate_page(spec,rows,[1000,700])[0]
        self.assertTrue(any('间距不均' in s for s in issues))
        self.assertTrue(any('对齐' in s for s in issues))

    def test_cli_report_and_invalid_policy_return_nonzero(self):
        self.check()
        report=self.root/'report.json'
        command=[sys.executable,str(ROOT/'scripts/validate_layout.py'),str(self.deck),
                 '--layout',str(self.path),'--plan',str(self.plan),'--style',str(self.style),'--report',str(report)]
        r=subprocess.run(command,capture_output=True,text=True)
        self.assertEqual(r.returncode,0,r.stdout+r.stderr)
        self.assertEqual(json.loads(report.read_text())['pptx_sha256'],digest(self.deck))
        self.spec['pages'][0]['groups'][0]['tolerance']=99999
        self.path.write_text(json.dumps(self.spec))
        self.assertEqual(subprocess.run(command,capture_output=True).returncode,2)


if __name__=='__main__':unittest.main()

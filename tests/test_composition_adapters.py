"""Native composition regressions: topology, source preservation and actual files."""
import copy
from contextlib import redirect_stdout, redirect_stderr
from io import StringIO
from pathlib import Path
import sys
import tempfile
import unittest

from PIL import Image
from pptx import Presentation
from pptx.util import Pt

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
from easy_ppt.backend import build, emu
from easy_ppt.composition import split_regions, graph_layers
from easy_ppt.contract import source_units
from easy_ppt.document import write_input
from easy_ppt.page_design import inspect_design
from easy_ppt.themes import available_fonts
from build_deck import prepare, main as generate
from check_deck import check
from confirm_style import main as confirm


class CompositionAdaptersTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name); self.source = self.root/'style.md'; self.deck = self.root/'test.pptx'
        self.outline = self.root/'outline.md'
        self.outline.write_text('## P1 需求登记\n来自多个渠道的需求统一登记，明确负责人，并持续跟踪进度。\n', encoding='utf-8')
        self.graph = {'nodes': [{'id':i, 'ref':1, 'label':label} for i,label in
                               [('a','渠道甲'),('b','渠道乙'),('register','统一登记'),('owner','负责人'),('status','进度跟踪')]],
                      'edges':[{'from':i,'to':'register'} for i in ('a','b')]+[{'from':'register','to':i} for i in ('owner','status')],
                      'caption':{'ref':1,'label':'原文','detail':'来自多个渠道的需求统一登记，明确负责人，并持续跟踪进度。'}}
        self.raw = {'version':3,'outline':'outline.md','style':{'language':'editorial'},'pages':[{'id':'P1','diagram':self.graph,
                    'design':{'message':'渠道汇聚后登记并管理负责人和进度','layout':'layered-down','focus':3,
                              'visual':{'kind':'diagram','refs':[1]}}}]}
        write_input(self.source,self.raw)

    def compile(self, raw=None):
        write_input(self.source,raw or self.raw)
        return prepare(self.source)

    def call(self, fn, args):
        out=StringIO()
        with redirect_stdout(out),redirect_stderr(out):code=fn(list(map(str,args)))
        return code,out.getvalue()

    def test_weighted_regions_fill_the_area_and_reject_invalid_weights(self):
        left,right=split_regions((64,140,1152,480),2,weights=[1.55,1],gap=36)
        self.assertAlmostEqual(left[0],64); self.assertAlmostEqual(right[0]+right[2],1216)
        self.assertAlmostEqual(left[2]/right[2],1.55)
        self.assertAlmostEqual(right[0]-left[0]-left[2],36)
        first,last=split_regions(right,2,vertical=True,gap=24)
        self.assertAlmostEqual(last[1]+last[3],620)
        self.assertAlmostEqual(last[1]-first[1]-first[3],24)
        for weights in ([1,0],[1,float('nan')],[1]):
            with self.assertRaises(ValueError):split_regions((0,0,100,100),2,weights=weights)

    def test_actual_nodes_and_edge_docks_in_both_orientations(self):
        all_nodes=[]
        for orientation in ('layered-down','layered-right'):
            raw=copy.deepcopy(self.raw);raw['pages'][0]['design']['layout']=orientation
            spec,outline,theme,scenes,_=self.compile(raw);build(scenes,theme,self.deck)
            report=inspect_design(self.deck,spec,['P1'],source_units(outline))
            self.assertFalse(report['errors'],report)
            self.assertEqual(sum(n['kind']=='line' and '.graph.edge.' in n['id'] for n in scenes[0]['nodes']),4)
            self.assertEqual(sum(n['kind']=='shape' and '.graph.node.' in n['id'] for n in scenes[0]['nodes']),5)
            self.assertFalse(any(n['kind']=='image' for n in scenes[0]['nodes']))
            all_nodes.append(scenes[0]['nodes'])
        self.assertNotEqual(*all_nodes)

    def test_false_or_unusable_topology_is_rejected(self):
        self.assertEqual(graph_layers(self.graph),[['a','b'],['register'],['owner','status']])
        for defect in ('unknown','duplicate','cycle','orphan','id'):
            raw=copy.deepcopy(self.raw);g=raw['pages'][0]['diagram']
            if defect=='unknown':g['edges'][0]['to']='missing'
            elif defect=='duplicate':g['edges'].append(copy.deepcopy(g['edges'][0]))
            elif defect=='cycle':g['edges'].append({'from':'owner','to':'register'})
            elif defect=='orphan':g['nodes'].append({'id':'orphan','ref':1,'label':'无关系的节点'})
            else:g['nodes'][1]['id']='a'
            with self.subTest(defect=defect),self.assertRaises(ValueError):self.compile(raw)

    def test_actual_connector_movement_and_lost_focus_are_detected(self):
        spec,outline,theme,scenes,_=self.compile();build(scenes,theme,self.deck)
        prs=Presentation(self.deck)
        edge=next(s for s in prs.slides[0].shapes if s.name=='P1.graph.edge.register.owner')
        edge._element.spPr.xfrm.off.x += emu(80)
        focus=next(s for s in prs.slides[0].shapes if s.name=='P1.graph.node.register.label')
        for paragraph in focus.text_frame.paragraphs:
            for run in paragraph.runs:run.font.size=Pt(20)
        prs.save(self.deck)
        report=inspect_design(self.deck,spec,['P1'],source_units(outline))
        self.assertTrue(any('节点边界' in e for e in report['errors']),report)
        self.assertTrue(any('焦点' in e for e in report['errors']),report)

    def test_default_entry_points_preserve_design_and_approval_rules(self):
        self.assertEqual(self.call(generate,[self.source,'--output',self.deck])[0],2)
        code,msg=self.call(confirm,[self.source,'--style',self.source,'--delegate','--evidence','Synthetic test-only visual authorization.'])
        self.assertEqual(code,0,msg)
        code,msg=self.call(generate,[self.source,'--output',self.deck,'--no-strict']);self.assertEqual(code,0,msg)
        self.assertTrue(check(self.deck,require_full=True,strict=False)['ok'])

    def test_straight_edge_crossing_an_unrelated_node_is_rejected(self):
        raw=copy.deepcopy(self.raw);g=raw['pages'][0]['diagram']
        g['nodes']=[n for n in g['nodes'] if n['id'] in ('a','register','owner')]
        g['edges']=[{'from':'a','to':'register'},{'from':'register','to':'owner'},{'from':'a','to':'owner'}]
        raw['pages'][0]['design']['focus']=2
        with self.assertRaisesRegex(ValueError,'穿过无关节点'):self.compile(raw)

    def test_sentence_values_can_be_distributed_only_across_its_bound_nodes(self):
        self.outline.write_text('## P1 登记要求\n3个渠道的需求统一登记，由1名负责人跟踪。\n',encoding='utf-8')
        raw=copy.deepcopy(self.raw);raw['pages'][0]['diagram']={
            'nodes':[{'id':'channels','ref':1,'label':'3个渠道'},
                     {'id':'register','ref':1,'label':'统一登记'},
                     {'id':'owner','ref':1,'label':'1名负责人跟踪'}],
            'edges':[{'from':'channels','to':'register'},{'from':'register','to':'owner'}]}
        raw['pages'][0]['design']['focus']=2
        self.compile(raw)
        raw['pages'][0]['diagram']['nodes'][2]['label']='负责人跟踪'
        raw['pages'][0]['diagram']['caption']={'ref':1,'text':'3个渠道的需求统一登记，由1名负责人跟踪。'}
        with self.assertRaisesRegex(ValueError,'未保留来源'):self.compile(raw)

    def preview_input(self):
        self.outline.write_text('## P1 比较实际样板\n- 纵向阅读\n- 横向过程\n- 突出结果\n- 比较后选择，也可修改；每次只做一张代表页。\n',encoding='utf-8')
        for i,color in enumerate(('white','lightblue','navy')):Image.new('RGB',(640,360),color).save(self.root/f'{i}.png')
        raw=copy.deepcopy(self.raw)
        raw['pages']=[{'id':'P1','alternatives':{'options':[{'ref':i+1,'label':label,'image':f'{i}.png'} for i,label in enumerate(('A 纵向阅读','B 横向过程','C 突出结果'))],
                         'decision':{'ref':4,'label':'比较后选择，也可修改'},'result':{'ref':4,'label':'每次只做一张代表页','detail':'保留试制范围'}},
                       'design':{'message':'一个主预览与两个辅助比较','layout':'focus-previews','focus':1,'visual':{'kind':'previews','refs':[1,2,3]}}}]
        return raw

    def test_asymmetric_previews_execute_focus_and_retain_result_detail(self):
        raw=self.preview_input();runs=[]
        for focus in (1,2):
            raw['pages'][0]['design']['focus']=focus
            spec,outline,theme,scenes,_=self.compile(raw);build(scenes,theme,self.deck)
            report=inspect_design(self.deck,spec,['P1'],source_units(outline));self.assertFalse(report['errors'],report)
            self.assertTrue(any('保留试制范围' in n.get('text','') for n in scenes[0]['nodes']))
            runs.append(scenes[0]['nodes'])
        self.assertNotEqual(*runs)
        image=next(s for s in Presentation(self.deck).slides[0].shapes if s.name=='P1.option1.preview')
        self.assertGreater(image.width,emu(400))

    def test_previews_require_actual_images_and_readable_space(self):
        raw=self.preview_input();raw['pages'][0]['alternatives']['options'][1].pop('image')
        with self.assertRaisesRegex(ValueError,'实际图片'):self.compile(raw)
        raw=self.preview_input();raw['pages'][0]['alternatives']['options'][1]['detail']='这段说明无法在辅助缩略图下按完整字号呈现。'*20
        with self.assertRaises(ValueError):self.compile(raw)

    def test_explicit_available_font_override_reaches_actual_theme(self):
        raw=copy.deepcopy(self.raw);face=sorted(available_fonts())[0]
        raw['style']['overrides']={'font':face}
        _,_,theme,_,_=self.compile(raw)
        self.assertEqual(theme['font'],face)
        self.assertEqual(theme['display_font'],face)


if __name__=='__main__':unittest.main()

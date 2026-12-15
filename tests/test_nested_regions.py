"""Source-based generic composition, native roundtrip and error regressions."""
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path
from PIL import Image
from pptx import Presentation
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from build_deck import prepare
from easy_ppt.backend import build,emu
from easy_ppt.contract import source_units,digest
from easy_ppt.document import write_input
from easy_ppt.page_design import inspect_design,geometry_issues
from easy_ppt.qa import inspect_pptx
from easy_ppt.regions import plan_regions,measure
from easy_ppt.style_selection import content_basis,validate_lock
from easy_ppt.themes import runtime_hash


def leaf(name):return {'type':'component','component':name}


class NestedRegionsTest(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);self.root=Path(tmp.name)
        self.source=self.root/'style.md';self.deck=self.root/'sample.pptx'
        (self.root/'outline.md').write_text('## P1 登记并跟踪需求\n多渠道汇聚到统一登记，再分配负责人和跟踪进度。\n示例来自实际需求。\n条件是确认需求后处理。\n',encoding='utf-8')
        graph={'nodes':[{'id':i,'ref':1,'label':label} for i,label in [('a','甲'),('b','乙'),('reg','登记'),('owner','负责人'),('status','进度')]],'edges':[{'from':a,'to':b} for a,b in [('a','reg'),('b','reg'),('reg','owner'),('reg','status')]]}
        self.raw={'version':3,'outline':'outline.md','style':{'language':'editorial'},'pages':[{'id':'P1','compose':{'components':{'main':{'kind':'diagram','content':graph},'example':{'kind':'text','content':{'ref':2,'text':'示例来自实际需求。'}},'notes':{'kind':'text','content':{'ref':3,'text':'条件是确认需求后处理。'}}},'regions':{'type':'row','weights':[6,4],'children':[leaf('main'),{'type':'column','sizing':'content','children':[leaf('example'),leaf('notes')]}]}},'design':{'message':'汇聚后分支，右侧保留示例及条件','layout':'regions','visual':{'kind':'composite','refs':[1,2,3]}}}]}
    def compile(self,raw=None):
        write_input(self.source,raw or self.raw);return prepare(self.source)
    def actual(self,raw=None):
        spec,outline,theme,scenes,w=self.compile(raw);build(scenes,theme,self.deck)
        report=inspect_design(self.deck,spec,['P1'],source_units(outline));self.assertFalse(report['errors'],report)
        self.assertFalse(inspect_pptx(self.deck,scenes,theme))
        return spec,theme,scenes
    def test_generic_nested_graph_and_content_stack_native_roundtrip(self):
        spec,theme,scenes=self.actual();s=scenes[0]
        self.assertEqual(len(s['regions']),3)
        self.assertEqual(len(s['edges']),4)
        self.assertEqual(len({n['id'] for n in s['nodes']}),len(s['nodes']))
        self.assertEqual(sum(n['id'].endswith('.title') for n in s['nodes']),1)
        self.assertFalse(any('.components.' in n['id'] and '.furniture.' in n['id'] for n in s['nodes']))
        self.assertLess(s['regions'][1]['box'][3],s['regions'][0]['box'][3]/2)
    def test_same_components_rearrange_without_new_page_layout(self):
        _,_,old=self.actual();raw=copy.deepcopy(self.raw)
        raw['pages'][0]['compose']['regions']={'type':'row','weights':[4,6],'children':[{'type':'column','sizing':'content','children':[leaf('notes'),leaf('example')]},leaf('main')]}
        _,_,new=self.actual(raw)
        self.assertEqual(old[0]['design']['layout'],new[0]['design']['layout'])
        a={n['id']:n['box'] for n in old[0]['nodes']};b={n['id']:n['box'] for n in new[0]['nodes']}
        self.assertNotEqual(a['P1.components.main.graph.node.reg.box'],b['P1.components.main.graph.node.reg.box'])
    def test_actual_moved_within_canvas_but_outside_own_region_rejected(self):
        spec,_,_=self.actual();prs=Presentation(self.deck)
        note=next(s for s in prs.slides[0].shapes if s.name=='P1.components.notes.text0.detail');note.left=emu(70);prs.save(self.deck)
        report=inspect_design(self.deck,spec,['P1'],source_units(self.root/'outline.md'))
        self.assertTrue(any('所属区域' in e and 'notes' in e for e in report['errors']),report)
    def test_actual_missing_component_rejected(self):
        spec,_,_=self.actual();prs=Presentation(self.deck)
        for shape in list(prs.slides[0].shapes):
            if '.components.example.' in shape.name:shape._element.getparent().remove(shape._element)
        prs.save(self.deck)
        self.assertTrue(any('组件实际对象缺失' in e for e in inspect_design(self.deck,spec,['P1'],source_units(self.root/'outline.md'))['errors']))
    def test_located_overflow_never_shrinks_or_changes_tree(self):
        raw=copy.deepcopy(self.raw);raw['pages'][0]['compose']['regions']['children'][1]={'type':'column','weights':[99,1],'children':[leaf('example'),leaf('notes')]}
        with self.assertRaisesRegex(ValueError,r'P1.body/1/1.*notes.*可用高度.*需要'):self.compile(raw)
    def test_explicit_min_content_redistribution(self):
        raw=copy.deepcopy(self.raw);raw['pages'][0]['compose']['regions']['children'][1]={'type':'column','weights':[99,1],'fit':'min-content','children':[leaf('example'),leaf('notes')]}
        self.actual(raw)
    def test_bad_region_references_and_unconsumed_fields_rejected(self):
        for defect in ('unknown','duplicate','unused','coordinates','depth','nan','negative','content_weights'):
            raw=copy.deepcopy(self.raw);regions=raw['pages'][0]['compose']['regions']
            if defect=='unknown':regions['children'][0]=leaf('absent')
            elif defect=='duplicate':regions['children'][1]['children'][1]=leaf('example')
            elif defect=='unused':regions['children'][1]['children'].pop()
            elif defect=='coordinates':regions['x']=64
            elif defect=='depth':
                for _ in range(10):regions['children'][0]={'type':'row','children':[regions['children'][0]]}
            elif defect=='nan':regions['weights']=[float('nan'),1]
            elif defect=='negative':regions['gap']=-1
            else:regions['children'][1]['weights']=[1,1]
            with self.subTest(defect=defect),self.assertRaises(ValueError):self.compile(raw)
    def test_two_graphs_namespace_edges_independently(self):
        raw=copy.deepcopy(self.raw);p=raw['pages'][0];p['compose']['components']['example']=copy.deepcopy(p['compose']['components']['main'])
        p['compose']['components']['example']['content']['caption']={'ref':2,'label':'示例来自实际需求。'}
        p['compose']['regions']={'type':'row','weights':[1,1],'children':[leaf('main'),{'type':'column','weights':[9,1],'children':[leaf('example'),leaf('notes')]}]}
        _,_,scenes=self.actual(raw);self.assertEqual(len(scenes[0]['edges']),8)
    def test_node_and_edge_conditions_preserve_topology_and_actual_binding(self):
        raw=copy.deepcopy(self.raw);p=raw['pages'][0]
        p['diagram']=p.pop('compose')['components']['main']['content'];p['diagram']['annotations']=[{'ref':2,'text':'示例来自实际需求。','target':{'node':'reg'}},{'ref':3,'text':'确认后处理。','target':{'edge':['reg','status']}}]
        p['design'].update(layout='layered-down',visual={'kind':'diagram','refs':[1,2,3]})
        spec,theme,scenes=self.actual(raw);self.assertEqual(len(scenes[0]['edges']),4)
        prs=Presentation(self.deck);mark=next(s for s in prs.slides[0].shapes if s.name=='P1.graph.annotation.0.marker');mark.left+=emu(80);prs.save(self.deck)
        self.assertTrue(any('注释标记未绑定' in e for e in inspect_design(self.deck,spec,['P1'],source_units(self.root/'outline.md'))['errors']))
    def test_invalid_annotation_target_rejected(self):
        raw=copy.deepcopy(self.raw);raw['pages'][0]['compose']['components']['main']['content']['annotations']=[{'ref':1,'text':'条件','target':{'edge':['owner','a']}}]
        with self.assertRaisesRegex(ValueError,'目标关系不存在'):self.compile(raw)
    def test_page_role_style_resolution_and_actual_roundtrip(self):
        raw=copy.deepcopy(self.raw);raw['style']['page_defaults']={'title_px':35,'margins':[30,40,60,80]};raw['style']['roles']={'content':{'title_px':39,'footer':False}}
        raw['pages'][0]['page_style']={'title_px':45,'background':'142033','ink':'FFFFFF','muted':'D9DFEA','accent':'92D7FF','panel':'26374D','rule':'587084'}
        _,_,scenes=self.actual(raw);s=scenes[0]
        self.assertEqual(s['page_style']['title_px'],45);self.assertEqual(s['page_style']['margins'],[30,40,60,80])
        self.assertFalse(any('furniture.' in n['id'] for n in s['nodes']))
        self.assertEqual(next(n['size'] for n in s['nodes'] if n['id']=='P1.title'),45)
    def test_style_and_region_changes_invalidate_scene_locks(self):
        spec,theme,scenes=self.actual();lock={'page':'P1','scene_sha256':scenes[0]['sha256'],'theme_sha256':digest(theme),'runtime_sha256':'test-runtime'}
        (self.root/'lock.json').write_text(json.dumps(lock));spec['approved_sample']='lock.json';validate_lock(spec,theme,scenes,self.root,'test-runtime')
        raw=copy.deepcopy(self.raw);raw['pages'][0]['compose']['regions']['weights']=[7,3]
        changed,_,new_theme,new_scenes,_=self.compile(raw);changed['approved_sample']='lock.json'
        with self.assertRaisesRegex(ValueError,'样板'):validate_lock(changed,new_theme,new_scenes,self.root,'test-runtime')
    def test_chart_table_and_image_are_native_region_components(self):
        raw=copy.deepcopy(self.raw);p=raw['pages'][0]
        Image.new('RGB',(320,180),'white').save(self.root/'example.png')
        p['compose']['components']={'main':{'kind':'chart','content':{'ref':1,'type':'column','categories':['甲','乙'],'series':[{'name':'需求','values':[1,2]}]}},'example':{'kind':'table','content':{'ref':2,'rows':[['字段','示例'],['来源','实际需求']]}},'notes':{'kind':'image','content':{'ref':3,'path':'example.png'}}}
        p['compose']['regions']['children'][1]={'type':'column','weights':[1,1],'children':[leaf('example'),leaf('notes')]}
        _,_,scenes=self.actual(raw)
        self.assertEqual({n['kind'] for n in scenes[0]['nodes'] if '.components.' in n['id']},{'chart','table','image'})
    def test_asymmetric_three_images_use_generic_tree(self):
        Image.new('RGB',(320,180),'white').save(self.root/'example.png');raw=copy.deepcopy(self.raw)
        raw['pages'][0]['compose']['components']={name:{'kind':'image','content':{'ref':i,'path':'example.png'}} for i,name in enumerate(('main','example','notes'),1)}
        raw['pages'][0]['compose']['regions']['children'][1].pop('sizing');_,_,scenes=self.actual(raw)
        boxes={r['component']:r['box'] for r in scenes[0]['regions']};self.assertGreater(boxes['main'][2]*boxes['main'][3],2*boxes['example'][2]*boxes['example'][3])

    def test_all_existing_body_components_draw_in_offset_regions(self):
        cases={'claim':{'ref':1,'label':'主张','detail':'有依据'},'points':[{'ref':1,'label':'甲'},{'ref':1,'label':'乙'}],
               'pairs':[{'ref':1,'left':'旧甲','right':'新甲'},{'ref':1,'left':'旧乙','right':'新乙'}],
               'steps':[{'ref':1,'label':'准备'},{'ref':1,'label':'完成'}],
               'cycle':[{'ref':1,'label':'生成'},{'ref':1,'label':'改进'}],
               'timeline':[{'ref':1,'label':'早期'},{'ref':1,'label':'后期'}],
               'metrics':[{'ref':1,'label':'需求','value':12,'unit':'项'}],
               'merge':{'inputs':[{'ref':1,'label':'甲'},{'ref':1,'label':'乙'}],'output':{'ref':1,'label':'汇聚'}},
               'routes':{'paths':[{'ref':1,'label':'甲'},{'ref':1,'label':'乙'}],'output':{'ref':1,'label':'产物'},'check':{'ref':1,'label':'检查'}},
               'alternatives':{'options':[{'ref':1,'label':'甲'},{'ref':1,'label':'乙'}],'decision':{'ref':1,'label':'选择'}},
               'evidence':{'image':{'ref':1,'path':'example.png'},'points':[{'ref':1,'label':'实际证据'}]}}
        Image.new('RGB',(320,180),'white').save(self.root/'example.png')
        for kind,content in cases.items():
            with self.subTest(kind=kind):
                raw=copy.deepcopy(self.raw);p=raw['pages'][0]
                p['compose']['components']={'main':{'kind':kind,'content':content},'side':{'kind':'text','content':[2,3]}}
                p['compose']['regions']={'type':'row','weights':[3,7],'children':[leaf('side'),leaf('main')]}
                self.actual(raw)
    def test_schema_matches_executable_compose_and_annotations(self):
        import jsonschema
        schema=json.loads((ROOT/'schemas/content.schema.json').read_text());jsonschema.Draft202012Validator.check_schema(schema)
        jsonschema.validate(self.raw,schema)
        raw=copy.deepcopy(self.raw);raw['pages'][0]['compose']['components']['main']['content']['annotations']=[{'ref':1,'label':'条件','target':{'node':'reg'}}]
        raw['style']['roles']={'content':{'footer':False}};jsonschema.validate(raw,schema)
        raw['pages'][0]['compose']['regions']['x']=12
        with self.assertRaises(jsonschema.ValidationError):jsonschema.validate(raw,schema)
    def test_candidate_selected_regions_and_page_style_survive_lock(self):
        from unittest.mock import patch
        from contextlib import redirect_stdout,redirect_stderr
        from io import StringIO
        from easy_ppt.contract import write_json,read_json
        from easy_ppt.document import read_input
        from make_style_samples import main as samples
        from confirm_style import main as confirm
        from build_deck import main as generate
        from check_deck import check
        write_input(self.source,self.raw);alternate={'type':'row','weights':[4,6],'children':[{'type':'column','sizing':'content','children':[leaf('example'),leaf('notes')]},leaf('main')]}
        self.assertEqual(content_basis(self.raw,self.root),content_basis(dict(self.raw,pages=[dict(self.raw['pages'][0],compose=dict(self.raw['pages'][0]['compose'],regions=alternate),page_style={'footer':False})]),self.root))
        directions=self.root/'directions.json';write_json(directions,{'directions':[{'name':'示例在左','summary':'左侧说明，右侧关系图','reason':'同一组组件改变阅读顺序','style':{'language':'editorial'},'regions':alternate,'page_style':{'footer':False,'title_px':42}}]})
        out=self.root/'candidates'
        def publish(folder,source,index,*_):write_json(folder/'sample-index.json',index);return 0
        with redirect_stdout(StringIO()),redirect_stderr(StringIO()),patch('make_style_samples.publish',side_effect=publish):
            self.assertEqual(samples([str(self.source),'--page','1','--directions',str(directions),'--output-dir',str(out)]),0)
            self.assertEqual(confirm([str(self.source),'--index',str(out/'sample-index.json'),'--option','A','--evidence','Synthetic test-only regional candidate selection.']),0)
            self.assertEqual(generate([str(self.source),'--output',str(self.deck),'--no-strict']),0)
        selected=read_input(self.source)['pages'][0];self.assertEqual(selected['compose']['regions'],alternate);self.assertFalse(selected['page_style']['footer'])
        self.assertTrue(check(self.deck,require_full=True,strict=False)['ok'])
        expected=read_json(out/'A'/'sample.contract.json')['scenes'][0];actual=read_json(self.deck.with_suffix('.contract.json'))['scenes'][0];self.assertEqual(expected,actual)
    def test_cover_content_ending_roles_have_independent_actual_style(self):
        raw=copy.deepcopy(self.raw);raw['style']['roles']={'cover':{'background':'142033','ink':'FFFFFF','muted':'D9DFEA','accent':'92D7FF','panel':'26374D','rule':'587084','footer':False,'title_px':64},'ending':{'title_px':60,'footer':False}}
        (self.root/'outline.md').write_text('## P1 区域组合\n用组件组织页面。\n## P2 原生对象\n图表保留编辑能力。\n## P3 开始制作\n先决定主次，再安排区域。\n',encoding='utf-8')
        raw['pages']=[{'id':'P1','role':'cover','cover':[{'ref':1,'text':'用组件组织页面。'}],'design':{'message':'组合接口','layout':'cover-left','visual':{'kind':'text','basis':'开场主题'}}},{'id':'P2','claim':{'ref':1,'text':'图表保留编辑能力。'},'design':{'message':'原生编辑','layout':'claim','visual':{'kind':'text','basis':'一句主张'}}},{'id':'P3','role':'ending','cover':[{'ref':1,'text':'先决定主次，再安排区域。'}],'design':{'message':'回到制作任务','layout':'cover-center','visual':{'kind':'text','basis':'收束与下一步'}}}]
        spec,outline,theme,scenes,_=self.compile(raw);build(scenes,theme,self.deck)
        self.assertFalse(inspect_pptx(self.deck,scenes,theme));self.assertFalse(inspect_design(self.deck,spec,['P1','P2','P3'],source_units(outline))['errors'])
        self.assertEqual([s['page_style']['page_role'] for s in scenes],['cover','content','ending'])
        self.assertNotEqual(scenes[0]['page_style']['background'],scenes[1]['page_style']['background'])
        self.assertEqual([next(n['size'] for n in s['nodes'] if n['id'].endswith('.title')) for s in scenes],[64,theme['title_px'],60])
    def test_upstream_extracted_geometry_integrity(self):
        import ast,hashlib
        root=ROOT/'scripts/vendor';record=json.loads((root/'geometry-provenance.json').read_text());p=root/record['local'];src=p.read_text()
        self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(),record['local_sha256'])
        functions={n.name:ast.get_source_segment(src,n).strip() for n in ast.parse(src).body if isinstance(n,ast.FunctionDef)}
        for name,meta in record['symbols'].items():self.assertEqual(hashlib.sha256(functions[name].encode()).hexdigest(),meta['source_symbol_sha256'])

    def test_preview_keys_follow_resolved_page_style_and_native_region_background(self):
        from render_pptx_preview import page_keys
        raw=copy.deepcopy(self.raw)
        raw['pages'][0]['compose']['components']['notes']['style']={'background':'142033','ink':'FFFFFF','muted':'D9DFEA','accent':'92D7FF','panel':'26374D','rule':'587084'}
        _,_,scenes=self.actual(raw)
        self.assertTrue(any(n['id'].endswith('notes.component-background') for n in scenes[0]['nodes']))
        before=page_keys(self.deck,'same-renderer')
        raw['pages'][0]['page_style']={'title_px':46};self.actual(raw)
        self.assertNotEqual(before,page_keys(self.deck,'same-renderer'))
    def test_horizontal_min_content_can_adjust_nested_container_width(self):
        raw=copy.deepcopy(self.raw);regions=raw['pages'][0]['compose']['regions'];regions['weights']=[99,1]
        with self.assertRaisesRegex(ValueError,'可用宽度'):self.compile(raw)
        regions['fit']='min-content'
        # Intrinsic minima prevent collapsing a nested text column. Its full text
        # still has to fit vertically; use concise labels for this width test.
        raw['pages'][0]['compose']['components']['example']['content']={'ref':2,'text':'样例'}
        raw['pages'][0]['compose']['components']['notes']['content']={'ref':3,'text':'条件'}
        self.actual(raw)

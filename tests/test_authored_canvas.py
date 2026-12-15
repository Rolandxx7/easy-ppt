"""Native authoring contract and roundtrip checks; not design-quality evidence."""
import copy,json,sys,tempfile,unittest
from pathlib import Path
from contextlib import redirect_stdout,redirect_stderr
from io import StringIO
from unittest.mock import patch
from PIL import Image
from pptx import Presentation
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from build_deck import prepare,main as generate
from plan_deck import main as plan
from easy_ppt.backend import build,emu
from easy_ppt.contract import write_json,read_json,source_units
from easy_ppt.document import write_input,read_input
from easy_ppt.page_design import inspect_design
from easy_ppt.qa import inspect_pptx
from make_style_samples import main as samples
from confirm_style import main as confirm


class AuthoredCanvasTest(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);self.root=Path(tmp.name);self.input=self.root/'style.md';self.deck=self.root/'deck.pptx'
        (self.root/'outline.md').write_text('## P1 A concrete claim\n42 samples retain their origin and limitations.\n')
        self.raw={'version':3,'outline':'outline.md','style':{'language':'editorial'},'pages':[{'id':'P1','canvas':{'objects':[{'id':'field','type':'shape','box':[0,0,100,100],'fill':'background','decorative':True},{'id':'title','type':'text','ref':'P1.title','text':'A concrete claim','role':'title','box':[6,8,88,15],'size':44},{'id':'count','type':'text','ref':1,'text':'42','role':'display','box':[6,38,25,26],'size':100},{'id':'meaning','type':'text','ref':1,'text':'samples retain their origin and limitations.','role':'body','box':[40,42,53,22]}]},'design':{'message':'Make the fact readable','layout':'authored','visual':{'kind':'authored','refs':['P1.title',1]}}}]}
    def compile(self,raw=None):write_input(self.input,raw or self.raw);return prepare(self.input)
    def actual(self,raw=None):
        spec,outline,theme,scenes,_=self.compile(raw);build(scenes,theme,self.deck)
        self.assertFalse(inspect_pptx(self.deck,scenes,theme));self.assertFalse(inspect_design(self.deck,spec,['P1'],source_units(outline))['errors'])
        return spec,theme,scenes
    def test_full_page_source_owns_frame_and_real_geometry(self):
        _,_,scenes=self.actual();self.assertEqual(len(scenes[0]['nodes']),4+sum('.furniture.' in n['id'] for n in scenes[0]['nodes']))
        old=copy.deepcopy(scenes[0]['nodes']);raw=copy.deepcopy(self.raw);raw['pages'][0]['canvas']['objects'][2]['box'][0]=12
        _,_,scenes=self.actual(raw);self.assertNotEqual(old,scenes[0]['nodes'])
    def test_full_page_source_gets_footer_unless_opted_out_or_cover(self):
        # Authored content pages used to skip furniture(), losing the page number every
        # component page has. Now it is drawn behind authored objects and can be declined.
        _,_,scenes=self.actual();self.assertTrue(any(n['id'].endswith('.furniture.page') for n in scenes[0]['nodes']))
        raw=copy.deepcopy(self.raw);raw['pages'][0]['design']['footer']=False
        _,_,scenes=self.actual(raw);self.assertFalse(any('.furniture.' in n['id'] for n in scenes[0]['nodes']))
        raw=copy.deepcopy(self.raw);raw['pages'][0]['role']='cover'
        _,_,scenes=self.actual(raw);self.assertFalse(any('.furniture.' in n['id'] for n in scenes[0]['nodes']))
        raw=copy.deepcopy(self.raw);raw['pages'][0]['design']['footer']='no'
        with self.assertRaisesRegex(ValueError,'design.footer'):self.compile(raw)
    def test_authored_content_may_not_overlap_the_automatic_footer(self):
        raw=copy.deepcopy(self.raw);raw['pages'][0]['canvas']['objects'].append({'id':'note','type':'text','ref':1,'text':'42','role':'caption','box':[40,94,53,5]})
        # Caught while compiling, before any file is written.
        with self.assertRaisesRegex(ValueError,'automatic footer'):self.compile(raw)
        raw['pages'][0]['design']['footer']=False;self.actual(raw)
    def test_actual_movement_or_native_contour_substitution_is_detected(self):
        raw=copy.deepcopy(self.raw);raw['pages'][0]['canvas']['objects'].append({'id':'move','type':'shape','box':[72,75,15,12],'form':'chevron','fill':'accent','decorative':True})
        spec,theme,scenes=self.actual(raw);prs=Presentation(self.deck);shape=next(s for s in prs.slides[0].shapes if s.name.endswith('.move'));shape.left+=emu(30);prs.save(self.deck)
        self.assertTrue(inspect_design(self.deck,spec,['P1'],source_units(self.root/'outline.md'))['errors'])
        self.assertTrue(inspect_pptx(self.deck,scenes,theme))
    def test_source_number_can_be_split_but_not_hidden_as_decoration(self):
        self.actual();raw=copy.deepcopy(self.raw);raw['pages'][0]['canvas']['objects'][2].update(text='43')
        with self.assertRaisesRegex(ValueError,'lost values'):self.compile(raw)
        raw=copy.deepcopy(self.raw);o=raw['pages'][0]['canvas']['objects'][2];o.pop('ref');o.update(decorative=True,role='marker')
        with self.assertRaisesRegex(ValueError,'lost values'):self.compile(raw)
    def test_invalid_authoring_is_rejected_without_fallback(self):
        for defect in ('overflow','duplicate','field','target','semantic_line','title'):
            raw=copy.deepcopy(self.raw);objects=raw['pages'][0]['canvas']['objects']
            if defect=='overflow':objects[2]['box']=[80,38,25,26]
            elif defect=='duplicate':objects[2]['id']='title'
            elif defect=='field':objects[2]['unsupported_intention']='automatic'
            elif defect=='target':objects.append({'id':'link','type':'connector','from':'count','to':'missing','ref':1})
            elif defect=='semantic_line':objects.append({'id':'rule','type':'line','points':[[10,80],[90,80]],'ref':1})
            else:objects[1]['ref']=1
            with self.subTest(defect=defect),self.assertRaises(ValueError):self.compile(raw)
    def test_text_measurement_returns_object_and_assigned_height(self):
        raw=copy.deepcopy(self.raw);raw['pages'][0]['canvas']['objects'][3]['box'][3]=1
        with self.assertRaisesRegex(ValueError,r'P1.canvas.meaning.*requires.*assigned'):self.compile(raw)
    def test_semantic_links_and_native_path_survive_actual_file(self):
        raw=copy.deepcopy(self.raw);objects=raw['pages'][0]['canvas']['objects'];objects.extend([{'id':'contour','type':'path','box':[40,76,15,12],'paths':[['M',0,50],['L',60,0],['L',100,50],['L',60,100],['Z']],'fill':'accent','line':None,'decorative':True},{'id':'link','type':'connector','from':'count','to':'meaning','ref':1,'arrow':True}])
        _,_,scenes=self.actual(raw);self.assertEqual(len(scenes[0]['edges']),1);self.assertTrue(any(n['kind']=='vector' and n.get('fill') for n in scenes[0]['nodes']))
    def test_declared_image_overlay_is_contained_and_z_order_checked(self):
        Image.new('RGB',(320,180),'white').save(self.root/'photo.png');raw=copy.deepcopy(self.raw);objects=raw['pages'][0]['canvas']['objects']
        objects.insert(2,{'id':'photo','type':'image','box':[3,30,32,40],'path':'photo.png','ref':1,'origin':{'kind':'searched','url':'https://example.com/photo.png'}});objects[3]['overlay_on']='photo'
        _,theme,scenes=self.actual(raw);self.assertEqual(next(n for n in scenes[0]['nodes'] if n['kind']=='image')['origin'],{'kind':'searched','url':'https://example.com/photo.png'});prs=Presentation(self.deck);element=prs.slides[0].shapes[2]._element;element.getparent().remove(element);prs.slides[0].shapes._spTree.append(element);prs.save(self.deck)
        self.assertTrue(any('drawing order' in e for e in inspect_pptx(self.deck,scenes,theme)))
        # A searched picture without its address, or an unknown kind, is rejected at input.
        for bad in ({'kind':'searched'},{'kind':'stock'},{'kind':'generated','url':5}):
            raw['pages'][0]['canvas']['objects'][2]['origin']=bad
            with self.assertRaisesRegex(ValueError,r'P1\.canvas\.photo\.origin'):self.compile(raw)
    def test_regional_canvas_respects_assigned_area_without_page_furniture(self):
        raw=copy.deepcopy(self.raw);page=raw['pages'][0];objects=page.pop('canvas')['objects'][2:];objects[0]['box']=[0,15,35,65];objects[1]['box']=[43,26,55,50]
        objects.append({'id':'link','type':'connector','from':'count','to':'meaning','ref':1})
        page['compose']={'components':{'main':{'kind':'canvas','content':{'objects':objects}},'notes':{'kind':'text','content':{'ref':1,'text':'42 samples retain their origin and limitations.'}}},'regions':{'type':'row','weights':[7,3],'children':[{'type':'component','component':'main'},{'type':'component','component':'notes'}]}}
        page['design'].update(layout='regions',visual={'kind':'composite','refs':[1]});_,_,scenes=self.actual(raw);self.assertEqual(len(scenes[0]['regions']),2)
        names={node['id'] for node in scenes[0]['nodes']}
        for edge in scenes[0]['edges']:
            self.assertIn(edge['from'],names);self.assertIn(edge['to'],names)
    def test_default_init_is_a_source_inventory_not_a_points_page(self):
        with redirect_stdout(StringIO()):self.assertEqual(plan(['--init',str(self.root/'outline.md'),'--output',str(self.input)]),0)
        value=read_input(self.input);self.assertIn('draft',value['pages'][0]);self.assertFalse(any(k in value['pages'][0] for k in ('points','cover','canvas')))
        with self.assertRaisesRegex(ValueError,'source-only draft'):prepare(self.input)
    def test_schema_accepts_authored_page_and_source_inventory(self):
        import jsonschema
        schema=read_json(ROOT/'schemas/content.schema.json');jsonschema.validate(self.raw,schema)
        with redirect_stdout(StringIO()):plan(['--init',str(self.root/'outline.md'),'--output',str(self.input)])
        jsonschema.validate(read_input(self.input),schema)
    def pending_second_page(self):
        with (self.root/'outline.md').open('a') as f:f.write('\n## P2 A second page\n42 samples retain their origin and limitations.\n')
        raw=copy.deepcopy(self.raw)
        raw['pages'].append({'id':'P2','draft':{'sources':[{'ref':'P2.title','text':'A second page'},{'ref':1,'text':'42 samples retain their origin and limitations.'}]},'design':{'status':'pending'}})
        write_input(self.input,raw);return raw
    def test_representative_can_render_before_other_pages_are_designed(self):
        self.pending_second_page();spec,_,_,scenes,_=prepare(self.input,'P1')
        self.assertEqual([p['id'] for p in spec['pages']],['P1','P2'])
        self.assertEqual([s['id'] for s in scenes],['P1'])
        with self.assertRaisesRegex(ValueError,'source-only draft'):prepare(self.input)
        with self.assertRaisesRegex(ValueError,'source-only draft'):prepare(self.input,'P2')
        with self.assertRaisesRegex(ValueError,'无效或重复'):prepare(self.input,'P3')
    def test_global_choice_allows_a_different_page_design_without_reapproval(self):
        self.pending_second_page();out=self.root/'global-sample'
        def publish(folder,source,index,*_):write_json(folder/'sample-index.json',index);return 0
        with redirect_stdout(StringIO()),redirect_stderr(StringIO()),patch('make_style_samples.publish',side_effect=publish):
            self.assertEqual(samples([str(self.input),'--page','1','--languages','editorial','--output-dir',str(out)]),0)
            self.assertEqual(confirm([str(self.input),'--index',str(out/'sample-index.json'),'--option','A','--evidence','Synthetic global-style choice for this fixture only.']),0)
            self.assertEqual(generate([str(self.input),'--output',str(self.deck)]),2)
        value=read_input(self.input);choice=copy.deepcopy(value['style_selection']);lock=(self.root/value['approved_sample']).read_bytes()
        second=copy.deepcopy(value['pages'][0]);second['id']='P2';second['canvas']['objects'][1].update(ref='P2.title',text='A second page')
        second['canvas']['objects'][2]['box'][0]=64;second['canvas']['objects'][3]['box']=[6,42,45,22]
        second['design']['visual']['refs']=['P2.title',1];value['pages'][1]=second;write_input(self.input,value)
        with redirect_stdout(StringIO()),redirect_stderr(StringIO()):self.assertEqual(generate([str(self.input),'--output',str(self.deck),'--no-strict']),0)
        from check_deck import check
        self.assertTrue(check(self.deck,require_full=True,strict=False)['ok'])
        self.assertEqual(read_input(self.input)['style_selection'],choice)
        self.assertEqual((self.root/value['approved_sample']).read_bytes(),lock)
        self.assertEqual(len(Presentation(self.deck).slides),2)
        scenes=read_json(self.deck.with_suffix('.contract.json'))['scenes']
        counts=[next(n for n in s['nodes'] if n['id'].endswith('.canvas.count'))['box'] for s in scenes]
        self.assertNotEqual(counts[0],counts[1])
    def test_selected_authored_candidate_is_restored_with_same_scene(self):
        write_input(self.input,self.raw);proposal=copy.deepcopy(self.raw['pages'][0]['canvas']);proposal['objects'][2]['box'][0]=12
        directions=self.root/'directions.json';write_json(directions,{'directions':[{'name':'Measured fact','summary':'Change the physical position of the same fact','reason':'Author a page, keep semantic content','style':{'language':'editorial'},'canvas':proposal}]})
        out=self.root/'options'
        def publish(folder,source,index,*_):write_json(folder/'sample-index.json',index);return 0
        with redirect_stdout(StringIO()),redirect_stderr(StringIO()),patch('make_style_samples.publish',side_effect=publish):
            self.assertEqual(samples([str(self.input),'--page','1','--directions',str(directions),'--output-dir',str(out)]),0)
            self.assertEqual(confirm([str(self.input),'--index',str(out/'sample-index.json'),'--option','A','--evidence','Synthetic authoring fixture only.']),0)
            self.assertEqual(generate([str(self.input),'--output',str(self.deck),'--no-strict']),0)
        self.assertEqual(read_input(self.input)['pages'][0]['canvas'],proposal)
        self.assertEqual(read_json(out/'A/sample.contract.json')['scenes'],read_json(self.deck.with_suffix('.contract.json'))['scenes'])


class DefaultGateTest(unittest.TestCase):
    """The visual-discipline gate is on unless --no-strict is passed, and that state is provable."""
    setUp=AuthoredCanvasTest.setUp

    def approved(self):
        from check_deck import check,verify_report,main as check_main
        write_input(self.input,self.raw)
        out=self.root/'gate-sample'
        def publish(folder,source,index,*_):write_json(folder/'sample-index.json',index);return 0
        with redirect_stdout(StringIO()),redirect_stderr(StringIO()),patch('make_style_samples.publish',side_effect=publish):
            self.assertEqual(samples([str(self.input),'--page','1','--languages','editorial','--output-dir',str(out)]),0)
            self.assertEqual(confirm([str(self.input),'--index',str(out/'sample-index.json'),'--option','A','--evidence','Synthetic global-style choice for this fixture only.']),0)
        return check,verify_report,check_main

    def run_build(self,*extra):
        with redirect_stdout(StringIO()),redirect_stderr(StringIO()) as err:
            code=generate([str(self.input),'--output',str(self.deck),*extra])
        return code,err.getvalue()

    def test_gate_runs_without_any_flag_and_writes_its_state_into_contract_and_file(self):
        from easy_ppt.backend import discipline_state
        write_input(self.input,self.raw)
        # No image plan in the manuscript: the default build refuses before writing,
        # and the gate runs ahead of every other delivery rule.
        code,err=self.run_build();self.assertEqual(code,2);self.assertIn('image-plan-missing',err);self.assertFalse(self.deck.exists())
        (self.root/'outline.md').write_text('配图：无（测试环境没有生图能力）\n## P1 A concrete claim\n42 samples retain their origin and limitations.\n')
        check,verify_report,_=self.approved()
        code,err=self.run_build();self.assertEqual(code,0,err)
        self.assertEqual(read_json(self.deck.with_suffix('.contract.json'))['discipline'],'enforced')
        self.assertEqual(discipline_state(self.deck),'enforced')
        report=check(self.deck,require_full=True);self.assertTrue(report['ok'],report['errors'])
        self.assertEqual(report['discipline'],'enforced');self.assertTrue(report['strict'])
        # The manuscript said "no images, because ...": the report carries the fixed sentence for the user.
        self.assertIn('没有配图',report['images']['notice']);self.assertEqual(report['images']['pictures'],[])
        path=self.root/'report.json';write_json(path,report)
        self.assertEqual(verify_report(path)[0],True)

    def test_rebuild_without_the_gate_is_rejected_even_with_an_older_report(self):
        from easy_ppt.backend import discipline_state
        check,verify_report,_=self.approved()
        (self.root/'outline.md').write_text('配图：无（测试环境没有生图能力）\n## P1 A concrete claim\n42 samples retain their origin and limitations.\n')
        self.assertEqual(self.run_build()[0],0);write_json(self.root/'report.json',check(self.deck,require_full=True))
        code,err=self.run_build('--no-strict');self.assertEqual(code,0,err)
        self.assertEqual(read_json(self.deck.with_suffix('.contract.json'))['discipline'],'off')
        self.assertEqual(discipline_state(self.deck),'off')
        report=check(self.deck,require_full=True)
        self.assertFalse(report['ok']);self.assertTrue(any('门禁' in e for e in report['errors']),report['errors'])
        # Opting out of strict on the check restores the previous behaviour entirely.
        self.assertTrue(check(self.deck,require_full=True,strict=False)['ok'])
        # The report written for the gated file no longer describes the file on disk.
        ok,reason=verify_report(self.root/'report.json');self.assertFalse(ok);self.assertIn('重新生成',reason)

    def test_single_page_preview_is_exempt_but_marked_as_not_a_delivery(self):
        check,_,_=self.approved()
        code,err=self.run_build('--pages','1');self.assertEqual(code,0,err)
        self.assertEqual(read_json(self.deck.with_suffix('.contract.json'))['discipline'],'preview')

"""Observable selection/risk invariants, not an aesthetic score benchmark."""
import copy
import sys
from pathlib import Path
import unittest
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from easy_ppt.design_risks import choose_points,scene_risks,repetition_risks,composition_fingerprint
from easy_ppt.design import need
from easy_ppt.design_style import load_style
from easy_ppt.layout import Scene


class DesignQualityTest(unittest.TestCase):
    def setUp(self):
        self.theme=load_style({'language':'editorial'},ROOT);self.scene=Scene({'id':'P1'},self.theme)
    def choose(self,items,selected=None):
        return choose_points(items,(64,140,1152,500),self.theme,lambda i,w,s:need(self.scene,i,w,s),selected)
    def test_all_feasible_candidates_are_compared_not_first_fit(self):
        items=[{'label':v,'detail':'必要说明'} for v in ('完整保留来源条件','多渠道统一登记','内容决定视觉载体','按真实样板生成')]
        winner,report=self.choose(items)
        self.assertEqual(len(report['candidates']),3)
        self.assertTrue(all('metrics' in c for c in report['candidates']))
        self.assertEqual(winner,min([c for c in report['candidates'] if c['feasible']],key=lambda c:(c['penalty'],c['columns'])))
        self.assertNotEqual(winner['columns'],4)
    def test_explicit_columns_remain_explicit_even_if_other_candidate_scores_better(self):
        winner,report=self.choose([{'label':'短标签','detail':'说明'}]*4,'columns')
        self.assertEqual(winner['columns'],4);self.assertEqual(report['method'],'explicit');self.assertEqual(len(report['candidates']),1)
        winner,_=self.choose([{'label':'说明','detail':'长内容'*200}]*4,'columns');self.assertIsNone(winner)
    def base(self):return {'id':'P1','body_area':[64,140,1152,500],'nodes':[]}
    def node(self,name,text,x=64,y=140,w=110,h=150,size=25,component='notes'):
        return {'id':'P1.'+name,'kind':'text','text':text,'box':[x,y,w,h],'size':size,'component':component}
    def test_line_break_and_duplicate_risks_locate_actual_objects(self):
        s=self.base();s['nodes']=[self.node('a','文字内容'*5+'字',w=106),self.node('b','同一段文字重复出现需要核对用途',x=300),self.node('c','同一段文字重复出现需要核对用途',x=500)]
        risks=scene_risks(s);self.assertTrue(any(r['code']=='repeated-text' and r['objects']==['P1.b','P1.c'] for r in risks))
        self.assertTrue(any(r['code'] in ('orphan-line','fragmented-text') for r in risks));self.assertTrue(all(r['severity']=='review' for r in risks))
    def test_visual_explanation_duplication_is_reported_not_deleted(self):
        s=self.base();s['nodes']=[self.node('graph.node.'+str(i)+'.label',label,w=300) for i,label in enumerate(('渠道甲','渠道乙','统一登记'))]
        s['nodes'].append(self.node('explanation','来自渠道甲和渠道乙的需求先汇聚到统一登记，再保留条件。',w=500));self.assertIn('diagram-text-repeat',[r['code'] for r in scene_risks(s)])
    def test_density_balance_and_flat_hierarchy_have_measurements(self):
        s=self.base();s['nodes']=[self.node('text'+str(i),'必要文字说明'*8,x=64,y=140+i*50,w=280,h=80) for i in range(6)];s['regions']=[{'component':'notes','path':'body/1','box':[64,140,300,500]}]
        codes={r['code'] for r in scene_risks(s)};self.assertTrue({'dense-region','uneven-space','flat-hierarchy'}<=codes)
    def test_compose_fingerprint_distinguishes_tree_geometry_and_carriers(self):
        a=self.base();a['nodes']=[self.node('components.main.label','主图',x=64,w=650,component='main'),self.node('components.notes.label','说明',x=800,w=350)]
        b=copy.deepcopy(a);b['id']='P2';b['nodes'][0]['box'][0]=500;b['nodes'][1]['box'][0]=64
        c=copy.deepcopy(a);c['id']='P3';c['nodes'][0]['kind']='chart'
        self.assertNotEqual(composition_fingerprint(a),composition_fingerprint(b));self.assertNotEqual(composition_fingerprint(a),composition_fingerprint(c));self.assertFalse(repetition_risks([a,b,c]))
        self.assertTrue(repetition_risks([a,dict(a,id='P2'),dict(a,id='P3')]))

    def test_native_overlap_check_ignores_container_shapes_but_detects_content(self):
        from easy_ppt.design_risks import overlap_issues
        a=self.node('a','必要文字',w=300,h=80);b=self.node('b','其他文字',x=100,y=160,w=300,h=80)
        self.assertTrue(overlap_issues([a,b]))
        container={'id':'P1.panel','kind':'shape','box':[64,140,500,400]}
        self.assertFalse(overlap_issues([a,container]))
    def test_actual_risk_report_reads_the_edited_file_not_frozen_text(self):
        import tempfile
        from pptx import Presentation
        from easy_ppt.backend import build,emu
        from easy_ppt.design_risks import actual_risks
        s=self.base();s['nodes']=[dict(self.node('a','短句',w=100,h=200),font=self.theme['font'],color=self.theme['ink'],bold=False)]
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'deck.pptx';build([s],self.theme,p)
            prs=Presentation(p);shape=prs.slides[0].shapes[0];shape.text='同一句文字在窄栏中反复换行'*4
            for paragraph in shape.text_frame.paragraphs:
                for run in paragraph.runs:
                    from pptx.util import Pt
                    run.font.size=Pt(18.75)
            prs.save(p)
            self.assertIn('fragmented-text',[r['code'] for r in actual_risks(p,[s])])

    def test_upstream_render_cue_extraction_has_recorded_integrity(self):
        import ast,hashlib,json
        root=ROOT/'scripts/vendor';record=json.loads((root/'cues-provenance.json').read_text());p=root/record['local'];source=p.read_text()
        self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(),record['local_sha256'])
        funcs={n.name:ast.get_source_segment(source,n).strip() for n in ast.parse(source).body if isinstance(n,ast.FunctionDef)}
        for name,meta in record['symbols'].items():self.assertEqual(hashlib.sha256(funcs[name].encode()).hexdigest(),meta['source_symbol_sha256'])

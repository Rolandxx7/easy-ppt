"""Observable selection/risk invariants, not an aesthetic score benchmark."""
import copy
import sys
from pathlib import Path
import unittest
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from easy_ppt.design_risks import (choose_points,scene_risks,repetition_risks,composition_fingerprint,
    carrier_pace_risks,carrier_mix,_body_nodes)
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

    def test_canvas_title_prefix_does_not_count_as_body_text(self):
        s=self.base()
        s['nodes']=[{'id':'P3.canvas.title','kind':'text','text':'页面标题','box':[64,140,900,60],'size':44},
                    {'id':'P3.canvas.a','kind':'text','text':'正文说明','box':[64,300,300,80],'size':18}]
        body=_body_nodes(s['nodes'])
        self.assertEqual([n['id'] for n in body],['P3.canvas.a'])

    def test_text_wall_is_reported_with_observable_ratio(self):
        s=self.base();s['nodes']=[self.node('canvas.n'+str(i),'同级说明文字'+str(i),x=64+i*140,w=120,h=160) for i in range(5)]
        risks=scene_risks(s);wall=[r for r in risks if r['code']=='text-wall']
        self.assertEqual(len(wall),1);self.assertEqual(wall[0]['evidence']['text_ratio'],1.0)
        self.assertEqual(wall[0]['severity'],'review')

    def test_graphic_carrier_suppresses_text_wall_and_flat_hierarchy(self):
        s=self.base();s['nodes']=[self.node('canvas.n'+str(i),'同级说明文字'+str(i),x=64+i*140,w=120,h=160) for i in range(6)]
        s['nodes'].append({'id':'P1.canvas.chart','kind':'chart','box':[700,300,400,300]})
        codes={r['code'] for r in scene_risks(s)}
        self.assertNotIn('text-wall',codes);self.assertNotIn('flat-hierarchy',codes)

    def test_display_anchor_suppresses_flat_hierarchy(self):
        s=self.base();s['nodes']=[self.node('canvas.n'+str(i),'同级说明文字'+str(i),x=64+i*130,w=110,h=160,size=18) for i in range(6)]
        s['nodes'].append(self.node('canvas.big','34',x=900,y=200,w=200,h=200,size=88))
        self.assertNotIn('flat-hierarchy',{r['code'] for r in scene_risks(s)})

    def test_flat_sequence_detects_text_walls_across_changed_headings(self):
        scenes=[]
        for i in range(3):
            s=self.base();s['id']='P'+str(i+2)
            s['nodes']=[{'id':s['id']+'.canvas.title','kind':'text','text':'不同标题'+str(i),'box':[64,140,900,60],'size':44-i},
                        self.node('canvas.n0','说明甲',x=64,w=200,h=160,size=18),
                        self.node('canvas.n1','说明乙',x=300,w=200,h=160,size=18),
                        self.node('canvas.n2','说明丙',x=536,w=200,h=160,size=18),
                        self.node('canvas.n3','说明丁',x=64,y=400,w=200,h=100,size=18)]
            scenes.append(s)
        self.assertTrue(any(r['code']=='flat-sequence' for r in repetition_risks(scenes)))
        scenes[1]['nodes'].append({'id':'P3.canvas.chart','kind':'chart','box':[800,200,300,300]})
        self.assertFalse(any(r['code']=='flat-sequence' for r in repetition_risks(scenes)))

    def test_carrier_mix_reports_text_share(self):
        s=self.base();s['nodes']=[self.node('canvas.n0','说明',w=200),{'id':'P1.canvas.chart','kind':'chart','box':[600,200,300,300]}]
        mix=carrier_mix(s)
        self.assertEqual((mix['text'],mix['graphic'],mix['total']),(1,1,2))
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

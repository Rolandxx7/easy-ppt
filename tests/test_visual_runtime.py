"""Visual object execution plus flexible per-page manuscripts."""
import copy
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path
from pptx import Presentation
from pptx.oxml.ns import qn

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from easy_ppt.contract import source_units,read_json
from easy_ppt.themes import load_theme
from easy_ppt.layout import compile_deck,compile_page
from easy_ppt.backend import build
from easy_ppt.qa import inspect_pptx
import render_style_gallery as gallery


class VisualRuntimeTest(unittest.TestCase):
    def test_flexible_manuscript_without_leads_or_field_labels(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'outline.md';path.write_text('## P1 一句主张\n直接说清价值。\n\n## P2\n- 甲 → 乙\n',encoding='utf-8')
            units=source_units(path)
            self.assertEqual(units,{'P1.title':'一句主张','P1.body.1':'直接说清价值。','P2.body.1':'甲 → 乙'})
            self.assertNotIn('P1.lead',units)

    def test_missing_title_and_lead_create_no_placeholder_objects(self):
        page={'id':'P1','recipe':'statement','relation':'statement','items':[{'label':'直接开始','source':['P1.body.1']}]}
        scene=compile_page(page,load_theme('drafting'),{'P1.body.1':'直接开始'},ROOT)
        self.assertNotIn('P1.title',{n['id'] for n in scene['nodes']})
        self.assertNotIn('P1.lead',{n['id'] for n in scene['nodes']})

    def test_no_lead_releases_space_in_visual_composition(self):
        spec=read_json(ROOT/'examples/visual-deck.json');page=copy.deepcopy(spec['pages'][2])
        units=source_units(ROOT/'examples/visual-outline.md');theme=load_theme(spec['theme'])
        no_lead=compile_page(page,theme,units,ROOT/'examples')
        units['P3.lead']='这页需要补充说明'
        with_lead=compile_page(page,theme,units,ROOT/'examples')
        a=next(n['box'][1] for n in no_lead['nodes'] if n['id']=='P3.object0.paper')
        b=next(n['box'][1] for n in with_lead['nodes'] if n['id']=='P3.object0.paper')
        self.assertLess(a,b)

    def test_editable_visual_compositions_and_path_tamper(self):
        spec=read_json(ROOT/'examples/visual-deck.json');units=source_units(ROOT/'examples/visual-outline.md')
        theme=load_theme(spec['theme']);scenes,_=compile_deck(spec,theme,units,ROOT/'examples')
        self.assertFalse(any(n['id']=='P5.lead' for n in scenes[4]['nodes']))
        self.assertTrue(any(n['kind']=='vector' for n in scenes[0]['nodes']))
        self.assertTrue(any(n['id'].endswith('.selection') for n in scenes[0]['nodes']))
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'visual.pptx';build(scenes,theme,path)
            self.assertEqual(inspect_pptx(path,scenes,theme),[])
            prs=Presentation(path)
            shape=next(s for s in prs.slides[0].shapes if s._element.find('.//'+qn('a:custGeom')) is not None)
            self.assertNotEqual(shape.shape_type,13)
            point=shape._element.find('.//'+qn('a:custGeom')).find('.//'+qn('a:pt'));point.set('x','9999')
            prs.save(path)
            self.assertTrue(any('图标路径变化' in e for e in inspect_pptx(path,scenes,theme)))

    def test_composition_must_match_information_relation(self):
        spec=read_json(ROOT/'examples/visual-deck.json');page=spec['pages'][1];page['composition']='artifact-process'
        with self.assertRaisesRegex(ValueError,'不匹配'):compile_page(page,load_theme(spec['theme']),source_units(ROOT/'examples/visual-outline.md'),ROOT/'examples')

    def test_bundled_icon_provenance_and_paths(self):
        root=ROOT/'assets/icons/lucide';manifest=read_json(root/'provenance.json')
        for entry in manifest['files']:
            self.assertEqual(hashlib.sha256((root/entry['local']).read_bytes()).hexdigest(),entry['sha256'])
        self.assertEqual(hashlib.sha256((root/'native-paths.json').read_bytes()).hexdigest(),manifest['normalized_paths']['sha256'])
        self.assertEqual(len(read_json(root/'native-paths.json')),16)

    def test_style_gallery_accepts_unlabelled_or_no_lead_manuscript(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'choices.json'
            for content in ('一句主张就能开始。',{'title':'怎样开始','body':'直接说需求'}):
                payload={'page':'P8','approved_content':content,'candidates':[{'name':'方向 A','image':str(ROOT/'examples/samples/journal.png'),'render_kind':'pptx-render'}]}
                path.write_text(json.dumps(payload),encoding='utf-8')
                entries,page,approved=gallery.load_candidates(path)
                document=gallery.render(entries,page=page,approved_content=approved)
                self.assertNotIn('导语：',document)


if __name__=='__main__':unittest.main()

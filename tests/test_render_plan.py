"""Information mapping, style-based copy, and review freshness regressions.

Review records and PNGs here are fixtures, not evidence of real semantic review.
"""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from render_plan import digest, load_plan, source_units, check_review

OUTLINE = '''# 需求管理
## P1
标题：需求管理
导语：需求集中处理
正文：
- 多个渠道的需求统一登记，明确负责人并持续跟踪进度。
- 已登记10条需求。
'''


class RenderPlanTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.outline = self.root / 'outline.md'
        self.style = self.root / 'style.md'
        self.plan_path = self.root / 'render-plan.json'
        self.outline.write_text(OUTLINE, encoding='utf-8')
        self.style.write_text('已选定：visual。提炼标签，语义图形表达，保留信息。', encoding='utf-8')
        self.plan = {
            'outline_sha256': digest(self.outline), 'style_sha256': digest(self.style),
            'mode': 'visual', 'verbatim_phrases': ['需求管理'], 'pages': [{
                'page': 1, 'objects': [
                    {'id': 'title', 'kind': 'text', 'source_ids': ['P1.S1'],
                     'visible_text': ['需求管理'], 'meaning': '保留标题'},
                    {'id': 'diagram', 'kind': 'diagram', 'source_ids': ['P1.S2', 'P1.S3'],
                     'visible_text': ['多渠道', '统一登记', '负责人', '持续跟踪'],
                     'meaning': '多渠道汇入集中登记，管理区包含负责人和持续进度跟踪'},
                    {'id': 'metric', 'kind': 'text', 'source_ids': ['P1.S4'],
                     'visible_text': ['已登记10条'], 'meaning': '保留已登记的10条需求，非计划数'}]}]}
        self.plan['pages'][0]['visual'] = {
            'object_id':'diagram','message':'多渠道汇入统一登记，管理包含负责人与进度。',
            'form':'汇聚与管理示意','replaces':['P1.S2','P1.S3'],
            'bindings':['name:v-input','name:v-register'],
            'relations':[{'type':'left-to-right','members':['name:v-input','name:v-register']}]
        }
        self.save_plan()

    def reading(self):
        return {'observed_message':'Synthetic record for mechanics only, not a real rendered reading.',
                'graphic_selectors':['name:v-input','name:v-register'],
                'replaced_source_ids':['P1.S2','P1.S3']}

    def save_plan(self):
        self.plan_path.write_text(json.dumps(self.plan, ensure_ascii=False), encoding='utf-8')

    def load(self):
        self.save_plan()
        return load_plan(self.plan_path, self.outline, self.style)

    def test_condensed_diagram_preserves_mapping_not_full_paragraphs(self):
        expected, issues = self.load()
        self.assertEqual(issues, [])
        self.assertNotIn('多个渠道的需求统一登记', ''.join(expected[1]))
        self.assertEqual(len(source_units(self.outline)[1]), 4)

    def test_missing_unknown_mapping_and_invented_numbers_fail(self):
        self.plan['pages'][0]['objects'][1]['source_ids'] = ['P1.S99']
        self.plan['pages'][0]['objects'][2]['visible_text'] = ['已登记100条']
        _, issues = self.load()
        self.assertTrue(any('信息未映射' in s for s in issues))
        self.assertTrue(any('未知' in s for s in issues))
        self.assertTrue(any('数字' in s for s in issues))

    def test_stale_sources_protected_copy_and_verbatim_mode_fail(self):
        self.style.write_text('改为完整原文', encoding='utf-8')
        self.plan['mode'] = 'verbatim'
        self.plan['verbatim_phrases'] = ['不存在的引语']
        _, issues = self.load()
        self.assertTrue(any('style_sha256' in s for s in issues))
        self.assertTrue(any('逐字模式' in s for s in issues))
        self.assertTrue(any('要求逐字' in s for s in issues))

    def test_review_must_cover_all_units_and_bind_files(self):
        from PIL import Image
        image = self.root / 'fixture.png'
        Image.new('RGB', (10, 10), 'white').save(image)
        pptx = self.root / 'fixture.pptx'
        pptx.write_bytes(b'fixture bytes for digest checks only')
        review_path = self.root / 'content-review.json'
        review = {'plan_sha256': digest(self.plan_path), 'pptx_sha256': digest(pptx), 'pages': [{
            'page': 1, 'render': image.name, 'render_sha256': digest(image),
            'checked_source_ids': list(source_units(self.outline)[1]),
            'information_preserved': True, 'expression_matches_style': True,
            'visual_reading': self.reading(),
            'notes': 'Fixture for record integrity checks, not an actual slide review.'}]}
        review_path.write_text(json.dumps(review), encoding='utf-8')
        self.assertEqual(check_review(review_path, self.plan_path, pptx, self.outline), [])
        pptx.write_bytes(b'changed deck')
        self.assertTrue(check_review(review_path, self.plan_path, pptx, self.outline))
        self.assertTrue(check_review(None, self.plan_path, pptx, self.outline))
        review['pptx_sha256'] = digest(pptx)
        review['pages'][0]['checked_source_ids'].pop()
        review_path.write_text(json.dumps(review), encoding='utf-8')
        self.assertTrue(any('全部信息' in s for s in check_review(review_path, self.plan_path, pptx, self.outline)))

    def test_final_pptx_uses_plan_and_catches_added_copy(self):
        from pptx import Presentation
        from pptx.util import Inches
        from verify_handoff import slide_texts
        prs = Presentation()
        slide = prs.slides.add_slide(prs.slide_layouts[6])
        for obj in self.plan['pages'][0]['objects']:
            for text in obj['visible_text']:
                box = slide.shapes.add_textbox(Inches(1), Inches(1), Inches(6), Inches(.4))
                box.text = text
        deck = self.root / '测试.pptx'
        prs.save(deck)
        expected, issues = self.load()
        self.assertEqual(issues, [])
        self.assertEqual(''.join(expected[1]), slide_texts(deck)[0][0])
        command = [sys.executable, str(ROOT / 'scripts/verify_handoff.py'), str(deck),
                   '--outline', str(self.outline), '--style', str(self.style), '--plan', str(self.plan_path)]
        result = subprocess.run(command, text=True, capture_output=True)
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertIn('缺少实际 PPTX', result.stdout)  # no fake semantic pass
        self.assertIn('缺少逐页布局规范', result.stdout)
        self.assertIn('主图', result.stdout)
        from pptx.enum.shapes import MSO_AUTO_SHAPE_TYPE
        for name,x in [('v-input',1),('v-register',4)]:
            shape=slide.shapes.add_shape(MSO_AUTO_SHAPE_TYPE.RECTANGLE,Inches(x),Inches(3),Inches(1),Inches(1))
            shape.name=name
        prs.save(deck)
        # A synthetic record tests mechanics only; no semantic or renderer claim.
        from PIL import Image
        image = self.root / 'fixture.png'
        Image.new('RGB', (100, 75), 'white').save(image)
        review = self.root / 'content-review.json'
        review.write_text(json.dumps({
            'plan_sha256': digest(self.plan_path), 'pptx_sha256': digest(deck),
            'pages': [{'page': 1, 'render': image.name, 'render_sha256': digest(image),
                       'checked_source_ids': list(source_units(self.outline)[1]),
                       'information_preserved': True, 'expression_matches_style': True,
                       'visual_reading': self.reading(),
                       'notes': 'Synthetic record to verify final CLI contract, not real visual review.'}]
        }), encoding='utf-8')
        layout = self.root / 'layout.json'
        layout.write_text(json.dumps({
            'plan_sha256': digest(self.plan_path), 'style_sha256': digest(self.style),
            'canvas': [prs.slide_width/9144, prs.slide_height/9144],
            'pages': [{'page': 1, 'groups': [{
                'id': 'text-fixture', 'shapes': ['id:'+str(shape.shape_id) for shape in slide.shapes if shape.name not in ('v-input','v-register')],
                'region': [100, 100, 600, 40], 'horizontal': 'left', 'vertical': 'top',
                'style_rule': 'fixture', 'rationale': 'Text contract fixture; geometry intentionally fixed.'
            }]}]
        }), encoding='utf-8')
        command += ['--review', str(review), '--layout', str(layout)]
        from test_style_anchor import fixture, observations
        anchor, realization = fixture(self.root, self.style, deck, image,
            {'input':['name:v-input'],'register':['name:v-register']},
            [{'id': name, 'meaning':name, 'bbox':[x/10, 3/7.5, 1/10, 1/7.5], 'tolerance':.005}
             for name,x in [('input',1),('register',4)]])
        record=json.loads(review.read_text())
        record.update(style_anchor_sha256=digest(anchor),style_realization_sha256=digest(realization))
        record['pages'][0].update(render_sha256=digest(image),style_comparison=observations(),
                                 anchor_bindings={'input':['name:v-input'],'register':['name:v-register']})
        review.write_text(json.dumps(record),encoding='utf-8')
        command += ['--anchor', str(anchor), '--realization', str(realization)]
        result = subprocess.run(command, text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        slide.shapes.add_textbox(Inches(1), Inches(2), Inches(6), Inches(.4)).text = '全国第一'
        prs.save(deck)
        result = subprocess.run(command, text=True, capture_output=True)
        self.assertEqual(result.returncode, 2)
        self.assertIn('文字契约之外', result.stdout)

    def test_html_validation_accepts_planned_labels_and_rejects_tamper(self):
        html = self.root / 'slides.html'
        parts = []
        for i, text in enumerate(t for o in self.plan['pages'][0]['objects'] for t in o['visible_text']):
            parts.append('<p data-x="80" data-y="%d" data-w="600" data-h="40">%s</p>' % (60 + 70*i, text))
        html.write_text('<body data-w="1280" data-h="720"><section class="slide">' + ''.join(parts) + '</section></body>', encoding='utf-8')
        cmd = [sys.executable, str(ROOT / 'scripts/validate_deck.py'), str(html), '--outline', str(self.outline),
               '--style', str(self.style), '--plan', str(self.plan_path), '--strict']
        result = subprocess.run(cmd, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        html.write_text(html.read_text(encoding='utf-8').replace('已登记10条', '已登记100条'), encoding='utf-8')
        self.assertNotEqual(subprocess.run(cmd, capture_output=True).returncode, 0)


if __name__ == '__main__':
    unittest.main()

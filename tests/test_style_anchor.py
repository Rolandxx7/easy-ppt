"""Synthetic images/reviews test mechanics only; no real visual QA is claimed."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from PIL import Image
from pptx import Presentation
from pptx.enum.shapes import MSO_AUTO_SHAPE_TYPE
from pptx.util import Inches

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
from style_anchor import check_style, digest, freeze


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False), encoding='utf-8')


def observations():
    return dict(composition='Fixture: stage columns retain independent regions.',
                hierarchy='Fixture: main diagram above detail.',
                graphic_language='Fixture: stage forms and connecting direction retained.',
                spacing_color='Fixture: whitespace and color roles retained.',
                differences=[], unresolved=[])


def fixture(root, style, deck, image, bindings, anchors):
    draft = root/'anchor-draft.json'
    write(draft, dict(page=1, selection_basis='Synthetic user-choice fixture, not real approval.',
                      intent='Three stages left to right', critical_features=['Stage order and scale'],
                      anchors=anchors))
    anchor = root/'style-anchor.json'
    freeze(draft, style, image, anchor)
    source = root/'fixture_builder.py'
    source.write_text('# Synthetic implementation artifact; not a real reusable builder.\n')
    record = root/'style-realization.json'
    def artifact(path): return dict(path=path.name, sha256=digest(path))
    write(record, dict(anchor_sha256=digest(anchor), pptx=artifact(deck), render=artifact(image),
                       rendered_pptx_sha256=digest(deck), page=1, bindings=bindings,
                       implementation=[artifact(source)], rebuild='Synthetic fixture only',
                       comparison=observations()))
    return anchor, record


class StyleAnchorTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.style = self.root/'style.md'
        self.style.write_text('Three horizontal stage transformations, editable objects.')
        self.image = self.root/'selected.png'
        Image.new('RGB', (1000, 600), 'white').save(self.image)
        self.deck = self.root/'sample.pptx'
        self.make_deck()
        self.bindings = {'stage-'+str(i): ['name:stage-'+str(i)] for i in range(3)}
        self.regions = [dict(id='stage-'+str(i), meaning='Stage '+str(i),
                             bbox=[.1+.3*i, .3, .2, .4], tolerance=.005) for i in range(3)]
        self.anchor, self.realized = fixture(self.root, self.style, self.deck, self.image,
                                             self.bindings, self.regions)
        self.review = self.root/'content-review.json'
        self.write_review()

    def make_deck(self, transposed=False):
        prs = Presentation()
        prs.slide_width, prs.slide_height = Inches(10), Inches(6)
        slide = prs.slides.add_slide(prs.slide_layouts[6])
        for i in range(3):
            box = ([1+3*i, 1.8, 2, 2.4] if not transposed else [1, .6+1.6*i, 8, 1.2])
            shape = slide.shapes.add_shape(MSO_AUTO_SHAPE_TYPE.RECTANGLE, *(Inches(v) for v in box))
            shape.name, shape.text = 'stage-'+str(i), 'Stage '+str(i)
        prs.save(self.deck)

    def write_review(self):
        write(self.review, dict(pptx_sha256=digest(self.deck), style_anchor_sha256=digest(self.anchor),
                                style_realization_sha256=digest(self.realized), pages=[dict(
                                    page=1, render=self.image.name, render_sha256=digest(self.image),
                                    anchor_bindings=self.bindings, style_comparison=observations())]))

    def check(self):
        return check_style(self.anchor, self.realized, self.style, self.deck, self.review)

    def test_pilot_and_final_with_original_geometry_pass_mechanical_checks(self):
        self.assertEqual(self.check(), [])
        run = subprocess.run([sys.executable, str(ROOT/'scripts/style_anchor.py'), '--check-pilot',
                              '--anchor', str(self.anchor), '--realization', str(self.realized),
                              '--style', str(self.style)], capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stdout+run.stderr)

    def test_horizontal_stages_changed_to_rows_fail_even_with_fresh_new_plan(self):
        self.make_deck(transposed=True)
        realized = json.loads(self.realized.read_text())
        realized['pptx']['sha256'] = realized['rendered_pptx_sha256'] = digest(self.deck)
        write(self.realized, realized)
        self.write_review()  # Even self-issued fresh records cannot change the old bounds.
        self.assertTrue(any('构图偏离' in issue for issue in self.check()))

    def test_original_cannot_be_overwritten_and_tampering_is_detected(self):
        with self.assertRaises(ValueError):
            freeze(self.root/'anchor-draft.json', self.style, self.image, self.anchor)
        value = json.loads(self.anchor.read_text())
        (self.anchor.parent/value['reference']['path']).write_bytes(b'changed')
        with self.assertRaises(ValueError): self.check()

    def test_missing_reuse_source_or_stale_style_fails(self):
        self.style.write_text('changed after selection')
        self.assertTrue(any('style.md 已变化' in issue for issue in self.check()))
        (self.root/'fixture_builder.py').unlink()
        with self.assertRaises(ValueError): self.check()

    def test_old_image_and_unresolved_comparison_do_not_pass(self):
        value = json.loads(self.realized.read_text())
        value['rendered_pptx_sha256'] = 'old'
        value['comparison']['unresolved'] = ['Main visual lost']
        write(self.realized, value); self.write_review()
        issues = self.check()
        self.assertTrue(any('渲染记录已过期' in issue for issue in issues))
        self.assertTrue(any('未处理' in issue for issue in issues))

    def test_bitmap_pilot_cannot_substitute_for_editable_implementation(self):
        prs = Presentation()
        prs.slide_width, prs.slide_height = Inches(10), Inches(6)
        prs.slides.add_slide(prs.slide_layouts[6]).shapes.add_picture(str(self.image), 0, 0, prs.slide_width, prs.slide_height)
        prs.save(self.deck)
        value = json.loads(self.realized.read_text())
        value['pptx']['sha256'] = value['rendered_pptx_sha256'] = digest(self.deck)
        write(self.realized, value); self.write_review()
        self.assertTrue(any('可编辑内容对象' in issue for issue in self.check()))

    def test_missing_anchor_never_gets_a_full_plan_pass(self):
        self.assertTrue(check_style(None, None, self.style))
        value = json.loads(self.review.read_text())
        del value['pages'][0]['anchor_bindings']
        write(self.review, value)
        self.assertTrue(any('全部关键区域' in issue for issue in self.check()))

    def test_native_table_cells_can_implement_approved_horizontal_regions(self):
        from style_anchor import geometry
        prs = Presentation()
        prs.slide_width, prs.slide_height = Inches(10), Inches(6)
        table = prs.slides.add_slide(prs.slide_layouts[6]).shapes.add_table(
            1, 3, Inches(1), Inches(1.8), Inches(8), Inches(2.4))
        table.name = 'stage-table'
        prs.save(self.deck)
        anchor = json.loads(self.anchor.read_text())
        # These bounds come from the synthetic approved reference, not the output.
        anchor['anchors'] = [dict(id='stage-'+str(i), meaning='Stage '+str(i),
            bbox=[.1+i*8/30,.3,8/30,.4],tolerance=.005) for i in range(3)]
        bindings = {'stage-'+str(i):['name:stage-table/cell:0:'+str(i)] for i in range(3)}
        self.assertEqual(geometry(self.deck,1,anchor,bindings),[])
        anchor['anchors'][0]['bbox'][1] = .1
        self.assertTrue(geometry(self.deck,1,anchor,bindings))


if __name__ == '__main__': unittest.main()

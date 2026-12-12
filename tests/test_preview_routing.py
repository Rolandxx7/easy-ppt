"""Exercise the host handoff without a desktop or a local Office installation."""
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image
from pptx import Presentation

SCRIPTS = Path(__file__).resolve().parents[1] / 'scripts'
sys.path.insert(0, str(SCRIPTS))
from easy_ppt.contract import read_json, write_json
from render_pptx_preview import main as preview
from make_style_samples import main as samples
from confirm_style import main as confirm
from build_deck import main as build


class PreviewRoutingTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.out = self.root / 'preview'
        self.deck = self.root / 'a.pptx'
        self.host = patch.dict(os.environ, EASY_PPT_HOST_RENDERER='test-host/font-set-1')
        self.host.start()
        self.addCleanup(self.host.stop)

    def supply(self, out, color='teal'):
        request, = out.glob('host-jobs/*/request.json')
        for n in read_json(request)['pages']:
            Image.new('RGB', (320,180), color).save(request.parent / f'page-{n}.png')

    def test_host_route_precedes_any_local_office_probe(self):
        prs = Presentation()
        prs.slide_width, prs.slide_height = 16000000, 9000000
        prs.slides.add_slide(prs.slide_layouts[6])
        prs.save(self.deck)
        args = [str(self.deck), '--output-dir', str(self.out)]
        with patch('render_pptx_preview.shutil.which', side_effect=AssertionError('local probe')):
            self.assertEqual(preview(args), 3)
            self.supply(self.out)
            self.assertEqual(preview(args), 0)
            job, = self.out.glob('host-jobs/*/page-1.png')
            Image.new('RGB', (100,100)).save(job)
            self.assertEqual(preview(args), 2)

    def test_host_samples_resume_without_rebuilding_and_final_uses_same_provider(self):
        source = self.root/'content.json'
        (self.root/'outline.md').write_text('## P1 演示\n介绍项目。\n\n## P2 做法\n- 输入：检查信息。\n- 输出：整理结果。\n', encoding='utf-8')
        write_json(source, {'version':3, 'outline':'outline.md', 'pages':[{'id':'P1','cover':True},{'id':'P2','steps':[1,2]}]})
        folder = self.root/'candidates'
        self.assertEqual(samples([str(source),'--page','2','--languages','editorial','blueprint','--output-dir',str(folder)]), 3)
        self.assertFalse((folder/'sample-index.json').exists())
        self.supply(folder/'A/preview', 'red')
        self.assertEqual(samples(['--finish-host',str(folder)]), 3)
        self.supply(folder/'B/preview')
        self.assertEqual(samples(['--finish-host',str(folder)]), 0)
        self.assertEqual(confirm([str(source),'--index',str(folder/'sample-index.json'),'--option','B','--evidence','synthetic selection']), 0)
        selected = read_json(source)['style_selection']
        self.assertEqual(confirm([str(source),'--style',str(folder/'B/style.md'),
                                  '--sample',str(folder/'B/sample.lock.json'),
                                  '--preview-context',str(folder/'A/preview/render-context.json'),
                                  '--evidence','synthetic reference selection']), 2)
        self.assertEqual(confirm([str(source),'--style',str(folder/'B/style.md'),
                                  '--sample',str(folder/'B/sample.lock.json'),
                                  '--evidence','synthetic reference selection']), 0)
        self.assertEqual(read_json(source)['style_selection']['preview_renderer'], selected['preview_renderer'])
        self.assertEqual(build([str(source),'--output',str(self.deck)]), 0)
        args = [str(self.deck),'--output-dir',str(self.out),'--contact-sheet']
        with patch.dict(os.environ, EASY_PPT_HOST_RENDERER='other-host'):
            self.assertEqual(preview(args), 2)
        with patch.dict(os.environ, EASY_PPT_HOST_RENDERER=''), patch('render_pptx_preview.shutil.which', side_effect=AssertionError('local fallback')):
            self.assertEqual(preview(args), 3)
            self.supply(self.out, 'red')
            self.assertEqual(preview(args), 2)
            self.supply(self.out)
            self.assertEqual(preview(args), 0)
            self.assertTrue((self.out/'contact-sheet.png').exists())

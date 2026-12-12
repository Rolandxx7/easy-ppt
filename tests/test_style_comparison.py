"""Verify actual output pixels, full originals and stable conversational options."""
import hashlib
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from PIL import Image, ImageDraw
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from style_comparison import package_candidates, image_info
from render_style_gallery import load_candidates, render


class ComparisonTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.entries = []
        for i, size in enumerate(((960, 540), (400, 700), (800, 600))):
            image = Image.new('RGB', size, ('#fafafa', '#e3edf8', '#f8efe3')[i])
            draw = ImageDraw.Draw(image)
            # All four distinguishable corners reveal cover/crop regressions.
            for box, color in [((0, 0, 40, 40), '#ff0000'),
                               ((size[0]-41, 0, size[0]-1, 40), '#00ff00'),
                               ((0, size[1]-41, 40, size[1]-1), '#0000ff'),
                               ((size[0]-41, size[1]-41, size[0]-1, size[1]-1), '#ffff00')]:
                draw.rectangle(box, fill=color)
            buf = BytesIO()
            image.save(buf, format='PNG')
            path = self.root / ('source%d.png' % i)
            path.write_bytes(buf.getvalue())
            self.entries.append({'id': 'candidate-%d' % (i+1), 'name': '视觉方向%d' % i,
                                 'summary': '完整展示页面，保留必要留白。', '_render_kind': 'html-sketch',
                                 '_render_label': '网页排版草图', '_image_bytes': buf.getvalue(),
                                 '_source_path': str(path), 'recommended': i == 0})

    def test_all_corners_survive_packaging_and_originals_are_exact(self):
        info = package_candidates(self.entries, self.root / 'comparison.html', 'P2')
        image = Image.open(self.root / info['overview']).convert('RGB')
        self.assertEqual(len(info['directions']), 3)
        for expected, item in zip(self.entries, info['directions']):
            x,y,w,h = item['placement']
            source,_ = image_info(expected['_image_bytes'])
            self.assertLess(abs(w/h - source.width/source.height), .01)
            points = ((x+3,y+3),(x+w-4,y+3),(x+3,y+h-4),(x+w-4,y+h-4))
            colors = ((255,0,0),(0,255,0),(0,0,255),(255,255,0))
            for point, color in zip(points,colors):
                self.assertEqual(image.getpixel(point),color)
            original = self.root / item['original']
            self.assertEqual(original.read_bytes(), expected['_image_bytes'])
        self.assertEqual([d['label'] for d in info['directions']], ['A','B','C'])
        self.assertEqual(info['selection_transport'],'chat-reply')
        self.assertIsNone(info['selected'])

    def test_cli_emits_portable_overview_originals_and_unambiguous_chat_choices(self):
        manifest = {'page':'P2','canvas':{'width':4,'height':3},
                    'approved_content':{'title':'标题','lead':'导语','body':'正文'},'candidates':[
                        {'name':e['name'],'image':e['_source_path'],'render_kind':e['_render_kind'],
                         'summary':e['summary'],'recommended':e['recommended']} for e in self.entries]}
        path = self.root / 'candidates.json'
        path.write_text(json.dumps(manifest),encoding='utf-8')
        output = self.root / 'comparison.html'
        result = subprocess.run([sys.executable,str(ROOT/'scripts/render_style_gallery.py'),
                                 '--candidates',str(path),'--output',str(output)],capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        choices = json.loads(output.with_suffix('.choices.json').read_text(encoding='utf-8'))
        self.assertEqual(choices['canvas'],[4,3])
        page = output.read_text(encoding='utf-8')
        for label,entry in zip('ABC',self.entries):
            self.assertIn(label+' · '+entry['name'],page)
        self.assertIn('请在对话中回复 A、B、C',page)
        self.assertNotIn('data-choose',page)
        self.assertNotIn('clipboard',page)
        self.assertNotIn('overflow-x:auto',page)
        self.assertNotIn('scroll-snap',page)
        self.assertEqual(page.count('data-zoom aria-label'),3)
        self.assertIn('object-fit:contain',page)
        for direction in choices['directions']:
            self.assertTrue((self.root/direction['original']).is_file())

    def test_ranked_assessments_survive_real_gallery_packaging(self):
        from test_style_ranking import manifest as ranked_manifest
        raw=ranked_manifest()
        raw.update({'page':'P2','approved_content':{'title':'标题','lead':'导语','body':'正文'}})
        for candidate,entry in zip(raw['candidates'],self.entries):
            candidate.update({'image':entry['_source_path'],'render_kind':'html-sketch',
                              'recommended':False,'summary':'generic placeholder'})
        path=self.root/'ranked.json'
        path.write_text(json.dumps(raw,ensure_ascii=False),encoding='utf-8')
        output=self.root/'ranked.html'
        command=[sys.executable,str(ROOT/'scripts/render_style_gallery.py'),
                 '--candidates',str(path),'--require-ranking','--output',str(output)]
        result=subprocess.run(command,capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        choices=json.loads(output.with_suffix('.choices.json').read_text(encoding='utf-8'))
        self.assertEqual(choices['style_selection'],raw['selection'])
        self.assertEqual(choices['directions'][0]['concept'],raw['candidates'][0]['concept'])
        self.assertEqual(choices['directions'][0]['sample_review'],raw['candidates'][0]['sample_review'])
        self.assertEqual([d['assessment']['id'] for d in choices['directions']],['style-1','style-2','style-4'])
        self.assertEqual([d['recommended'] for d in choices['directions']],[True,False,False])
        self.assertIsNone(choices['selected'])
        self.assertIn(raw['selection']['pool'][1]['reason'],output.read_text(encoding='utf-8'))
        del raw['selection']
        path.write_text(json.dumps(raw),encoding='utf-8')
        failed=subprocess.run(command,capture_output=True,text=True)
        self.assertEqual(failed.returncode,2)
        self.assertIn('Missing model-authored',failed.stderr)

    def test_corrupt_input_and_output_collision_fail(self):
        broken = self.root/'broken.png'
        broken.write_bytes(b'\x89PNG\r\n\x1a\ntruncated')
        with self.assertRaises(OSError):
            image_info(broken.read_bytes())
        with self.assertRaises(ValueError):
            package_candidates(self.entries, self.root/'source0.html','P2')
        self.assertEqual(hashlib.sha256((self.root/'source0.png').read_bytes()).hexdigest(),
                         hashlib.sha256(self.entries[0]['_image_bytes']).hexdigest())

    def test_real_pptx_options_explain_visual_choice_and_wait_for_chat_reply(self):
        entries=[dict(e,_render_kind='pptx-render',_render_label='实际 PPTX 渲染') for e in self.entries]
        page=render(entries,page='P2',approved_content='同一页实际内容')
        self.assertIn('比较构图、字体、图形表达、留白与配色',page)
        self.assertIn('所有方向均生成可编辑 PPT',page)
        self.assertNotIn('草图尚不能证明',page)
        self.assertIn('请在对话中回复 A、B、C',page)
        self.assertNotIn('data-choose',page)

    def test_long_titles_wrap_without_dropping_text_and_single_direction_is_supported(self):
        self.entries[0]['name']='很长的视觉方向名称，需要完整换行展示。'*10
        info=package_candidates(self.entries[:1],self.root/'long.html','P2')
        self.assertEqual(info['directions'][0]['name'],self.entries[0]['name'])
        self.assertIn('回复 A，',info['reply_prompt'])
        self.assertEqual(len(info['directions']),1)


if __name__=='__main__':
    unittest.main()

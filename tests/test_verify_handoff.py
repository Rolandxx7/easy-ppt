#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verify_handoff: verbatim coverage passes; tampered wording is caught."""

import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, "scripts", "verify_handoff.py")
CONVERT = os.path.join(ROOT, "scripts", "html2pptx.py")

HTML = """<!DOCTYPE html><html><head><meta charset="utf-8"></head>
<body data-w="1280" data-h="720">
<section class="slide" data-bg="#FFFFFF">
  <h1 data-x="90" data-y="70" data-w="900" data-h="60" data-size="40">原样标题</h1>
</section>
</body></html>"""

OUTLINE = """# 测试

## P1 封面
- 主标题：原样标题
"""

OUTLINE_STRUCT_TAG = """# 测试

## P1 结论式标题 ← 结构：列表
- 完整要点
"""


class TestVerifyHandoff(unittest.TestCase):
    def test_structure_tag_stripped(self):
        """The ← 结构： tag is stripped and never counted as slide wording."""
        with tempfile.TemporaryDirectory() as d:
            src = os.path.join(d, "slides.html")
            deck = os.path.join(d, "deck.pptx")
            outline = os.path.join(d, "outline.md")
            html = HTML.replace("原样标题", "结论式标题完整要点")
            with open(src, "w", encoding="utf-8") as f:
                f.write(html)
            tag_outline = OUTLINE_STRUCT_TAG.replace("完整要点", "结论式标题完整要点")
            with open(outline, "w", encoding="utf-8") as f:
                f.write(tag_outline)
            subprocess.run([sys.executable, CONVERT, src, deck],
                           capture_output=True, text=True, check=True)
            r = subprocess.run([sys.executable, SCRIPT, deck, "--outline", outline],
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("100.0%", r.stdout)
            self.assertNotIn("结构：", r.stdout)

    def test_coverage_and_tamper_detection(self):
        with tempfile.TemporaryDirectory() as d:
            src = os.path.join(d, "slides.html")
            deck = os.path.join(d, "deck.pptx")
            outline = os.path.join(d, "outline.md")
            with open(src, "w", encoding="utf-8") as f:
                f.write(HTML)
            with open(outline, "w", encoding="utf-8") as f:
                f.write(OUTLINE)
            subprocess.run([sys.executable, CONVERT, src, deck],
                           capture_output=True, text=True, check=True)

            r = subprocess.run([sys.executable, SCRIPT, deck, "--outline", outline],
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("100.0%", r.stdout)

            from pptx import Presentation
            prs = Presentation(deck)
            for shape in prs.slides[0].shapes:
                if shape.has_text_frame and "原样标题" in shape.text_frame.text:
                    shape.text_frame.paragraphs[0].runs[0].text = "被改写的标题"
                    break
            prs.save(deck)

            r = subprocess.run([sys.executable, SCRIPT, deck, "--outline", outline],
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, 2)
            self.assertIn("未逐字呈现", r.stdout)


if __name__ == "__main__":
    unittest.main()

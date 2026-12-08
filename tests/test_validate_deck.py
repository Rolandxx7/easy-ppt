#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""validate_deck: full coverage passes; injected overlap is reported."""

import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, "scripts", "validate_deck.py")

HTML = """<!DOCTYPE html><html><head><meta charset="utf-8"></head>
<body data-w="1280" data-h="720">
<section class="slide" data-bg="#FFFFFF">
  <h2 data-x="90" data-y="70" data-w="900" data-h="60" data-size="40">结论式标题</h2>
  <ul data-x="110" data-y="180" data-w="900" data-size="24">
    <li>第一条要点</li><li>第二条要点</li>
  </ul>
</section>
</body></html>"""

OUTLINE = """# 测试

## P1 结论式标题 ← 版式：列表页
- 第一条要点
- 第二条要点
"""


class TestValidateDeck(unittest.TestCase):
    def test_clean_deck_and_overlap_detection(self):
        with tempfile.TemporaryDirectory() as d:
            src = os.path.join(d, "slides.html")
            outline = os.path.join(d, "outline.md")
            preview = os.path.join(d, "preview.html")
            with open(src, "w", encoding="utf-8") as f:
                f.write(HTML)
            with open(outline, "w", encoding="utf-8") as f:
                f.write(OUTLINE)
            base = [sys.executable, SCRIPT, src, "--outline", outline, "--preview", preview]
            r = subprocess.run(base, capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("100.0%", r.stdout)
            self.assertTrue(os.path.isfile(preview))

            overlap = HTML.replace(
                '<h2 data-x="90" data-y="70"',
                '<p data-x="100" data-y="80" data-w="400" data-h="40">重叠</p>\n  <h2 data-x="90" data-y="70"')
            with open(src, "w", encoding="utf-8") as f:
                f.write(overlap)
            r = subprocess.run(base, capture_output=True, text=True)
            self.assertIn("重叠", r.stdout)


if __name__ == "__main__":
    unittest.main()

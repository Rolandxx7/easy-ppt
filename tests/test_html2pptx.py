#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""html2pptx: converts a minimal deck and keeps native text + table."""

import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, "scripts", "html2pptx.py")

HTML = """<!DOCTYPE html><html><head><meta charset="utf-8"></head>
<body data-w="1280" data-h="720">
<section class="slide" data-bg="#FFFFFF" data-notes="note">
  <h1 data-x="90" data-y="70" data-w="900" data-h="60" data-size="40">标题</h1>
  <table data-x="90" data-y="170" data-w="600" data-h="120" data-size="20">
    <tr><td>列A</td><td>列B</td></tr>
    <tr><td>值1</td><td>值2</td></tr>
  </table>
</section>
</body></html>"""


class TestHtml2Pptx(unittest.TestCase):
    def test_convert_and_readback(self):
        with tempfile.TemporaryDirectory() as d:
            src = os.path.join(d, "slides.html")
            out = os.path.join(d, "deck.pptx")
            with open(src, "w", encoding="utf-8") as f:
                f.write(HTML)
            r = subprocess.run([sys.executable, SCRIPT, src, out],
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertTrue(os.path.isfile(out))

            from pptx import Presentation
            prs = Presentation(out)
            self.assertEqual(len(prs.slides), 1)
            shapes = prs.slides[0].shapes
            self.assertTrue(any(sh.has_text_frame and "标题" in sh.text_frame.text
                                for sh in shapes))
            table = next(sh.table for sh in shapes if sh.has_table)
            self.assertEqual(table.cell(0, 0).text, "列A")
            self.assertEqual(table.cell(1, 1).text, "值2")


if __name__ == "__main__":
    unittest.main()

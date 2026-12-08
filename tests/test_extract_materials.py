#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""extract_materials: extracts headings and paragraphs from docx."""

import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, "scripts", "extract_materials.py")


class TestExtractMaterials(unittest.TestCase):
    def test_docx_extraction(self):
        try:
            from docx import Document
        except ImportError:
            self.skipTest("python-docx not installed")
        with tempfile.TemporaryDirectory() as d:
            src = os.path.join(d, "m.docx")
            out = os.path.join(d, "materials.md")
            doc = Document()
            doc.add_heading("主题标题", 1)
            doc.add_paragraph("正文内容体")
            doc.save(src)
            r = subprocess.run([sys.executable, SCRIPT, src, "-o", out],
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            with open(out, encoding="utf-8") as f:
                text = f.read()
            self.assertIn("主题标题", text)
            self.assertIn("正文内容体", text)


if __name__ == "__main__":
    unittest.main()

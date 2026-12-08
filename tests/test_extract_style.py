#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""extract_style: quantifies the dominant background color of a template image."""

import json
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, "scripts", "extract_style.py")


class TestExtractStyle(unittest.TestCase):
    def test_dominant_color(self):
        try:
            from PIL import Image
        except ImportError:
            self.skipTest("pillow not installed")
        with tempfile.TemporaryDirectory() as d:
            img = os.path.join(d, "ref.png")
            Image.new("RGB", (400, 300), (245, 247, 250)).save(img)
            r = subprocess.run([sys.executable, SCRIPT, img, "--json"],
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            data = json.loads(r.stdout)
            self.assertEqual(data["roles"]["background"]["hex"], "#F5F7FA")
            self.assertEqual(data["roles"]["mode"], "light")


if __name__ == "__main__":
    unittest.main()

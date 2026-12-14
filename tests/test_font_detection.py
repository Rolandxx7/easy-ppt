import os
import sys
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from easy_ppt.themes import _families_in_font_file, available_fonts, covers_cjk, ea_font_for


def name_table(entries):
    """Build a minimal TrueType file holding only a name table (header + one record)."""
    import struct
    strings = b''; records = []
    for name_id, value in entries:
        data = value.encode('utf-16-be')
        records.append(struct.pack('>HHHHHH', 3, 1, 0x409, name_id, len(data), len(strings)))
        strings += data
    table = struct.pack('>HHH', 0, len(records), 6 + 12 * len(records)) + b''.join(records) + strings
    header = struct.pack('>IHHHH', 0x00010000, 1, 16, 0, 0)
    return header + struct.pack('>4sIII', b'name', 0, 28, len(table)) + table


class FontDetectionTests(unittest.TestCase):
    def test_family_names_are_read_from_the_name_table(self):
        import tempfile
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'sample.ttf'
            path.write_bytes(name_table([(1, 'Sample Sans'), (16, 'Sample Sans Typographic'), (2, 'Bold'), (1, '@Vertical')]))
            self.assertEqual(_families_in_font_file(str(path)), {'Sample Sans', 'Sample Sans Typographic'})
            path.write_bytes(b'not a font')
            self.assertEqual(_families_in_font_file(str(path)), set())

    def test_windows_fonts_are_discovered_beyond_yahei(self):
        if os.name != 'nt':
            self.skipTest('Windows font folder only exists on Windows')
        segoe = Path(os.environ.get('WINDIR', 'C:/Windows')) / 'Fonts' / 'segoeui.ttf'
        if not segoe.exists():
            self.skipTest('Segoe UI not installed')
        names = available_fonts()
        self.assertIn('Segoe UI', names)
        self.assertIn('Microsoft YaHei', names)
        self.assertGreater(len(names), 20)

    def test_cjk_coverage_and_east_asian_fallback(self):
        self.assertTrue(covers_cjk('Microsoft YaHei')); self.assertTrue(covers_cjk('DengXian'))
        self.assertFalse(covers_cjk('Bahnschrift')); self.assertFalse(covers_cjk('Century Gothic'))
        self.assertEqual(ea_font_for('Bahnschrift', '3 个阶段', 'Microsoft YaHei'), 'Microsoft YaHei')
        self.assertIsNone(ea_font_for('Bahnschrift', 'STEP 01', 'Microsoft YaHei'))      # nothing to fall back for
        self.assertIsNone(ea_font_for('Microsoft YaHei', '标题', 'Microsoft YaHei'))        # already covers Chinese
        self.assertIsNone(ea_font_for('Arial', '标题', 'Bahnschrift'))                   # fallback is not a Chinese face


if __name__ == '__main__':
    unittest.main()

"""Offline integrity and portability checks for bundled style discovery resources."""

import base64
import copy
import importlib.util
from html.parser import HTMLParser
from pathlib import Path
import tempfile
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
spec = importlib.util.spec_from_file_location("gallery", ROOT / "scripts/render_style_gallery.py")
gallery = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gallery)


class Document(HTMLParser):
    def __init__(self, text):
        super().__init__()
        self.images = []
        self.external = []
        self.articles = 0
        self.scripts = 0
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "article":
            self.articles += 1
        if tag == "script":
            self.scripts += 1
        if tag == "img":
            self.images.append(attrs["src"])
        for key in ("src", "href"):
            if attrs.get(key, "").startswith(("http:", "https:", "file:")):
                self.external.append(attrs[key])


class StyleLibraryTests(unittest.TestCase):
    def test_all_sources_match_pinned_manifest(self):
        self.assertGreater(gallery.verify_sources(), 0)
        entries = gallery.load_catalog()
        self.assertEqual(len(entries), len({entry["id"] for entry in entries}))

    def test_selected_images_are_exact_and_self_contained(self):
        entries = gallery.select(gallery.load_catalog(), ["sample-journal", "sample-editorial"])
        document = Document(gallery.render(entries))
        self.assertEqual(document.articles, len(entries))
        self.assertFalse(document.external)
        self.assertEqual(document.scripts, 1)  # Bundled, offline zoom-only client.
        for data_url, entry in zip(document.images, entries):
            self.assertEqual(base64.b64decode(data_url.split(",", 1)[1]),
                             gallery.resource(gallery.LIBRARY, entry["image_path"]).read_bytes())

    def test_recipe_does_not_pretend_to_have_a_rendered_image(self):
        entries = gallery.select(gallery.load_catalog(), ["recipe-editorial-forest"])
        document = Document(gallery.render(entries))
        self.assertEqual(document.articles, 1)
        self.assertEqual(document.images, [])

    def test_invalid_or_duplicate_selection_is_rejected(self):
        entries = gallery.load_catalog()
        for ids in (["not-a-style"], ["sample-journal", "sample-journal"]):
            with self.assertRaises(ValueError):
                gallery.select(entries, ids)

    def test_paths_cannot_escape_library(self):
        with self.assertRaises(ValueError):
            gallery.resource(gallery.LIBRARY, "../../SKILL.md")

    def test_source_corruption_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "item.txt").write_text("altered")
            (root / "provenance.json").write_text(
                '{"files":[{"path":"item.txt","sha256":"incorrect"}]}')
            with self.assertRaises(ValueError):
                gallery.verify_sources(root)

    def test_card_metadata_is_escaped(self):
        entry = copy.deepcopy(gallery.select(gallery.load_catalog(), ["sample-journal"])[0])
        entry["name"] = '<script>alert("x")</script>'
        self.assertEqual(Document(gallery.render([entry])).scripts, 1)

    def test_export_keeps_original_license_notices(self):
        page = gallery.render(gallery.select(gallery.load_catalog(), ["sample-editorial"]))
        for path in (gallery.LIBRARY / "licenses").glob("*.txt"):
            self.assertIn(gallery.html.escape(path.read_text()), page)

    def make_candidates(self, folder):
        import json
        payload = {"page": "P2", "approved_content": {
            "title": "本页判断", "lead": "一句话重点", "body": "已经确认的正文"},
            "candidates": [{"name": name, "image": str(gallery.LIBRARY / "slide-maker/samples" / (slug + ".jpg")),
                            "render_kind": "image-sketch"}
                           for name, slug in [("方案一", "journal"), ("方案二", "editorial"), ("方案三", "drafting")]]}
        manifest = Path(folder) / "candidates.json"
        manifest.write_text(json.dumps(payload), encoding="utf-8")
        return manifest, payload

    def test_current_page_exports_one_image_per_direction(self):
        with tempfile.TemporaryDirectory() as folder:
            manifest, _ = self.make_candidates(folder)
            entries, page, content = gallery.load_candidates(manifest)
            document = Document(gallery.render(entries, page=page, approved_content=content))
            self.assertEqual(page, "P2")
            self.assertEqual(len(document.images), 3)
            self.assertEqual(document.articles, 3)
            self.assertFalse(document.external)

    def test_current_page_rejects_missing_copy_or_duplicate_images(self):
        import json
        with tempfile.TemporaryDirectory() as folder:
            manifest, payload = self.make_candidates(folder)
            del payload["approved_content"]
            manifest.write_text(json.dumps(payload))
            with self.assertRaises(ValueError):
                gallery.load_candidates(manifest)
            manifest, payload = self.make_candidates(folder)
            payload["candidates"][1]["image"] = payload["candidates"][0]["image"]
            manifest.write_text(json.dumps(payload))
            with self.assertRaises(ValueError):
                gallery.load_candidates(manifest)

    def test_four_full_deck_candidates_are_not_accepted(self):
        import json
        with tempfile.TemporaryDirectory() as folder:
            manifest, payload = self.make_candidates(folder)
            payload["candidates"].append(payload["candidates"][0])
            manifest.write_text(json.dumps(payload))
            with self.assertRaises(ValueError):
                gallery.load_candidates(manifest)


if __name__ == "__main__":
    unittest.main()

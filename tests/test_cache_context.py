#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import inspect
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import prepare  # noqa: E402


class CacheContextTests(unittest.TestCase):
    def test_renderer_version_hashes_context_inputs(self):
        self.assertEqual(prepare.RENDERER_VERSION, prepare.renderer_context_hash())
        self.assertEqual(len(prepare.RENDERER_VERSION), 16)
        src = inspect.getsource(prepare.renderer_context_hash)
        for name in ("mdrender.py", "prepare.py", "siteconfig.py", "requirements.lock"):
            self.assertIn(name, src)

    def test_context_validation_rejects_corrupt_or_mismatched_context(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "ctx.json"
            good = {"name": "index", "locale": "en", "route": "/", "source": "index.md",
                    "title": "Home", "body": "<p>ok</p>", "headings": [], "toc": []}
            good["content_digest"] = prepare.context_content_digest(good)
            p.write_text(json.dumps(good), encoding="utf-8")
            self.assertIsNotNone(prepare.valid_cached_context(p, name="index", locale="en", route="/", source="index.md"))
            for changes in ({"name": "other"}, {"locale": "ja"}, {"route": "/x/"}, {"source": "x.md"}, {"body": None}, {"headings": {}},
                            {"body": "<p>same identity but altered</p>"}, {"title": "Changed"},
                            {"headings": [{"depth": 2, "id": "x", "text": "X"}]}, {"toc": [{"id": "x"}]}):
                p.write_text(json.dumps(dict(good, **changes)), encoding="utf-8")
                self.assertIsNone(prepare.valid_cached_context(p, name="index", locale="en", route="/", source="index.md"))
            p.write_text("{broken", encoding="utf-8")
            self.assertIsNone(prepare.valid_cached_context(p, name="index", locale="en", route="/", source="index.md"))

    def test_api_index_validation_rejects_empty_or_partial_state(self):
        good = {"ref/a.md": {"rel": "ref/a.md", "route_name": "ref/a/index", "route": "/ref/a/", "hash": "x"}}
        self.assertTrue(prepare.api_index_valid(good))
        self.assertFalse(prepare.api_index_valid({}))
        self.assertFalse(prepare.api_index_valid(None))
        self.assertFalse(prepare.api_index_valid({"ref/a.md": {"rel": "ref/a.md", "route": "/ref/a/"}}))
        self.assertFalse(prepare.api_index_valid({"ref/b.md": good["ref/a.md"]}))

    def test_page_meta_validation_requires_identity_fields(self):
        meta = {"locale": "en", "route": "/", "family": "doc", "source": "index.md", "source_hash": "x"}
        self.assertTrue(prepare.page_meta_ok(meta, locale="en", route="/", family="doc", source="index.md"))
        self.assertFalse(prepare.page_meta_ok(meta, locale="ja", route="/", family="doc", source="index.md"))
        self.assertFalse(prepare.page_meta_ok(meta, locale="en", route="/x/", family="doc", source="index.md"))
        self.assertFalse(prepare.page_meta_ok(meta, locale="en", route="/", family="api", source="index.md"))
        self.assertFalse(prepare.page_meta_ok(meta, locale="en", route="/", family="doc", source="x.md"))


if __name__ == "__main__":
    unittest.main()

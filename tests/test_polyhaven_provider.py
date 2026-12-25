from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from cinematic_studio.assets.catalog import AssetCatalog
from cinematic_studio.assets.polyhaven import PolyHavenError, PolyHavenProvider


class FakeResponse:
    def __init__(self, value):
        self.raw = value if isinstance(value, bytes) else json.dumps(value).encode()
        self.offset = 0
    def __enter__(self): return self
    def __exit__(self, *args): return False
    def read(self, size=-1):
        if size < 0:
            chunk = self.raw[self.offset:]
            self.offset = len(self.raw)
            return chunk
        chunk = self.raw[self.offset:self.offset + size]
        self.offset += len(chunk)
        return chunk


class PolyHavenProviderTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.catalog = AssetCatalog(self.root / "project", "project-1")
        self.asset_bytes = b"trusted model data"
        self.md5 = hashlib.md5(self.asset_bytes).hexdigest()
        self.responses = {
            "/v2/search": {"data": {"results": [{"id": "oak_tree", "name": "Oak Tree",
                            "type": "models", "category": "Nature"}]}},
            "/v2/info/oak_tree": {"data": {"name": "Oak Tree", "category": "Nature", "tags": ["tree", "nature"]}},
            "/v2/files/oak_tree": {"data": {"blend": {"2k": {"blend": {
                "url": "https://dl.polyhaven.org/file/oak_tree.blend", "md5": self.md5,
                "size": len(self.asset_bytes), "include": {}
            }}}}},
        }
        def opener(request, timeout=25):
            url = request.full_url
            path = url.split("api.polyhaven.com", 1)[-1]
            if url.startswith("https://dl.polyhaven.org/"):
                return FakeResponse(self.asset_bytes)
            for prefix, value in self.responses.items():
                if path.startswith(prefix):
                    return FakeResponse(value)
            raise AssertionError("Unexpected URL: " + url)
        self.provider = PolyHavenProvider(self.catalog, opener=opener, max_download_bytes=5_000_000)
    def tearDown(self):
        self.temp.cleanup()

    def test_search_uses_identified_app_headers_and_returns_cc0_metadata(self):
        result = self.provider.search("oak tree", asset_type="models")
        self.assertEqual("oak_tree", result[0]["asset_id"])
        self.assertEqual("CC0", result[0]["license"])


    def test_search_filters_restricted_asset_categories(self):
        with self.assertRaises(PolyHavenError):
            self.provider.search("restricted asset query", asset_type="models")
        self.responses["/v2/search"] = {"data": {"results": [
            {"id": "oak_tree", "name": "Oak Tree", "type": "models", "category": "Nature"},
            {"id": "restricted_asset", "name": "Restricted Prop", "type": "models", "category": "Weapons",
             "tags": ["firearm"]},
        ]}}
        result = self.provider.search("props", asset_type="models")
        self.assertEqual(["oak_tree"], [item["asset_id"] for item in result])

    def test_download_plan_and_owner_approved_install_verify_checksums(self):
        plan = self.provider.download_plan("oak_tree", resolution="2k")
        self.assertEqual(len(self.asset_bytes), plan["total_bytes"])
        result = self.provider.download_and_install("oak_tree", resolution="2k",
                                                    owner_approved=True, approval_id="owner-grant")
        self.assertEqual("installed", result["installed"]["status"])
        self.assertEqual("verified", self.catalog._get("oak_tree", "1.0.0")["license"]["status"])

    def test_download_requires_owner_approval_and_rejects_untrusted_hosts(self):
        with self.assertRaises(PolyHavenError):
            self.provider.download_and_install("oak_tree", owner_approved=False)
        self.responses["/v2/files/oak_tree"] = {"data": {"blend": {"2k": {"blend": {
            "url": "https://evil.example/file.blend", "md5": self.md5,
            "size": len(self.asset_bytes), "include": {}
        }}}}}
        with self.assertRaises(PolyHavenError):
            self.provider.download_plan("oak_tree")

from __future__ import annotations

import hashlib
import tempfile
import unittest
import zipfile
from pathlib import Path

from cinematic_studio.assets.catalog import AssetCatalog, AssetCatalogError


class AssetCatalogTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.source = self.root / "source"
        self.source.mkdir()
        data = b"asset fixture bytes"
        (self.source / "tree.glb").write_bytes(data)
        self.metadata = {
            "asset_id": "tree-01", "version": "1.0.0", "category": "environment",
            "title": "Starter Tree", "source_url": "https://example.invalid/tree",
            "license": {"status": "verified", "identifier": "CC0-1.0",
                        "url": "https://creativecommons.org/publicdomain/zero/1.0/",
                        "evidence_ref": "licence-record-1", "attribution_text": None},
            "files": [{"filename": "tree.glb", "format": "glb", "size_bytes": len(data),
                       "sha256": hashlib.sha256(data).hexdigest()}],
            "blender_compatibility": {"minimum_version": "4.2", "maximum_version": None, "tested_versions": []},
            "dependencies": [], "tags": ["tree", "starter"], "installed_status": "catalogued",
        }
        self.catalog = AssetCatalog(self.root / "project", "project-1")
        self.catalog.add(self.metadata)
    def tearDown(self):
        self.temp.cleanup()

    def test_local_search_preview_and_verified_install(self):
        self.assertEqual(1, len(self.catalog.search("starter tree", category="environment")))
        self.assertTrue(self.catalog.preview("tree-01", "1.0.0")["offline"])
        with self.assertRaises(AssetCatalogError):
            self.catalog.stage_install("tree-01", "1.0.0", self.source, owner_approved=False)
        staged = self.catalog.stage_install("tree-01", "1.0.0", self.source,
                                             owner_approved=True, approval_id="owner-grant-1")
        self.assertEqual("staged", staged["status"])
        self.assertEqual("staged", self.catalog._get("tree-01", "1.0.0")["installed_status"])
        installed = self.catalog.install_staged("tree-01", "1.0.0",
                                                owner_approved=True, approval_id="owner-grant-2")
        self.assertEqual("installed", installed["status"])
        self.assertEqual("installed", self.catalog._get("tree-01", "1.0.0")["installed_status"])
        self.assertTrue((self.root / "project" / installed["relative_path"] / "tree.glb").is_file())


    def test_catalog_rejects_unapproved_asset_categories(self):
        bad = dict(self.metadata)
        bad["asset_id"] = "unapproved-category"
        bad["category"] = "prop"
        with self.assertRaises(AssetCatalogError):
            self.catalog.add(bad)

    def test_unknown_license_and_checksum_mismatch_are_rejected(self):
        bad = dict(self.metadata)
        bad["asset_id"] = "unknown-asset"
        bad["license"] = {"status": "unknown", "identifier": None, "url": None,
                          "evidence_ref": None, "attribution_text": None}
        self.catalog.add(bad)
        with self.assertRaises(AssetCatalogError):
            self.catalog.stage_install("unknown-asset", "1.0.0", self.source,
                                       owner_approved=True, approval_id="grant")
        (self.source / "tree.glb").write_bytes(b"tampered")
        with self.assertRaises(AssetCatalogError):
            self.catalog.stage_install("tree-01", "1.0.0", self.source,
                                       owner_approved=True, approval_id="grant")

    def test_zip_slip_entry_is_rejected(self):
        archive = self.root / "bad.zip"
        with zipfile.ZipFile(archive, "w") as bundle:
            bundle.writestr("../outside.glb", b"bad")
        with self.assertRaises(AssetCatalogError):
            self.catalog.stage_install("tree-01", "1.0.0", archive,
                                       owner_approved=True, approval_id="grant")


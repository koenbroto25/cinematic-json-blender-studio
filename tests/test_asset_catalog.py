from __future__ import annotations

import hashlib
import json
import shutil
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
        preview = self.catalog.preview("tree-01", "1.0.0")
        self.assertEqual("installed", preview["installed_status"])
        self.assertEqual(1, len(preview["installed_files"]))
        self.assertTrue(Path(preview["installed_files"][0]).is_file())



    def test_bundled_starter_library_assets_are_installable_offline(self):
        starter_root = Path(__file__).resolve().parents[1] / "cinematic_studio" / "assets" / "starter_library"
        metadata_paths = sorted((starter_root / "metadata").glob("*.json"))
        self.assertEqual(4, len(metadata_paths))
        project = self.root / "starter-project"
        catalog = AssetCatalog(project, "starter-project")
        installed_ids = []
        for metadata_path in metadata_paths:
            metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
            source = starter_root / "files" / metadata["asset_id"]
            for item in metadata["files"]:
                self.assertNotIn(b"\r\n", (source / item["filename"]).read_bytes(),
                                 "Bundled OBJ line endings must stay LF so SHA-256 is stable on Windows")
            catalog.add(metadata)
            catalog.stage_install(metadata["asset_id"], metadata["version"], source,
                                  owner_approved=True, approval_id="starter-stage")
            result = catalog.install_staged(metadata["asset_id"], metadata["version"],
                                            owner_approved=True, approval_id="starter-install")
            installed_ids.append(result["asset_id"])
            for item in metadata["files"]:
                self.assertTrue((project / result["relative_path"] / item["filename"]).is_file())
        self.assertEqual({"starter-tree", "starter-crate", "starter-rock", "starter-house"},
                         set(installed_ids))

    def test_installed_asset_preview_rejects_symlinked_parent(self):
        self.catalog.stage_install("tree-01", "1.0.0", self.source,
                                   owner_approved=True, approval_id="preview-stage")
        self.catalog.install_staged("tree-01", "1.0.0",
                                    owner_approved=True, approval_id="preview-install")
        installed_parent = self.root / "project" / "assets" / "library" / "tree-01"
        shutil.rmtree(installed_parent)
        outside = self.root / "outside-preview"
        (outside / "1.0.0").mkdir(parents=True)
        (outside / "1.0.0" / "tree.glb").write_bytes(b"outside")
        try:
            installed_parent.symlink_to(outside, target_is_directory=True)
        except (OSError, NotImplementedError):
            self.skipTest("Directory symlinks are not available on this runner")
        with self.assertRaises(AssetCatalogError):
            self.catalog.preview("tree-01", "1.0.0")

    def test_catalog_storage_symlink_outside_project_is_rejected(self):
        project = self.root / "symlink-project"
        project.mkdir()
        outside = self.root / "outside-assets"
        outside.mkdir()
        try:
            (project / "assets").symlink_to(outside, target_is_directory=True)
        except (OSError, NotImplementedError):
            self.skipTest("Directory symlinks are not available on this runner")
        with self.assertRaises(AssetCatalogError):
            AssetCatalog(project, "project-symlink")

    def test_catalog_rejects_unapproved_asset_categories(self):
        bad = dict(self.metadata)
        bad["asset_id"] = "unapproved-category"
        bad["category"] = "weapon"
        with self.assertRaises(AssetCatalogError):
            self.catalog.add(bad)


    def test_safe_prop_assets_are_allowed_but_restricted_content_is_blocked(self):
        safe = dict(self.metadata)
        safe["asset_id"] = "simple-chair"
        safe["category"] = "prop"
        safe["title"] = "Simple Chair"
        safe["files"] = [{"filename": "chair.glb", "format": "glb",
                          "size_bytes": self.metadata["files"][0]["size_bytes"],
                          "sha256": self.metadata["files"][0]["sha256"]}]
        self.catalog.add(safe)
        unsafe = dict(safe)
        unsafe["asset_id"] = "restricted-prop"
        unsafe["title"] = "Restricted asset model"
        unsafe["tags"] = ["weapon"]
        with self.assertRaises(AssetCatalogError):
            self.catalog.add(unsafe)


    def test_malformed_optional_metadata_fails_closed(self):
        bad = dict(self.metadata)
        bad["asset_id"] = "malformed-license"
        bad["license"] = "not-an-object"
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


    def test_asset_install_rolls_back_directory_when_manifest_commit_fails(self):
        self.catalog.stage_install("tree-01", "1.0.0", self.source,
                                   owner_approved=True, approval_id="stage-grant")
        original_update = self.catalog._update_status
        def fail_status(*args, **kwargs):
            raise OSError("simulated catalog write failure")
        self.catalog._update_status = fail_status
        with self.assertRaises(OSError):
            self.catalog.install_staged("tree-01", "1.0.0",
                                        owner_approved=True, approval_id="install-grant")
        self.catalog._update_status = original_update
        self.assertTrue((self.catalog.staging_dir / "tree-01-1.0.0" / "tree.glb").is_file())
        self.assertFalse((self.catalog.library_dir / "tree-01" / "1.0.0").exists())
        self.assertFalse(self.catalog.manifest_path.exists())
        self.assertEqual("staged", self.catalog._get("tree-01", "1.0.0")["installed_status"])

    def test_asset_source_symlink_is_rejected_before_resolution(self):
        link = self.root / "source-link"
        try:
            link.symlink_to(self.source, target_is_directory=True)
        except (OSError, NotImplementedError):
            self.skipTest("Symlink creation is not available on this runner")
        with self.assertRaises(AssetCatalogError):
            self.catalog.stage_install("tree-01", "1.0.0", link,
                                       owner_approved=True, approval_id="stage-grant")


    def test_local_asset_folder_nested_symlink_is_rejected(self):
        outside = self.root / "outside"
        outside.mkdir()
        data = b"asset fixture bytes"
        (outside / "tree.glb").write_bytes(data)
        try:
            (self.source / "linked").symlink_to(outside, target_is_directory=True)
        except (OSError, NotImplementedError):
            self.skipTest("Directory symlinks are not available on this runner")
        metadata = dict(self.metadata)
        metadata["asset_id"] = "nested-link-asset"
        metadata["files"] = [{"filename": "linked/tree.glb", "format": "glb",
                              "size_bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}]
        self.catalog.add(metadata)
        with self.assertRaises(AssetCatalogError):
            self.catalog.stage_install("nested-link-asset", "1.0.0", self.source,
                                       owner_approved=True, approval_id="stage-grant")

    def test_zip_slip_entry_is_rejected(self):
        archive = self.root / "bad.zip"
        with zipfile.ZipFile(archive, "w") as bundle:
            bundle.writestr("../outside.glb", b"bad")
        with self.assertRaises(AssetCatalogError):
            self.catalog.stage_install("tree-01", "1.0.0", archive,
                                       owner_approved=True, approval_id="grant")


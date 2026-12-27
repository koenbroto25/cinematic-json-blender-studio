import unittest

from cinematic_studio.cloud.contracts import CloudContractError, WorkerProfile
from cinematic_studio.cloud.worker_manifest import WorkerRuntimeManifest


def valid_manifest():
    return {
        "manifest_version": "1.0",
        "image": "registry.example/studio/worker:2026.12",
        "image_digest": "sha256:" + "a" * 64,
        "platform": "linux/amd64",
        "python_version": "3.13.5",
        "blender_version": "5.2.5",
        "ffmpeg_version": "9.0.1",
        "profiles": ["cpu-standard"],
        "headless": True,
        "non_root": True,
        "network_policy": "deny-by-default",
        "resource_limits": {
            "cpu_millis": 4000, "memory_mib": 8192,
            "disk_mib": 20480, "timeout_seconds": 3600,
        },
        "sbom_sha256": "sha256:" + "b" * 64,
    }


class WorkerRuntimeManifestTests(unittest.TestCase):
    def test_valid_manifest_builds_capabilities(self):
        manifest = WorkerRuntimeManifest.from_dict(valid_manifest())
        caps = manifest.capabilities("worker-ci")
        self.assertTrue(caps.supports(WorkerProfile.CPU_STANDARD))
        self.assertTrue(caps.headless)

    def test_rejects_mutable_image_without_digest(self):
        data = valid_manifest()
        data["image_digest"] = "latest"
        with self.assertRaises(CloudContractError):
            WorkerRuntimeManifest.from_dict(data)

    def test_rejects_root_worker(self):
        data = valid_manifest()
        data["non_root"] = False
        with self.assertRaises(CloudContractError):
            WorkerRuntimeManifest.from_dict(data)

    def test_rejects_unbounded_resources(self):
        data = valid_manifest()
        data["resource_limits"]["memory_mib"] = 0
        with self.assertRaises(CloudContractError):
            WorkerRuntimeManifest.from_dict(data)

    def test_rejects_permissive_network_policy(self):
        data = valid_manifest()
        data["network_policy"] = "internet"
        with self.assertRaises(CloudContractError):
            WorkerRuntimeManifest.from_dict(data)

    def test_rejects_unknown_fields(self):
        data = valid_manifest()
        data["command"] = "arbitrary"
        with self.assertRaises(CloudContractError):
            WorkerRuntimeManifest.from_dict(data)

    def test_gpu_requires_explicit_accelerator(self):
        data = valid_manifest()
        data["profiles"] = ["gpu"]
        manifest = WorkerRuntimeManifest.from_dict(data)
        with self.assertRaises(CloudContractError):
            manifest.capabilities("gpu-worker")
        self.assertEqual(manifest.capabilities("gpu-worker", accelerator="nvidia-l4").accelerator, "nvidia-l4")


if __name__ == "__main__":
    unittest.main()

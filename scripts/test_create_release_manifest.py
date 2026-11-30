import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import create_release_manifest as builder


class CreateManifestTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def test_creates_manifest_and_sorted_checksums(self):
        (self.root / "onlyport-portable-v1.2.3-windows-x64.zip").write_bytes(b"portable")
        (self.root / "onlyport-setup-v1.2.3-windows-x64.msi").write_bytes(b"installer")
        manifest_name, checksums_name, manifest = builder.create_manifest(
            self.root, "onlyport", "1.2.3"
        )
        self.assertEqual(manifest_name, "onlyport-manifest-v1.2.3-windows-x64.json")
        self.assertEqual(checksums_name, "onlyport-checksums-v1.2.3-windows-x64.txt")
        self.assertEqual(
            [entry["name"] for entry in manifest["assets"]],
            ["onlyport-portable-v1.2.3-windows-x64.zip", "onlyport-setup-v1.2.3-windows-x64.msi"],
        )
        expected = "".join(
            f"{entry['sha256']}  {entry['name']}\n"
            for entry in manifest["assets"]
        )
        self.assertEqual((self.root / checksums_name).read_text(encoding="utf-8"), expected)
        self.assertEqual(json.loads((self.root / manifest_name).read_text(encoding="utf-8")), manifest)

    def test_rejects_noncanonical_filename(self):
        (self.root / "PortLens-v1.2.3-win-x64.msi").write_bytes(b"installer")
        with self.assertRaisesRegex(ValueError, "non-canonical"):
            builder.create_manifest(self.root, "onlyport", "1.2.3")

    def test_rejects_empty_payload_directory(self):
        with self.assertRaisesRegex(ValueError, "at least one"):
            builder.create_manifest(self.root, "onlyport", "1.2.3")

    def test_rejects_build_metadata_version(self):
        (self.root / "onlyport-setup-v1.2.3-windows-x64.msi").write_bytes(b"installer")
        with self.assertRaisesRegex(ValueError, "SemVer"):
            builder.create_manifest(self.root, "onlyport", "1.2.3+build.4")


if __name__ == "__main__":
    unittest.main(verbosity=2)

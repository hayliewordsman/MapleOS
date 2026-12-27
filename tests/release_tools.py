"""Use tiny fixtures. No live updates, Podman or release credentials."""

import hashlib
import json
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "image"))
from installer import release
from testing import stage


class Release(unittest.TestCase):
    def test_names(self):
        for version, kind in (("1.0.0-alpha", "alpha"), ("1.0.0-beta", "beta"), ("1.0.0-beta.1", "beta1"), ("1.0.0", "stable")):
            base = "maplOS_v" + version.split("-")[0] + "_" + kind
            self.assertEqual(release.filename(version, "x86_64"), base + "_x86_64.iso")
            self.assertEqual(release.filename(version, "aarch64"), base + "_arm64.iso")
        for invalid in ("0.8.0", "0.9.2-beta", "1.0.0-dev", "main"):
            with self.assertRaises(ValueError):
                release.filename(invalid, "x86_64")

    def test_parts(self):
        with (
            TemporaryDirectory() as d,
            patch.object(release, "LIMIT", 8),
            patch.object(release, "PART_SIZE", 5),
        ):
            dest = Path(d, "assets")
            dest.mkdir()
            original = b"0123456789abcdef"
            for size in [7, 8, 16]:
                path = Path(d, f"{size}.iso")
                path.write_bytes(original[:size])
                release.assets(path, dest)
                files = sorted(p for p in dest.glob(path.name + "*") if p.suffix != ".sha256")
                self.assertEqual(b"".join(p.read_bytes() for p in files), original[:size])
                self.assertTrue(all(p.stat().st_size < 8 for p in files))
                expected = hashlib.sha256(original[:size]).hexdigest()
                self.assertTrue((dest / (path.name + ".sha256")).read_text().startswith(expected))

    def test_corrupt_part_blocks_publication(self):
        with TemporaryDirectory() as d, patch.object(release, "LIMIT", 2):
            dest = Path(d, "assets")
            dest.mkdir()
            source = Path(d, "test.iso")
            source.write_bytes(b"abcd")
            checksum = release.checksum

            def corrupt(part):
                if part != source:
                    part.write_bytes(b"abce")
                return checksum(part)

            with patch.object(release, "checksum", side_effect=corrupt):
                with self.assertRaisesRegex(ValueError, "reconstruct"):
                    release.assets(source, dest)
            self.assertFalse((dest / "test.iso.sha256").exists())

    @patch.object(stage.platform, "machine", return_value="x86_64")
    @patch.object(stage.subprocess, "run")
    @patch.object(stage, "inspect")
    def test_staging(self, inspect, run, machine):
        with TemporaryDirectory() as d:
            rev = "a" * 40
            source = Path(d, "maplOS-test-x86_64-" + rev + ".oci.tar")
            source.write_bytes(b"test")
            digest = hashlib.sha256(b"test").hexdigest()
            booted = json.dumps({"status": {"booted": {"image": "current"}}})
            inspect.return_value = booted
            with self.assertRaises(ValueError):
                stage.stage(source, "f" * 64)
            inspect.return_value = json.dumps({"status": {"booted": True, "staged": True}})
            with self.assertRaises(ValueError):
                stage.stage(source, digest)
            run.assert_not_called()
            meta = dict(Architecture="amd64", Labels={"org.opencontainers.image.revision": rev})
            inspect.side_effect = [booted, json.dumps([meta]), "Staged"]
            stage.stage(source, digest)
            self.assertEqual(
                run.call_args_list[-1].args[0],
                [
                    "sudo",
                    "bootc",
                    "switch",
                    "--transport",
                    "containers-storage",
                    "--retain",
                    "localhost/maplos-test:" + rev,
                ],
            )
            self.assertEqual(run.call_count, 2)


if __name__ == "__main__":
    unittest.main()

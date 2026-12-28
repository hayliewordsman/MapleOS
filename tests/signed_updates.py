"""Test beta updates using a disposable signing key. No live registry or real staging."""

import json
from pathlib import Path
import socket
import ssl
from urllib.error import HTTPError, URLError
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase, main
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "image/atomic"), str(ROOT / "tools")]
import updates
import software
from sign_update import sign


class Feed(TestCase):
    @patch.object(software, "release_feed")
    def test_feed_errors(self, feed):
        for error, message in [
            (HTTPError("", 403, "", {"X-RateLimit-Remaining":"0"}, None), "request limit"),
            (HTTPError("", 502, "", {}, None), "HTTP 502"),
            (URLError(socket.gaierror()), "DNS"), (URLError(ssl.SSLError()), "date and time"),
            (TimeoutError(), "in time"), (ValueError(), "unreadable"),
        ]:
            feed.side_effect = error
            self.assertIn(message, software.work("check", "1/1.0.0-beta.2"))

    @patch.object(software, "release_feed")
    def test_iso_only(self, feed):
        feed.return_value = [{"tag_name":"v1.0.0-beta.3", "prerelease":True,
                              "assets":[{"name":"installer.iso.part00"}]}]
        with patch.object(updates, "offer") as offer:
            self.assertIn("No signed update", software.work("check", "1/1.0.0-beta.2"))
            self.assertIn("No newer", software.work("check", "0/1.0.0-beta.2"))
            offer.assert_not_called()


class Updates(TestCase):
    def setUp(self):
        home = TemporaryDirectory()
        self.addCleanup(home.cleanup)
        self.root = Path(home.name)
        self.tag = "v1.0.0-beta.2"
        self.running = "1.0.0-beta.1"
        self.queued = self.root / "queued"
        self.private = self.root / "test.key"
        public = self.root / "test.pem"
        subprocess.run(["openssl", "genpkey", "-algorithm", "ED25519", "-out", self.private], check=True)
        subprocess.run(["openssl", "pkey", "-in", self.private, "-pubout", "-out", public], check=True)
        manifest = self.root / "manifest"
        manifest.write_text(json.dumps(dict(schemaVersion=2, layers=[dict(size=65536)], config=dict(size=100))))
        path = sign(self.tag, "x86_64", manifest, self.private, self.root)
        self.blobs = [path.read_bytes(), Path(str(path) + ".sig").read_bytes()]
        for mock in [
            patch.object(updates, "PUBLIC_KEY", public),
            patch.object(updates.platform, "machine", return_value="x86_64"),
            patch.object(updates, "fetch", side_effect=lambda url: self.blobs[int(url.endswith(".sig"))]),
            patch.object(updates.shutil, "disk_usage", return_value=SimpleNamespace(free=10 * 1024**3)),
        ]:
            mock.start()
            self.addCleanup(mock.stop)
        self.state = {"booted": {"image": {"imageDigest": "sha256:" + "0" * 64}}}
        self.offer = updates.offer(self.tag, 1, self.running)

    def stage(self, token=None):
        updates.stage("1", self.tag, token or self.offer["token"], self.running, lambda: self.state, self.queued)

    def test_policy(self):
        for tag, ch, installed in [
            (self.tag, 0, self.running), (self.tag, 1, self.tag[1:]),
            (self.tag, 2, "1.0.0"), ("../tag", 2, self.running),
            ("v1.0.0-beta.3", 2, self.running),
        ]:
            with self.assertRaises(ValueError):
                updates.offer(tag, ch, installed)
        with patch.object(updates.platform, "machine", return_value="aarch64"):
            with self.assertRaises(ValueError):
                self.stage()
        with patch.object(updates, "PUBLIC_KEY", self.root / "missing"):
            with self.assertRaises(ValueError):
                self.stage()
        self.blobs[0] += b" "
        with self.assertRaises(subprocess.CalledProcessError):
            self.stage()

    def test_keyless_identity(self):
        verifier = self.root / "cosign"
        verifier.touch()
        with patch.object(updates, "PUBLIC_KEY", self.root / "absent"), patch.object(updates, "COSIGN", verifier), \
             patch.object(subprocess, "run") as verify:
            updates.offer(self.tag, 1, self.running)
            args = verify.call_args.args[0]
            self.assertIn(updates.WORKFLOW + self.tag, args)
            self.assertIn("https://token.actions.githubusercontent.com", args)
            verify.side_effect = subprocess.CalledProcessError(1, "cosign")
            with self.assertRaises(subprocess.CalledProcessError):
                self.stage()

    def test_preflight(self):
        with self.assertRaises(ValueError):
            self.stage("f" * 64)
        with patch.object(updates.shutil, "disk_usage", return_value=SimpleNamespace(free=100)):
            with self.assertRaises(OSError):
                self.stage()
        for field in ("staged", "rollbackQueued"):
            self.state[field] = True
            with self.assertRaises(ValueError):
                self.stage()
            del self.state[field]
        self.queued.touch()
        with self.assertRaises(ValueError):
            self.stage()

    def test_verified_stage(self):
        real = subprocess.run
        commands = []

        def simulate(argv, **kwargs):
            if argv[0] == "/usr/bin/openssl":
                return real(argv, **kwargs)
            commands.append(argv)
            self.state["staged"] = {"image": {"imageDigest": self.offer["digest"]}}

        with patch.object(subprocess, "run", side_effect=simulate):
            self.stage()
        self.assertEqual(commands, [["/usr/bin/bootc", "switch", "--retain", updates.IMAGE+"@"+self.offer["digest"]]])
        self.assertEqual(self.offer["size"], 65636)

    @patch.object(software.subprocess, "run")
    def test_ui_request(self, run):
        for invalid in ["1/malicious/invalid", "2/.../abc", "1/v1.0.0/deadbeef"]:
            with self.assertRaises(ValueError):
                software.work("stage", invalid)
        run.assert_not_called()
        key = "1/" + self.tag + "/" + self.offer["token"]
        self.assertIn("staged", software.work("stage", key))
        self.assertEqual(run.call_args.args[0], ["/usr/bin/pkexec", "/usr/libexec/maplos-admin", "stage", *key.split("/")])
        run.side_effect = subprocess.CalledProcessError(1, "pkexec")
        self.assertIn("cancelled", software.work("stage", key))


if __name__ == "__main__":
    main()

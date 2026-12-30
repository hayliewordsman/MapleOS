"""Disposable fixtures only. Never change the runner's boot order or start Android."""

import hashlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "image/atomic"))
import admin
import android
import android_bundle
import software


def entry(letter):
    return dict(
        image=dict(imageDigest="sha256:" + letter * 64),
        ostree=dict(stateroot="maplos", checksum=letter * 64, deploySerial=0),
    )


class Recovery(unittest.TestCase):
    def setUp(self):
        home = tempfile.TemporaryDirectory()
        self.addCleanup(home.cleanup)
        for name in ("QUEUED", "STABLE", "REPORT"):
            mock = patch.object(admin, name, Path(home.name, name))
            mock.start()
            self.addCleanup(mock.stop)
        self.status = dict(booted=entry("a"), rollback=entry("b"))
        self.expected = admin.digest(entry("b"))

    @patch.object(admin, "run")
    def test_pending_and_stale(self, run):
        for change in [
            dict(staged=entry("c")),
            dict(rollbackQueued=True),
            dict(rollback=None),
            dict(rollback=entry("a")),
            dict(rollback=entry("d")),
            dict(booted=None),
            dict(rollback=dict(entry("b"), incompatible=True)),
        ]:
            with patch.object(admin, "current", return_value=dict(self.status, **change)):
                with self.assertRaises(ValueError):
                    admin.rollback("previous", self.expected)
        run.assert_not_called()

    @patch.object(admin, "run")
    def test_previous(self, run):
        self.assertNotIn("stable", admin.targets(self.status))
        with patch.object(admin, "current", return_value=self.status):
            admin.rollback("previous", self.expected)
            with self.assertRaises(ValueError):
                admin.rollback("previous", self.expected)
        run.assert_called_once_with(admin.BOOTC, "rollback")
        self.assertTrue(admin.QUEUED.exists())

    @patch.object(admin, "locate", return_value=2)
    @patch.object(admin, "run")
    def test_last_stable(self, run, locate):
        for version in ("0.8.0", "1.0.0-alpha", "1.0.0-beta", "1.0.0-rc", "44"):
            admin.remember(self.status, version)
        run.assert_not_called()
        admin.remember(dict(booted=entry("c")), "1.0.0")
        run.assert_called_once_with(admin.OSTREE, "admin", "pin", "booted")
        self.assertEqual(admin.targets(self.status)["stable"]["version"], "1.0.0")
        with patch.object(admin, "current", return_value=self.status):
            admin.rollback("stable", admin.digest(entry("c")))
        run.assert_called_with(admin.OSTREE, "admin", "set-default", "2")

    @patch.object(software.subprocess, "run")
    def test_no_generic_admin_command(self, run):
        for key in ["previous/malformed", "arbitrary/" + self.expected]:
            with self.assertRaises(ValueError):
                software.work("rollback", key)
        run.assert_not_called()
        software.work("rollback", "previous/" + self.expected)
        self.assertEqual(
            run.call_args.args[0],
            ["/usr/bin/pkexec", "/usr/libexec/maplos-admin", "rollback", "previous", self.expected],
        )


class Android(unittest.TestCase):
    def test_slow_android_and_frozen_reconnect(self):
        store = "com.aurora.store"
        frozen = "Session: RUNNING\nContainer: FROZEN\nSession user: private"
        with patch.object(android, "bundle_issue", return_value=""), \
                patch.object(android.subprocess, "run") as service, \
                patch.object(android.subprocess, "Popen") as start, \
                patch.object(android.time, "sleep"), patch.object(android, "run") as run:
            service.return_value.returncode = 0
            run.side_effect = [frozen, android.subprocess.TimeoutExpired("list", 10),
                               "packageName: " + store, ""]
            progress = []
            self.assertIn("Requested", android.launch(store, progress.append))
            self.assertEqual(progress, ["Waking Android…", "Opening Aurora Store…"])
            start.assert_not_called()
            run.side_effect = [frozen, frozen]
            with patch.object(android, "wait_for_apps", side_effect=TimeoutError):
                message = android.launch(store)
                self.assertIn("Try Open again", message)
                self.assertNotIn("private", message)
            run.side_effect = ["Session: STOPPED"] + [""] * 50 + ["packageName: " + store, ""]
            start.return_value.poll.return_value = None
            with patch.object(android.time, "monotonic", side_effect=range(0, 152, 2)):
                self.assertIn("Requested", android.launch(store))
            start.assert_called_once()
        with patch.dict(android.os.environ, MAPL_REMOTE_SESSION="1"):
            self.assertIn("local desktop", android.launch(store))

    def test_visible_store_and_desktop_fallback(self):
        store = "com.aurora.store"
        tree = {"id": 42, "shell": "xdg_shell", "app_id": "waydroid." + store, "visible": True}
        with patch.dict(android.os.environ, SWAYSOCK="fixture"), \
                patch.object(android.subprocess, "check_output", return_value=json.dumps(tree)):
            self.assertEqual(android.window_result(store), "Aurora Store opened.")
        with patch.object(android.time, "sleep"), patch.object(android, "run",
                side_effect=["Session: RUNNING", "", ""]) as run:
            self.assertIn("Overview", android.desktop(store))
            run.assert_any_call("show-full-ui")
            run.assert_called_with("app", "launch", store)
            with self.assertRaises(ValueError):
                android.desktop("another.app")
            with patch.dict(android.os.environ, MAPL_REMOTE_SESSION="1"):
                self.assertIn("local desktop", android.desktop(store))

    def test_pinned_payloads(self):
        self.assertEqual(set(android.STORES), set(android_bundle.STORES))
        self.assertEqual(set(android_bundle.IMAGES), {"x86_64", "arm64"})
        with tempfile.TemporaryDirectory() as tmp:

            def response():
                data = io.BytesIO(b"apk")
                data.status = 200
                data.geturl = lambda: "https://example.invalid/app.apk"
                return data

            with patch.object(android_bundle, "urlopen", side_effect=[response(), response()]):
                path = Path(tmp, "app.apk")
                with self.assertRaises(ValueError):
                    android_bundle.download(["fixture"], "bad", path, 100)
                android_bundle.download(["fixture"], hashlib.sha256(b"apk").hexdigest(), path, 100)

    def test_bundle_diagnostics(self):
        with self.assertRaises(ValueError):
            android.launch("unknown")
        with patch.object(Path, "is_file", autospec=True) as exists:
            for name, reason in (
                ("waydroid", "Waydroid isn’t installed"),
                ("maplos-admin", "Android setup helper is missing"),
                ("system.img", "Android system image is missing"),
                ("vendor.img", "Android vendor image is missing"),
                ("com.aurora.store.apk", "Aurora Store installer is missing"),
            ):
                exists.side_effect = lambda path: path.name != name
                self.assertEqual(android.bundle_issue("com.aurora.store"), reason)
                self.assertEqual(android.launch("com.aurora.store"), reason)
            self.assertEqual(android.bundle_issue("org.fdroid.fdroid"), "")

    @patch.object(android, "bundle_issue", return_value="")
    @patch.object(android, "binder_available")
    @patch.object(android.subprocess, "run")
    def test_android_start_diagnostics(self, run, binder, files):
        store = "org.fdroid.fdroid"
        run.return_value.returncode = 1
        binder.return_value = False
        self.assertIn("Binder", android.launch(store))
        self.assertEqual(run.call_count, 1)
        binder.return_value = True
        for code, message in [(126,"cancelled"), (127,"approval"), (20,"initialise"), (21,"container")]:
            run.return_value.returncode = code
            self.assertIn(message, android.launch(store))
        run.return_value.returncode = 0
        with patch.object(android, "run", side_effect=["Session: RUNNING", "  packageName: platform", "ok"]), \
                patch.object(android, "wait_for_apps", side_effect=[{"platform"}, TimeoutError]):
            self.assertIn("install F-Droid", android.launch(store))

    @patch.object(android, "bundle_issue", return_value="")
    @patch.object(android.subprocess, "run")
    @patch.object(android, "run")
    def test_offline_store_install(self, run, service, available):
        service.return_value.returncode = 0

        for package in android.STORES:
            run.reset_mock()
            run.side_effect = [
                "Session: RUNNING",
                "packageName: platform",
                "",
                "packageName: " + package,
                "",
            ]
            android.launch(package)
            run.assert_any_call("app", "install", str(android.BASE / (package + ".apk")))
            run.assert_called_with("app", "launch", package)
            run.reset_mock()
            run.side_effect = ["Session: RUNNING", "packageName: " + package, ""]
            android.launch(package)
            self.assertEqual(run.call_count, 3)
            run.assert_called_with("app", "launch", package)


if __name__ == "__main__":
    unittest.main()

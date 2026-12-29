"""No account, browser, network or system keyring is required."""

import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import re

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "image/atomic"))
import software


class Software(unittest.TestCase):
    def test_channels(self):
        releases = [
            dict(tag_name=t)
            for t in (
                "v0.8.0",
                "v0.9",
                "v1.0-alpha.2",
                "v1.0-beta.1",
                "v1.0",
                "v1.1-beta",
                "v1.2-alpha",
                "wrong",
                "v2.0-dev",
            )
        ]
        self.assertIsNone(software.latest(releases[:2], 1, "0.8.0-dev"))
        self.assertEqual(software.latest(releases[:2], 2, "0.8.0-dev"), "v0.9")
        self.assertEqual(
            [software.latest(releases, c, "0.8.0-dev") for c in range(3)],
            ["v1.0", "v1.1-beta", "v1.2-alpha"],
        )
        self.assertIsNone(software.latest(releases, 2, "2.0"))

    def test_market(self):
        with patch.object(software.subprocess, "run") as run:
            with self.assertRaises(ValueError):
                software.work("install", "unlisted")
            run.assert_not_called()
            software.work("install", "org.videolan.VLC")
            self.assertIn("--user", run.call_args.args[0])

    def test_firefox(self):
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.dict(os.environ, XDG_DATA_HOME=tmp),
            patch.object(os, "execvp") as launch,
        ):
            software.browser()
            root = Path(launch.call_args.args[1][-1])
            prefs = root / "user.js"
            self.assertIn('user_pref("browser.startup.homepage", "about:home")', prefs.read_text())
            prefs.write_text('user_pref("toolkit.legacyUserProfileCustomizations.stylesheets", true);\n'
                             'user_pref("browser.startup.page", 3);\n')
            software.browser()
            self.assertNotIn('"browser.startup.page", 3', prefs.read_text())
            self.assertIn('"browser.startup.page", 1', prefs.read_text())
            style = root / "chrome/userChrome.css"
            self.assertIn("#211d1e", style.read_text())
            style.write_text(style.read_text() + "/* Custom */")
            (root / "user.js").write_text('user_pref("test.keep", true);')
            software.browser(True)
            software.browser(True)
            self.assertIn("test.keep", (root / "user.js").read_text())
            self.assertIn("/* Custom */", style.read_text())
            self.assertIn("#fffaf4", style.read_text())
            self.assertEqual(style.read_text().count("/* maplOS begin */"),1)
            self.assertIn('@-moz-document url("about:home"), url("about:newtab")',
                          (root / "chrome/userContent.css").read_text())
            with self.assertRaises(ValueError):
                software.browser(False, "--unsafe")

    def test_english(self):
        for file in (ROOT / "shell").rglob("*.qml"):
            for label in re.findall(r'"([^"\n]*)"', file.read_text()):
                self.assertNotRegex(
                    label, r"(?i)\b(centers?|colors?|favorites?|behavior|canceled)\b", str(file)
                )


if __name__ == "__main__":
    unittest.main()

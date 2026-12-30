"""Exercise task grouping without Qt, including a hidden window and duplicate titles."""

from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "image/atomic"))
from tasks import records, groups, launcher, action, applications


def client(ident, key, pid=0):
    return dict(id=ident, name="Same title", shell="xdg_shell", app_id=key, pid=pid)


class Tasks(unittest.TestCase):
    def test_mixed_session(self):
        tree = dict(
            nodes=[
                client(1, "maple", 99),
                client(2, "7zfm.exe"),
                client(3, "waydroid.org.example.music"),
            ],
            floating_nodes=[
                dict(
                    type="workspace",
                    name="__i3_scratch",
                    floating_nodes=[client(4, "7zfm.exe")],
                )
            ],
        )
        rows = list(records(tree, 99))
        self.assertEqual([r["id"] for r in rows], [2, 3, 4])
        apps = groups(rows, [], [])
        self.assertEqual([g["label"] for g in apps], ["7-Zip", "Music"])
        self.assertEqual(len(apps[0]["windows"]), 2)
        self.assertTrue(rows[-1]["hidden"])
        self.assertEqual(action(rows[-1], "focus"), "[con_id=4] scratchpad show, focus")
        self.assertEqual(action(rows[0], "hide"), "[con_id=2] move scratchpad")
        self.assertIsNone(action(rows[-1], "hide"))

    def test_office_and_thunderbird(self):
        entries = [client(1, "net.thunderbird.Thunderbird"), client(2, "thunderbird"),
                   client(3, "libreoffice"), client(4, "libreoffice-calc")]
        entries[2]["name"] = "Test.odt — mapl office Writer"
        rows = list(records(dict(nodes=entries),99))
        self.assertEqual([r["key"] for r in rows],
                         ["thunderbird","thunderbird","libreoffice-writer","libreoffice-calc"])
        self.assertEqual(len(groups(rows,[],[])), 3)

    def test_fedora_app_ids(self):
        rows = list(records(dict(nodes=[client(1, "org.mozilla.firefox"),
                       dict(client(2, "soffice.bin"), name="Select database")]), 99))
        self.assertEqual([r["key"] for r in rows], ["firefox", "libreoffice-base"])

    def test_browser_subtitles(self):
        for title, expected in (("Mozilla Firefox", "New Tab"),
                ("A recipe — Mozilla Firefox", "A recipe"),
                ("Inbox — Mozilla Firefox Private Browsing", "Inbox · Private Browsing"),
                ("Firefox developer guide — Mozilla Firefox", "Firefox developer guide"),
                ("Mozilla Firefox Private Browsing", "Private Browsing")):
            row, = records(dict(client(1, "org.mozilla.firefox"), name=title), 99)
            self.assertEqual((row["label"], row["title"]), ("mapl Browser", expected))
        row, = records(dict(client(2, "editor"), name="Mozilla Firefox"), 99)
        self.assertEqual(row["title"], "Mozilla Firefox")

    def test_application_menu(self):
        with tempfile.TemporaryDirectory() as tmp:
            top, fallback = Path(tmp, "user"), Path(tmp, "system")
            top.mkdir()
            fallback.mkdir()
            text = "[Desktop Entry]\nName=Maps\nType=Application\nExec=maps %u\nCategories=Network;\n"
            (fallback / "maps.desktop").write_text(text)
            (fallback / "helper.desktop").write_text(text + "NoDisplay=true\n")
            (top / "broken.desktop").write_text("Bad entry")
            (top / "other.desktop").write_text(text + "OnlyShowIn=Other;\n")
            rows = list(applications([top, fallback]))
            self.assertEqual([(r["key"], r["group"]) for r in rows], [("maps", "Internet")])
            self.assertNotIn("Exec", rows[0])
            (top / "maps.desktop").write_text("[Desktop Entry]\nHidden=true\n")
            self.assertFalse(list(applications([top, fallback])))

    def test_pinning(self):
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "music.desktop").touch()
            self.assertEqual(groups([], ["music"], [tmp])[0]["windows"], [])
            self.assertFalse(launcher("../music", [tmp]))
            self.assertFalse(launcher("foo; exec bar", [tmp]))
        with self.assertRaises(ValueError):
            action({"id": "42] kill"}, "focus")


if __name__ == "__main__":
    unittest.main()

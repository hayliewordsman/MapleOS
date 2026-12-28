"""Brand and disk safety checks with synthetic defaults and real shell artwork."""

from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "image/installer"), str(ROOT / "image/atomic")]
from brand import menu
from runtime import CONFIG, SOURCE, interactive_defaults, title
from branding import identity


class Branding(unittest.TestCase):
    def test_media(self):
        for arch in ("aarch64", "x86_64"):
            label = "Fedora-S-dvd-" + arch + "-44"
            source = ("menuentry 'Install Fedora Linux 44' {\n"
                      f" linux /vmlinuz inst.stage2=hd:LABEL={label} inst.ks=hd:LABEL={label}:/osbuild.ks rd.live.check quiet\n"
                      "}\nmenuentry 'Rescue a Fedora Linux system' {\n}\n")
            out = menu(source, "1.0.0-beta.2")
            self.assertIn("Install maplOS 1.0.0-beta.2", out)
            self.assertIn("Rescue a maplOS system", out)
            self.assertIn("inst.stage2=hd:LABEL=" + label, out)
            self.assertIn("rd.live.check", out)
            self.assertNotIn("inst.ks=", out)
            with self.assertRaises(ValueError):
                menu(source.replace("osbuild.ks", "new.ks"), "1.0.0-beta.2")

    def test_only_local_payload(self):
        defaults = interactive_defaults(SOURCE + "\nclearpart --all\nrootpw --lock\nautopart\nreboot\n")
        self.assertEqual(defaults.strip(), SOURCE)
        with self.assertRaises(ValueError):
            interactive_defaults("url --url=https://example.invalid")
        self.assertNotIn("UserSpoke", CONFIG)
        self.assertIn("custom_stylesheet = /usr/share/anaconda/maplos/anaconda-gtk.css", CONFIG)
        self.assertEqual(title("1.0.0-beta.2"), "1.0 Beta 2")

    def test_os_identity(self):
        original = 'NAME="Fedora Linux"\nID=fedora\nVERSION_ID=44\nPRETTY_NAME="Fedora Linux 44"\n'
        result = identity(original, "1.0.0-beta.2")
        self.assertIn('PRETTY_NAME="maplOS 1.0.0-beta.2"', result)
        self.assertIn('DEFAULT_HOSTNAME="maplos"', result)
        self.assertIn('ID=fedora\nVERSION_ID=44', result)
        self.assertEqual(identity(result, "1.0.0-beta.2"), result)


if __name__ == "__main__":
    unittest.main()

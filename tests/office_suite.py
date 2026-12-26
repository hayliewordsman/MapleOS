"""Check profile isolation and compact menus without opening the user's Office."""
from pathlib import Path
from unittest.mock import patch
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET
import os
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "image/atomic"))
import suite


with TemporaryDirectory(prefix="office tests ") as tmp:
    root = Path(tmp)
    binary = root / "program/soffice"
    modules = root / "share/config/soffice.cfg/modules"
    for name in suite.MODULES.values():
        folder = modules / name
        (folder / "menubar").mkdir(parents=True)
        (folder / "toolbar").mkdir()
        (folder / "toolbar/standardbar.xml").touch()
        (folder / "menubar/menubar.xml").write_text(
            f'<menu:menubar xmlns:menu="{suite.MENU}">' +
            ''.join(f'<menu:menu menu:id="{i}"/>' for i in range(9)) + '</menu:menubar>')
    config = root / "user settings"
    profiles = set()
    with patch("shutil.which", return_value=str(binary)), patch.dict(os.environ, XDG_CONFIG_HOME=str(config)):
        for compact in (True, False):
            for light in (True, False):
                for module in suite.MODULES:
                    args, env = suite.command(module, compact, light)
                    assert args[0] == str(binary) and args[2] == "--" + module
                    assert "%20" in args[1]
                    profiles.add(args[1])
                    theme = "mapl-light" if light else "mapl-dark"
                    assert env["GTK_THEME"] == theme
                    data = Path(env["XDG_DATA_DIRS"].split(":")[0])
                    assert (data / "themes" / theme / "gtk-3.0/gtk.css").is_file()
                mode = "phone" if compact else "desktop"
                user = config / "mapl-office" / mode / theme / "user"
                settings = user / "registrymodifications.xcu"
                assert "mapl office" in settings.read_text()
                assert (user / "config").exists() == compact
                if compact:
                    for name in suite.MODULES.values():
                        menu = user / "config/soffice.cfg/modules" / name / "menubar/menubar.xml"
                        top = ET.parse(menu).getroot()
                        assert len(top) == 4
                        ids = [el.get(f"{{{suite.MENU}}}id") for el in list(top)[:3] + list(top[3][0])]
                        assert ids == [str(i) for i in range(9)]
                    bar = user / "config/soffice.cfg/modules/swriter/toolbar/standardbar.xml"
                    assert ".uno:BrowseView" in bar.read_text()
                    bar.write_text("my customization")
                settings.write_text("keep my settings")
                suite.command("writer", compact, light)
                assert settings.read_text() == "keep my settings"
                if compact:
                    assert bar.read_text() == "my customization"
        assert len(profiles) == 4
        try:
            suite.command("--accept", True, False)
        except ValueError:
            pass
        else:
            raise AssertionError("unexpected switch allowed")
print("PASS six modules, both themes, menu preservation, launch arguments and isolated profiles")

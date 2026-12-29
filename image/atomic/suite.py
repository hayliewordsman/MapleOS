"""Launch a complete LibreOffice module with the mapl office profile."""
from pathlib import Path
import os
import shutil
from xml.etree import ElementTree as ET

MODULES = {
    "writer": "swriter", "calc": "scalc", "impress": "simpress",
    "draw": "sdraw", "base": "dbapp", "math": "smath",
}
MENU = "http://openoffice.org/2001/menu"
TOOL = "http://openoffice.org/2001/toolbar"
LINK = "http://www.w3.org/1999/xlink"
REG = "http://openoffice.org/2001/registry"
for prefix, namespace in (("menu", MENU), ("toolbar", TOOL), ("xlink", LINK), ("oor", REG)):
    ET.register_namespace(prefix, namespace)


def write_once(path, tree):
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    try:
        with path.open("xb") as file:
            ET.ElementTree(tree).write(file, encoding="utf-8", xml_declaration=True)
    except FileExistsError:
        pass  # Keep the user's later customizations.


def compact_ui(source, target):
    # Preserve localized upstream menus, including commands added by the distribution.
    for name, module in MODULES.items():
        menu = Path(module, "menubar/menubar.xml")
        if (source / menu).is_file() and not (target / menu).exists():
            tree = ET.parse(source / menu).getroot()
            if len(tree) > 4:
                rest = list(tree)[3:]
                more = ET.SubElement(tree, f"{{{MENU}}}menu", {
                    f"{{{MENU}}}id": ".uno:MaplMore", f"{{{MENU}}}label": "More"})
                popup = ET.SubElement(more, f"{{{MENU}}}menupopup")
                for entry in rest:
                    tree.remove(entry)
                    popup.append(entry)
                write_once(target / menu, tree)
        bars = {"standardbar": "Open Save Undo Redo Cut Copy Paste"}
        if name == "writer":
            bars["standardbar"] += " BrowseView"
            bars["textobjectbar"] = "Bold Italic Underline DefaultBullet DefaultNumbering LeftPara CenterPara RightPara"
        if name == "calc":
            bars["formatobjectbar"] = "Bold Italic Underline NumberFormatCurrency NumberFormatPercent NumberFormatDate"
        if name == "math":
            bars = {"toolbar": "Open Save Undo Redo Copy Paste"}
        for bar, commands in bars.items():
            rel = Path(module, "toolbar", bar + ".xml")
            if not (source / rel).is_file():
                continue
            toolbar = ET.Element(f"{{{TOOL}}}toolbar")
            for command in commands.split():
                ET.SubElement(toolbar, f"{{{TOOL}}}toolbaritem", {f"{{{LINK}}}href": ".uno:" + command})
            write_once(target / rel, toolbar)


def configure(profile, install, compact, light):
    user = profile / "user"
    settings = ET.Element(f"{{{REG}}}items")

    def set_value(path, name, value):
        item = ET.SubElement(settings, "item", {f"{{{REG}}}path": "/org.openoffice." + path})
        prop = ET.SubElement(item, "prop", {f"{{{REG}}}name": name, f"{{{REG}}}op": "fuse"})
        ET.SubElement(prop, "value").text = value

    set_value("Setup/Product", "ooName", "mapl office")
    set_value("Office.Common/Misc", "FirstRun", "false")
    set_value("Office.Common/Misc", "ShowTipOfTheDay", "false")
    set_value("Office.Common/Appearance", "ApplicationAppearance", "1" if light else "2")
    icons = "colibre" if light else "colibre_dark"
    if (install / f"share/config/images_{icons}.zip").exists():
        set_value("Office.Common/Misc", "SymbolStyle", icons)
    if compact:
        set_value("Office.Writer/Layout/Window", "ShowRulers", "false")
        set_value("Office.Impress/Misc/NewDoc", "AutoPilot", "false")
        for view in ("ImpressView", "DrawView"):
            set_value("Office.Impress/MultiPaneGUI/SlideSorterBar/Visible", view, "false")
        set_value("Office.Draw/Layout/Display", "Ruler", "false")
        rel = "config/soffice.cfg/modules"
        compact_ui(install / "share" / rel, user / rel)
    write_once(user / "registrymodifications.xcu", settings)


def command(module, compact, light):
    if module not in MODULES:
        raise ValueError("Unknown office module")
    binary = shutil.which("soffice") or shutil.which("libreoffice")
    if not binary:
        raise FileNotFoundError("LibreOffice is not installed")
    install = Path(binary).resolve().parents[1]
    # Some distributions use a shell wrapper in /usr/bin.
    for candidate in (install, Path("/usr/lib64/libreoffice"), Path("/usr/lib/libreoffice")):
        if (candidate / "share/config/soffice.cfg/modules").is_dir():
            install = candidate
            break
    config = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    theme = "mapl-light" if light else "mapl-dark"
    profile = config.absolute() / "mapl-office" / ("phone" if compact else "desktop") / theme
    configure(profile, install, compact, light)
    data_dirs = os.environ.get("XDG_DATA_DIRS") or "/usr/local/share:/usr/share"
    env = dict(os.environ, GTK_THEME=theme, GTK_CSD="1", SAL_USE_VCLPLUGIN="gtk3",
               XDG_DATA_DIRS=f"{Path(__file__).resolve().parent}:{data_dirs}")
    return [binary, "-env:UserInstallation=" + profile.as_uri(), "--" + module], env

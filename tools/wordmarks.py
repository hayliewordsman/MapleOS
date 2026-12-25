"""Build the two small, fixed wordmark faces from the bundled OFL fonts."""

from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

FONTS = Path(__file__).resolve().parents[1] / "shell/MapleUI/fonts"


def freeze(source, family, style, text, axes):
    font = TTFont(FONTS / (source + ".ttf"), recalcTimestamp=False)
    instantiateVariableFont(font, axes, inplace=True)
    # Fraunces rvrn otherwise replaces the sloping m with m.alt at text sizes.
    # These fixed Latin names need kerning but no glyph substitutions.
    del font["GSUB"]
    del font["STAT"]
    options = subset.Options()
    options.name_IDs = ["*"]  # Retain copyright and licence information.
    subsetter = subset.Subsetter(options)
    subsetter.populate(text=text)
    subsetter.subset(font)
    full = f"{family} {style}"
    ps = full.replace(" ", "-")
    names = {1: family, 2: style, 3: ps, 4: full, 6: ps, 16: family, 17: style}
    table = font["name"]
    for key, value in names.items():
        table.removeNames(nameID=key)
        table.setName(value, key, 3, 1, 0x409)
    assert font["OS/2"].usWeightClass == axes["wght"]
    font.save(FONTS / (ps + ".ttf"))


if __name__ == "__main__":
    freeze("Fraunces", "mapl Serif", "SemiBold", "mapl",
           {"opsz": 9, "wght": 600, "SOFT": 0, "WONK": 1})
    freeze("DMSans", "mapl Sans", "Medium", "OS technologies compute book keys leaf",
           {"opsz": 14, "wght": 500})

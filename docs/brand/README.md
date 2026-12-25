# mapl artwork

## Maple leaf logomark

[Maple](maple-logomark.svg) · [Black](maple-logomark-black.svg) · [White](maple-logomark-white.svg)

The standalone leaf has a transparent centre on every background. Its
[master SVG](../../shell/maple.svg) supplies the desktop toolbar, About screen,
Qt boot preview and engraving. The **mapl leaf** phone wordmark is listed
separately below.

## Wordmarks

Use the light lettering on dark backgrounds and the dark lettering on light
backgrounds. These SVGs contain outlines and work without installed fonts.

| Name | Dark background | Light background |
| --- | --- | --- |
| mapl technologies | [SVG](mapl-technologies-on-dark.svg) | [SVG](mapl-technologies-on-light.svg) |
| maplOS | [SVG](maplOS-on-dark.svg) | [SVG](maplOS-on-light.svg) |
| mapl compute | [SVG](mapl-compute-on-dark.svg) | [SVG](mapl-compute-on-light.svg) |
| mapl book | [SVG](mapl-book-on-dark.svg) | [SVG](mapl-book-on-light.svg) |
| mapl keys | [SVG](mapl-keys-on-dark.svg) | [SVG](mapl-keys-on-light.svg) |
| mapl leaf | [SVG](mapl-leaf-on-dark.svg) | [SVG](mapl-leaf-on-light.svg) |

The [mapl keys engraving](../keys/Maple-Keys.svg) stacks the two words
beneath the leaf. Black indicates which areas to etch.

The [shell wordmark](../../shell/MapleUI/Wordmark.qml) supplies the type,
tracking and spacing. It sets mapl in Fraunces SemiBold and the rest of
the name in DM Sans Medium. Only maplOS omits the space. See the
[font sources and licences](../../shell/MapleUI/fonts/).

To rebuild the static subsets and export the artwork, use fonttools 4.61.1
and PySide6 6.9.3. Run both commands from the project root.
The export also creates `out/mapl-wordmarks.zip` with all the SVGs.

```sh
python3 tools/wordmarks.py
QT_QPA_PLATFORM=offscreen python3 tools/export_wordmarks.py
```

# Beta 3 development · mapl Fonts

In Files, double-click a local `.ttf` or `.otf` file. Alternatively, select the
file and choose **Preview**. A separate window shows the family, style, file
format and whether the font is variable. Type your own sample, change the
preview size or choose **Reset**. None of those actions installs a font.

![The mapl Fonts window showing a DM Sans preview, a size slider and Install for me](font-preview.png)

Choose **Install for me** to add the previewed font to your account. No
administrator password is needed. Reopen any application that has cached its
font list. The font stays available after you move the original file.

The installer uses Fontconfig's per-user fonts directory under
`$XDG_DATA_HOME/fonts/mapl` (normally `~/.local/share/fonts/mapl`). It skips
an existing family and style. It never replaces files or installs system-wide.
It accepts regular local files up to 64 MiB. Extract archives first. Collections,
web fonts, batch installation and removal are outside this preview.

## Checks

Run `QT_QPA_PLATFORM=offscreen QT_QUICK_BACKEND=software python tests/fontviewer.py`
with PySide6, Fontconfig and the URW Base35 OpenType fonts installed. This uses
an isolated font configuration and temporary home. It tests actual preview
windows and the Files controls. On a packaged desktop, confirm that opening
a file from another application offers mapl Fonts and that a newly opened
office document can use the installed font.

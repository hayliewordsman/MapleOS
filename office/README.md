# mapl office

Desktop document editing and recovery are the 1.0 priorities. Phone and
tablet adaptations below are prototypes for the [v2 roadmap](../docs/roadmap.md#v2--touch-tablets-and-phones).

In the live session, open Apps → Office on a phone or the desktop menu →
Office → mapl office. Choose Writer, Calc, Impress, Draw, Math or Base.
Use the module's File menu to open an existing document. The shell registers
these as external windows in the Dock and Overview. Quick draft runs in the
shell and stays open when you return to the module picker.

## What to try

| Module | Phone behaviour | Remaining work |
| --- | --- | --- |
| Writer | Tap the screen-and-globe button at the right of the first toolbar for Web View. Text wraps to the viewport. View → Normal restores the print layout. | Page view can scroll horizontally. Verify tables, images, selections and the file picker. |
| Calc | Common number formats and text emphasis are in the compact toolbar. | The formula bar and grid need touch-sized editing controls. |
| Impress | A new file skips the large template chooser and hides slide thumbnails. | Test slide ordering and presentation mode. |
| Draw | The pages pane and rulers start hidden. | Check tool palettes, pinch zoom and selection handles. |
| Math | Enter a formula with the hardware keyboard. | The formula editor and preview compete for vertical space. |
| Base | Use a monitor for the database wizard. | Its desktop dialog is clipped on the square screen. Test embedded databases with the distribution drivers. |

The compact menus gather remaining top-level menus under More. Menu entries
come from the installed suite. Native dialogs can still exceed the screen.
Use the desktop for complex documents. External windows do not inherit the
shell's gesture handle. Use the window close control or Super+Tab for Overview.

**Quick draft** is a separate phone editor for simple documents. It can
open a copy of UTF-8 text or a simple ODT from Documents, mapl Notes or
mapl office. It retains paragraph text, bold, italics and underline.
Use the magnifier or Ctrl+F to find text, move between matches and
replace the selected occurrence. Undo restores its formatting.
Bullets are plain characters. It does not retain images, tables, tracked
changes or full page formatting. Save copy creates a new ODT in Documents
under mapl office. Existing files are never overwritten. The title is the
suggested filename. A private local recovery file keeps the current draft,
formatting and cursor across restarts. This editor follows the phone onto
a monitor and back with the same selection and undo history.

## Runtime and source

The [Fedora image recipe](../image/atomic/Containerfile) uses the distribution
packages for both CPU architectures. The session archive contains the launcher,
themes and Quick draft. On a test host install LibreOffice including all six
modules, the GTK 3 plugin, icons, database drivers and Java where needed.
The [launcher](../image/atomic/suite.py) looks for soffice or libreoffice on PATH.
Use the mapl office launcher to apply the profile. File associations and
launches outside maplOS can still use the distribution defaults.

The module launch selects dark mapl or light mapl and a desktop or phone
profile under XDG_CONFIG_HOME/mapl-office (normally ~/.config/mapl-office).
The profiles keep separate preferences and recent files. First use seeds the
menus and settings. User customizations survive the next launch. Moving a
running external window or changing theme does not switch its profile.
Save and close documents before switching layouts. The GTK theme is scoped
to the child process. The standard LibreOffice user profile is left alone.

The [LibreOffice core source](https://github.com/LibreOffice/core/tree/08dfbf04dcac895fc3a8d30dbf5a00de1b9dda5e)
is pinned as a shallow submodule at libreoffice-26.2.7.3. The source build
is a separate development path for custom branding. The normal system image
does not compile this checkout. Use a Linux build host with the
[upstream build dependencies](https://wiki.documentfoundation.org/Development/BuildingOnLinux),
PySide6 and enough space for a full LibreOffice build. From the maplOS root run

```sh
git submodule update --init --depth 1 office/upstream
sh office/configure.sh
make -C build/office
```

The configure script verifies the source revision and generates the splash
and About artwork from the shell's leaf and two typefaces. It does not install
over a working suite. Test the resulting instdir/program/soffice on a separate
host or prepend that program directory to the test session's PATH.

## Validation and distribution

Run `make test` for profile tests, `REQUIRE_WRITER=1 python3 tests/office_editor.py`
for the editor and ODT to DOCX conversion and `make docking-test` for Sway
hotplug. The development review used packaged LibreOffice 25.2.3.2 on
x86-64 and virtual Sway outputs at 358 × 360 and 1024 × 700. The full
source build, Fedora image, physical touch input and ARM64 remain unverified.

LibreOffice is a project of The Document Foundation and its contributors.
This is an independent integration. Preserve upstream COPYING, COPYING.MPL,
COPYING.LGPL, third-party notices, fonts and icon licences. Provide the
corresponding source for covered files and changes with any binary
distribution. Review the [upstream licences](https://www.libreoffice.org/about-us/licenses/)
and [trademark policy](https://www.documentfoundation.org/trademark-policy/)
before shipping a downstream build. Track upstream security fixes separately
from the Fedora package updates.

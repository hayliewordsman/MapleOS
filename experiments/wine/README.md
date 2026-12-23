# Rounded 7-Zip frame study

This is an opt-in experiment for the Windows x64 7-Zip File Manager on
Wine's Wayland driver. It is separate from the MapleOS session package.
The proxy renders the shell's MapleBar with DM Sans and the shared 21 px
panel radius. It keeps the guest buffer intact and presents a copy to Sway.
Full screen uses square display edges. Minimize moves the window to the
scratchpad, where the Maple Dock and Overview can restore it.

## Repeat the check

On Linux with PySide6, Qt Quick and Qt SVG, run `make frame-test` from the
repo root. This renders the actual header over a synthetic shared-memory
buffer and checks transparency before and after full screen. No Wine
installation is needed for this rendering check.

## Live study

Use a disposable single-user test desktop with a private XDG_RUNTIME_DIR,
a single Sway output at scale 1 and a working SWAYSOCK. Use trusted test
files only. A Wine prefix does not sandbox Windows programs. This proxy
handles display buffers and input for the connected client and implements
only the Wayland messages needed for this experiment. Do not set it as the
session-wide display or expose its socket to other users.

Start from this repo with Python fontTools, PySide6, Wine 10.19 and
wineserver in PATH. Prepare a fresh disposable prefix.

```sh
repo=$PWD
export WINEPREFIX="$(mktemp -d)"
unset DISPLAY
wineboot -i
(cd "$WINEPREFIX" && python3 "$repo/experiments/wine/theme.py")
cp "$WINEPREFIX"/DMSans-*.ttf "$WINEPREFIX/drive_c/windows/Fonts/"
wine regedit /S "$WINEPREFIX/maple.reg"
wineserver -w
```

Place the extracted official [7-Zip 26.06 x64](https://github.com/ip7z/7zip/releases/tag/26.06)
program files in `$WINEPREFIX/drive_c/7-Zip` and a test archive at
`$WINEPREFIX/drive_c/Maple/Weekend.zip`. Run the proxy from another terminal
in the same Sway session, from the repo root.

```sh
python3 experiments/wine/frame.py
```

After the ready message, launch from the original terminal with the
same prefix.

```sh
WAYLAND_DISPLAY=maple-7zip wine 'C:\7-Zip\7zFM.exe' 'C:\Maple\Weekend.zip'
```

Check the document name, open File, minimize and restore from the Dock.
Toggle full screen and return to a floating window. Check the corners
again. Close 7-Zip before stopping the proxy with Ctrl+C.

Only the `7zfm.exe` main window with a title starting with `C:` qualifies
for decoration. The experiment relies on fixed header metrics, XRGB
shared-memory buffers and one output. Custom chrome, other drives,
resizable pools, GPU buffers, mixed scaling and general dialog handling
are outside the tested path. Switching geometries can leave a stale strip
until Wine repaints. This technique incurs extra buffer copies.

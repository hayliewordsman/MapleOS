# Notes in 0.6.1-dev

Open Notes from Apps or the Dock. Choose **New note**, type a title and press
Enter to start writing. **All notes** searches the titles and bodies of local
drafts. Select a result or press Enter to open the first match. Notes keeps
the current editor when moving between the phone and an external display.
Undo history is local to that editor and resets when switching notes.

The installed session stores the notebook in `~/.config/MapleOS/notes.ini`.
The original 0.6 note keeps its text, cursor and checklist keys. New notes
and the selected index use separate keys. Back up this file before testing.
It contains unencrypted text. Autosave runs after 400 ms of inactivity and
on normal application exit. A sudden crash may lose recent changes. An
unreadable library disables autosave to preserve the damaged data. Standalone
shell previews have no persistent library.

## Local document copies

In the Fedora session, choose **All notes → Import**. Pick a file from
Documents or its **mapl Notes** subfolder. The picker shows local UTF-8
`.txt` files and simple `.odt` documents. A new note receives the text.
The original file stays untouched. Styles, images, links and layout do
not transfer. Complex content such as tables can prevent import. Files
are limited to 2 MiB, with up to 1 MiB of ODT content XML, 128 KiB of
plain text input or 131,072 characters of extracted document text.

Choose **Export ODT** (or **ODT** on a small display) to write a new file
in **Documents → mapl Notes**. The note title becomes a heading and any
sample checklist becomes plain text. Repeating an export numbers each
additional copy. Export requires a local filesystem that supports hard links.
The shell uses Qt for this workflow. Full document editing and formatting
preservation are [mapl office goals](roadmap.md#10-beta--open-testing-on-qualified-devices).

## Checks

Run `make notes-test` with PySide6 6.9.3 to exercise the mobile interface,
0.6 migration, search, export, reimport and desktop recovery in a temporary
home directory. With LibreOffice installed, the test opens the generated
file in Writer and compares its text. Use `REQUIRE_WRITER=1 make notes-test`
to require that check. Run `make docking-test` for the Sway handoff.

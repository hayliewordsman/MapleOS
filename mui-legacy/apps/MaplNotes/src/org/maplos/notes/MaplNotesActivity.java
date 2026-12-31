package org.maplos.notes;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.BroadcastReceiver;
import android.content.DialogInterface;
import android.content.Intent;
import android.graphics.Paint;
import android.graphics.drawable.ColorDrawable;
import android.os.Bundle;
import android.os.Environment;
import android.text.Editable;
import android.text.TextUtils;
import android.text.TextWatcher;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.View;
import android.view.Window;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import android.widget.Toast;

import org.json.JSONArray;
import org.json.JSONObject;
import org.maplos.mui.ui.MaplStyle;
import org.maplos.mui.ui.MaplThemeManager;
import org.maplos.mui.ui.MaplUiKit;

import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.text.SimpleDateFormat;
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Collections;
import java.util.Comparator;
import java.util.Date;
import java.util.Deque;
import java.util.List;
import java.util.Locale;

/**
 * mapl notes — Full multi-note, multi-notebook app ported from MapleOS shell/Notes.qml.
 *
 * Features:
 *  - Unlimited persistent notes stored in JSON (`notes_db.json`)
 *  - Notebooks / folders (All notes, Personal, Work, Outdoors, Ideas) + search filter
 *  - Pin notes to top, create/duplicate/delete notes, share or export as Markdown (.md)
 *  - Fraunces SemiBold editorial titles + DM Sans body + undo/redo stack + bullet checklists
 *  - Split-pane tablet layout (landscape & wide portrait) + zero-flash MaplSplashTheme
 */
public class MaplNotesActivity extends Activity {
    private static final String[] NOTEBOOKS = {"All notes", "Personal", "Work", "Outdoors", "Ideas"};

    private static final class Note {
        String id;
        String title;
        String body;
        String notebook;
        boolean pinned;
        long updatedAt;
    }

    private MaplStyle style;
    private BroadcastReceiver themeReceiver;
    private final List<Note> notes = new ArrayList<Note>();
    private String selectedNotebook = "All notes";
    private String searchQuery = "";
    private Note activeNote;

    private LinearLayout notebookChips;
    private LinearLayout noteListBox;
    private EditText titleInput;
    private EditText bodyInput;
    private TextView metaLabel;
    private Button pinBtn;
    private Button folderBtn;

    private final Deque<String> undoStack = new ArrayDeque<String>();
    private final Deque<String> redoStack = new ArrayDeque<String>();
    private boolean loadingNote = false;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        requestWindowFeature(Window.FEATURE_NO_TITLE);
        style = MaplStyle.of(this);
        getWindow().setBackgroundDrawable(new ColorDrawable(style.canvas));
        themeReceiver = MaplThemeManager.registerAutoRecreate(this);
        loadNotes();
        if (notes.isEmpty()) seedWelcomeNotes();
        activeNote = notes.get(0);
        buildUi();
        bindActiveNote();
        renderNoteList();
    }

    @Override
    protected void onPause() {
        saveNotes();
        super.onPause();
    }

    @Override
    protected void onDestroy() {
        saveNotes();
        if (themeReceiver != null) unregisterReceiver(themeReceiver);
        super.onDestroy();
    }

    private File dbFile() {
        return new File(getFilesDir(), "notes_db.json");
    }

    private void seedWelcomeNotes() {
        Note n1 = new Note();
        n1.id = "note-1";
        n1.title = "Field notes";
        n1.notebook = "Outdoors";
        n1.pinned = true;
        n1.updatedAt = System.currentTimeMillis();
        n1.body = "The first maples are turning along the north trail. The colours are brightest just past the footbridge.\n\n• Charge camera batteries\n• Pack the 35 mm lens\n• Bring the trail map";

        Note n2 = new Note();
        n2.id = "note-2";
        n2.title = "mUI legacy checklist";
        n2.notebook = "Personal";
        n2.pinned = false;
        n2.updatedAt = System.currentTimeMillis() - 60000L;
        n2.body = "• Test mapl music, mapl files, and folderized mapl gallery\n• Try mapl keyboard with Canadian French accents (long-press e, a, c)\n• Connect mapl share + localtalk on the second JP5S";

        notes.add(n1);
        notes.add(n2);
        saveNotes();
    }

    private void loadNotes() {
        notes.clear();
        File f = dbFile();
        if (!f.exists()) return;
        try {
            FileInputStream fis = new FileInputStream(f);
            ByteArrayOutputStream bos = new ByteArrayOutputStream();
            byte[] buf = new byte[4096];
            int n;
            while ((n = fis.read(buf)) != -1) bos.write(buf, 0, n);
            fis.close();
            JSONArray arr = new JSONArray(bos.toString("UTF-8"));
            for (int i = 0; i < arr.length(); i++) {
                JSONObject o = arr.getJSONObject(i);
                Note note = new Note();
                note.id = o.optString("id", "note-" + i);
                note.title = o.optString("title", "Untitled");
                note.body = o.optString("body", "");
                note.notebook = o.optString("notebook", "Personal");
                note.pinned = o.optBoolean("pinned", false);
                note.updatedAt = o.optLong("updatedAt", System.currentTimeMillis());
                notes.add(note);
            }
        } catch (Exception ignored) {}
    }

    private void saveNotes() {
        try {
            JSONArray arr = new JSONArray();
            for (Note n : notes) {
                JSONObject o = new JSONObject();
                o.put("id", n.id);
                o.put("title", n.title);
                o.put("body", n.body);
                o.put("notebook", n.notebook);
                o.put("pinned", n.pinned);
                o.put("updatedAt", n.updatedAt);
                arr.put(o);
            }
            FileOutputStream fos = new FileOutputStream(dbFile());
            fos.write(arr.toString().getBytes("UTF-8"));
            fos.close();
        } catch (Exception ignored) {}
    }

    private void buildUi() {
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setBackgroundColor(style.canvas);

        // Top toolbar
        LinearLayout bar = MaplUiKit.createToolbar(this, style, "notes");
        View sp = new View(this);
        bar.addView(sp, new LinearLayout.LayoutParams(0, 1, 1f));

        Button newBtn = MaplUiKit.createPillButton(this, style, "+ New note", true);
        newBtn.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) { createNewNote(); }
        });
        bar.addView(newBtn);
        root.addView(bar);

        View topRule = new View(this);
        topRule.setBackgroundColor(style.rule);
        root.addView(topRule, new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, MaplUiKit.dp(this, 1)));

        // Split-pane tablet layout: Left notes/notebooks column + Right editor column
        LinearLayout split = new LinearLayout(this);
        split.setOrientation(LinearLayout.HORIZONTAL);

        // LEFT PANE (Search, Notebooks, Notes list)
        LinearLayout left = new LinearLayout(this);
        left.setOrientation(LinearLayout.VERTICAL);
        left.setBackgroundColor(style.panel);
        int lpPad = MaplUiKit.dp(this, 12);
        left.setPadding(lpPad, lpPad, lpPad, lpPad);

        EditText search = MaplUiKit.createInputField(this, style, "Search notes…");
        search.setSingleLine(true);
        search.addTextChangedListener(new TextWatcher() {
            @Override public void beforeTextChanged(CharSequence s, int a, int b, int c) {}
            @Override public void onTextChanged(CharSequence s, int a, int b, int c) {
                searchQuery = s.toString().trim().toLowerCase(Locale.CANADA);
                renderNoteList();
            }
            @Override public void afterTextChanged(Editable s) {}
        });
        left.addView(search);

        android.widget.HorizontalScrollView chipScroll = new android.widget.HorizontalScrollView(this);
        chipScroll.setHorizontalScrollBarEnabled(false);
        notebookChips = new LinearLayout(this);
        notebookChips.setOrientation(LinearLayout.HORIZONTAL);
        notebookChips.setPadding(0, MaplUiKit.dp(this, 8), 0, MaplUiKit.dp(this, 8));
        chipScroll.addView(notebookChips);
        left.addView(chipScroll);
        renderNotebookChips();

        ScrollView listScroll = new ScrollView(this);
        noteListBox = new LinearLayout(this);
        noteListBox.setOrientation(LinearLayout.VERTICAL);
        listScroll.addView(noteListBox);
        left.addView(listScroll, new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, 0, 1f));

        split.addView(left, new LinearLayout.LayoutParams(
                MaplUiKit.dp(this, 250), LinearLayout.LayoutParams.MATCH_PARENT));

        View vRule = new View(this);
        vRule.setBackgroundColor(style.rule);
        split.addView(vRule, new LinearLayout.LayoutParams(
                MaplUiKit.dp(this, 1), LinearLayout.LayoutParams.MATCH_PARENT));

        // RIGHT PANE (Active Note Editor)
        LinearLayout right = new LinearLayout(this);
        right.setOrientation(LinearLayout.VERTICAL);
        right.setBackgroundColor(style.paper);

        // Editor action strip
        LinearLayout actionRow = new LinearLayout(this);
        actionRow.setOrientation(LinearLayout.HORIZONTAL);
        actionRow.setGravity(Gravity.CENTER_VERTICAL);
        int ap = MaplUiKit.dp(this, 10);
        actionRow.setPadding(MaplUiKit.dp(this, 18), ap, MaplUiKit.dp(this, 14), ap);

        folderBtn = MaplUiKit.createPillButton(this, style, "Personal", false);
        folderBtn.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) { pickNotebook(); }
        });
        actionRow.addView(folderBtn);

        View g1 = new View(this);
        actionRow.addView(g1, new LinearLayout.LayoutParams(MaplUiKit.dp(this, 6), 1));

        pinBtn = MaplUiKit.createPillButton(this, style, "Pin", false);
        pinBtn.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) {
                if (activeNote == null) return;
                activeNote.pinned = !activeNote.pinned;
                activeNote.updatedAt = System.currentTimeMillis();
                saveNotes();
                bindActiveNote();
                renderNoteList();
            }
        });
        actionRow.addView(pinBtn);

        View sp2 = new View(this);
        actionRow.addView(sp2, new LinearLayout.LayoutParams(0, 1, 1f));

        Button exportBtn = MaplUiKit.createPillButton(this, style, "Export .md", false);
        exportBtn.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) { exportMarkdown(); }
        });
        actionRow.addView(exportBtn);

        View g2 = new View(this);
        actionRow.addView(g2, new LinearLayout.LayoutParams(MaplUiKit.dp(this, 6), 1));

        Button delBtn = MaplUiKit.createPillButton(this, style, "Delete", false);
        delBtn.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) { confirmDeleteNote(); }
        });
        actionRow.addView(delBtn);
        right.addView(actionRow);

        View midRule = new View(this);
        midRule.setBackgroundColor(style.rule);
        right.addView(midRule, new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, MaplUiKit.dp(this, 1)));

        ScrollView editorScroll = new ScrollView(this);
        LinearLayout col = new LinearLayout(this);
        col.setOrientation(LinearLayout.VERTICAL);
        int ep = MaplUiKit.dp(this, 24);
        col.setPadding(ep, MaplUiKit.dp(this, 16), ep, ep);

        metaLabel = new TextView(this);
        metaLabel.setTypeface(MaplStyle.dmSemiBold());
        metaLabel.setTextSize(TypedValue.COMPLEX_UNIT_SP, 12);
        metaLabel.setTextColor(style.accent);
        col.addView(metaLabel);

        titleInput = new EditText(this);
        titleInput.setHint("Note title");
        titleInput.setHintTextColor(style.muted);
        titleInput.setTextColor(style.ink);
        titleInput.setTypeface(MaplStyle.frauncesSemiBold());
        titleInput.setTextSize(TypedValue.COMPLEX_UNIT_SP, 30);
        titleInput.setBackground(null);
        titleInput.setPadding(0, MaplUiKit.dp(this, 6), 0, MaplUiKit.dp(this, 8));
        titleInput.addTextChangedListener(new TextWatcher() {
            @Override public void beforeTextChanged(CharSequence s, int a, int b, int c) {}
            @Override public void onTextChanged(CharSequence s, int a, int b, int c) {}
            @Override public void afterTextChanged(Editable s) {
                if (loadingNote || activeNote == null) return;
                activeNote.title = s.toString();
                activeNote.updatedAt = System.currentTimeMillis();
                saveNotes();
                renderNoteList();
            }
        });
        col.addView(titleInput);

        bodyInput = new EditText(this);
        bodyInput.setHint("Write your note…");
        bodyInput.setHintTextColor(style.muted);
        bodyInput.setTextColor(style.ink);
        bodyInput.setTypeface(MaplStyle.dmRegular());
        bodyInput.setTextSize(TypedValue.COMPLEX_UNIT_SP, 17);
        bodyInput.setBackground(null);
        bodyInput.setGravity(Gravity.TOP | Gravity.START);
        bodyInput.setMinLines(12);
        bodyInput.addTextChangedListener(new TextWatcher() {
            private String before;
            @Override public void beforeTextChanged(CharSequence s, int a, int b, int c) {
                if (!loadingNote) before = s.toString();
            }
            @Override public void onTextChanged(CharSequence s, int a, int b, int c) {}
            @Override public void afterTextChanged(Editable s) {
                if (loadingNote || activeNote == null) return;
                if (before != null && !before.equals(s.toString())) {
                    undoStack.push(before);
                    redoStack.clear();
                }
                activeNote.body = s.toString();
                activeNote.updatedAt = System.currentTimeMillis();
                saveNotes();
                renderNoteList();
            }
        });
        col.addView(bodyInput);
        editorScroll.addView(col);
        right.addView(editorScroll, new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, 0, 1f));

        // Bottom editor bar (Undo / Redo / Checklist / Share)
        View botRule = new View(this);
        botRule.setBackgroundColor(style.rule);
        right.addView(botRule, new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, MaplUiKit.dp(this, 1)));

        LinearLayout footer = new LinearLayout(this);
        footer.setOrientation(LinearLayout.HORIZONTAL);
        footer.setGravity(Gravity.CENTER_VERTICAL);
        footer.setBackgroundColor(style.panel);
        int fp = MaplUiKit.dp(this, 10);
        footer.setPadding(fp, fp, fp, fp);

        Button undoBtn = MaplUiKit.createPillButton(this, style, "Undo", false);
        undoBtn.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) {
                if (!undoStack.isEmpty()) {
                    loadingNote = true;
                    redoStack.push(bodyInput.getText().toString());
                    String prev = undoStack.pop();
                    bodyInput.setText(prev);
                    bodyInput.setSelection(prev.length());
                    if (activeNote != null) activeNote.body = prev;
                    loadingNote = false;
                    saveNotes();
                }
            }
        });
        footer.addView(undoBtn);

        View fg1 = new View(this);
        footer.addView(fg1, new LinearLayout.LayoutParams(MaplUiKit.dp(this, 6), 1));

        Button redoBtn = MaplUiKit.createPillButton(this, style, "Redo", false);
        redoBtn.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) {
                if (!redoStack.isEmpty()) {
                    loadingNote = true;
                    undoStack.push(bodyInput.getText().toString());
                    String nxt = redoStack.pop();
                    bodyInput.setText(nxt);
                    bodyInput.setSelection(nxt.length());
                    if (activeNote != null) activeNote.body = nxt;
                    loadingNote = false;
                    saveNotes();
                }
            }
        });
        footer.addView(redoBtn);

        View fg2 = new View(this);
        footer.addView(fg2, new LinearLayout.LayoutParams(MaplUiKit.dp(this, 6), 1));

        Button checkBtn = MaplUiKit.createPillButton(this, style, "☐ Task", false);
        checkBtn.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) {
                int pos = Math.max(0, bodyInput.getSelectionStart());
                bodyInput.getText().insert(pos, "\n☐ ");
            }
        });
        footer.addView(checkBtn);

        View fg3 = new View(this);
        footer.addView(fg3, new LinearLayout.LayoutParams(MaplUiKit.dp(this, 6), 1));

        Button shareBtn = MaplUiKit.createPillButton(this, style, "Share", false);
        shareBtn.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) {
                if (activeNote == null) return;
                Intent share = new Intent(Intent.ACTION_SEND);
                share.setType("text/plain");
                share.putExtra(Intent.EXTRA_SUBJECT, activeNote.title);
                share.putExtra(Intent.EXTRA_TEXT, activeNote.title + "\n\n" + activeNote.body);
                startActivity(Intent.createChooser(share, "Share note"));
            }
        });
        footer.addView(shareBtn);

        right.addView(footer);
        split.addView(right, new LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.MATCH_PARENT, 1f));
        root.addView(split, new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, 0, 1f));
        setContentView(root);
    }

    private void renderNotebookChips() {
        notebookChips.removeAllViews();
        for (final String nb : NOTEBOOKS) {
            boolean sel = nb.equals(selectedNotebook);
            TextView tv = new TextView(this);
            tv.setText(nb);
            tv.setTypeface(sel ? MaplStyle.dmSemiBold() : MaplStyle.dmMedium());
            tv.setTextSize(TypedValue.COMPLEX_UNIT_SP, 12);
            tv.setTextColor(sel ? style.surface : style.muted);
            tv.setBackground(MaplUiKit.cardDrawable(this, sel ? style.accent : style.raised, 0, 12));
            tv.setPadding(MaplUiKit.dp(this, 10), MaplUiKit.dp(this, 5), MaplUiKit.dp(this, 10), MaplUiKit.dp(this, 5));
            tv.setOnClickListener(new View.OnClickListener() {
                @Override public void onClick(View v) {
                    selectedNotebook = nb;
                    renderNotebookChips();
                    renderNoteList();
                }
            });
            LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(
                    LinearLayout.LayoutParams.WRAP_CONTENT, LinearLayout.LayoutParams.WRAP_CONTENT);
            lp.rightMargin = MaplUiKit.dp(this, 6);
            notebookChips.addView(tv, lp);
        }
    }

    private void renderNoteList() {
        if (noteListBox == null) return;
        noteListBox.removeAllViews();
        List<Note> sorted = new ArrayList<Note>(notes);
        Collections.sort(sorted, new Comparator<Note>() {
            @Override public int compare(Note a, Note b) {
                if (a.pinned != b.pinned) return a.pinned ? -1 : 1;
                return Long.valueOf(b.updatedAt).compareTo(a.updatedAt);
            }
        });
        SimpleDateFormat sdf = new SimpleDateFormat("MMM d", Locale.CANADA);
        for (final Note n : sorted) {
            if (!"All notes".equals(selectedNotebook) && !selectedNotebook.equals(n.notebook)) continue;
            if (!searchQuery.isEmpty()
                    && !n.title.toLowerCase(Locale.CANADA).contains(searchQuery)
                    && !n.body.toLowerCase(Locale.CANADA).contains(searchQuery)) continue;

            boolean sel = (activeNote != null && activeNote.id.equals(n.id));
            LinearLayout card = new LinearLayout(this);
            card.setOrientation(LinearLayout.VERTICAL);
            card.setBackground(MaplUiKit.cardDrawable(this, sel ? style.selected : style.surface, style.rule, 13));
            int p = MaplUiKit.dp(this, 12);
            card.setPadding(p, p, p, p);
            LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(
                    LinearLayout.LayoutParams.MATCH_PARENT, LinearLayout.LayoutParams.WRAP_CONTENT);
            lp.bottomMargin = MaplUiKit.dp(this, 8);
            card.setLayoutParams(lp);

            TextView t = new TextView(this);
            t.setText((n.pinned ? "★ " : "") + (n.title.trim().isEmpty() ? "Untitled note" : n.title));
            t.setTypeface(MaplStyle.frauncesSemiBold());
            t.setTextSize(TypedValue.COMPLEX_UNIT_SP, 16);
            t.setTextColor(sel ? style.accentText : style.ink);
            t.setSingleLine(true);
            t.setEllipsize(TextUtils.TruncateAt.END);
            card.addView(t);

            TextView preview = new TextView(this);
            preview.setText(n.body.replace("\n", " ").trim());
            preview.setTypeface(MaplStyle.dmRegular());
            preview.setTextSize(TypedValue.COMPLEX_UNIT_SP, 13);
            preview.setTextColor(style.muted);
            preview.setMaxLines(2);
            preview.setEllipsize(TextUtils.TruncateAt.END);
            card.addView(preview);

            TextView meta = new TextView(this);
            meta.setText(n.notebook + "  ·  " + sdf.format(new Date(n.updatedAt)));
            meta.setTypeface(MaplStyle.dmMedium());
            meta.setTextSize(TypedValue.COMPLEX_UNIT_SP, 11);
            meta.setTextColor(style.muted);
            meta.setPadding(0, MaplUiKit.dp(this, 4), 0, 0);
            card.addView(meta);

            card.setOnClickListener(new View.OnClickListener() {
                @Override public void onClick(View v) {
                    activeNote = n;
                    undoStack.clear();
                    redoStack.clear();
                    bindActiveNote();
                    renderNoteList();
                }
            });
            noteListBox.addView(card);
        }
    }

    private void bindActiveNote() {
        if (activeNote == null || titleInput == null) return;
        loadingNote = true;
        titleInput.setText(activeNote.title);
        bodyInput.setText(activeNote.body);
        folderBtn.setText(activeNote.notebook);
        pinBtn.setText(activeNote.pinned ? "Pinned ★" : "Pin");
        String date = new SimpleDateFormat("EEEE, MMMM d · HH:mm", Locale.CANADA)
                .format(new Date(activeNote.updatedAt)).toUpperCase(Locale.CANADA);
        metaLabel.setText(activeNote.notebook.toUpperCase(Locale.CANADA) + "  ·  " + date);
        loadingNote = false;
    }

    private void createNewNote() {
        Note n = new Note();
        n.id = "note-" + System.currentTimeMillis();
        n.title = "";
        n.body = "";
        n.notebook = "All notes".equals(selectedNotebook) ? "Personal" : selectedNotebook;
        n.pinned = false;
        n.updatedAt = System.currentTimeMillis();
        notes.add(0, n);
        activeNote = n;
        undoStack.clear();
        redoStack.clear();
        saveNotes();
        bindActiveNote();
        renderNoteList();
        titleInput.requestFocus();
    }

    private void pickNotebook() {
        if (activeNote == null) return;
        final String[] choices = {"Personal", "Work", "Outdoors", "Ideas"};
        new AlertDialog.Builder(this)
                .setTitle("Move to notebook")
                .setItems(choices, new DialogInterface.OnClickListener() {
                    @Override public void onClick(DialogInterface d, int which) {
                        activeNote.notebook = choices[which];
                        saveNotes();
                        bindActiveNote();
                        renderNoteList();
                    }
                }).show();
    }

    private void confirmDeleteNote() {
        if (activeNote == null) return;
        new AlertDialog.Builder(this)
                .setTitle("Delete note?")
                .setMessage("Remove \"" + (activeNote.title.isEmpty() ? "Untitled note" : activeNote.title) + "\"?")
                .setPositiveButton("Delete", new DialogInterface.OnClickListener() {
                    @Override public void onClick(DialogInterface d, int w) {
                        notes.remove(activeNote);
                        if (notes.isEmpty()) createNewNote();
                        else activeNote = notes.get(0);
                        saveNotes();
                        bindActiveNote();
                        renderNoteList();
                    }
                })
                .setNegativeButton("Cancel", null)
                .show();
    }

    private void exportMarkdown() {
        if (activeNote == null) return;
        try {
            File dir = new File(Environment.getExternalStorageDirectory(), "Documents/mapl-notes");
            dir.mkdirs();
            String safe = activeNote.title.replaceAll("[^a-zA-Z0-9_-]", "_");
            if (safe.isEmpty()) safe = activeNote.id;
            File out = new File(dir, safe + ".md");
            FileOutputStream fos = new FileOutputStream(out);
            fos.write(("# " + activeNote.title + "\n\n" + activeNote.body).getBytes("UTF-8"));
            fos.close();
            Toast.makeText(this, "Exported to " + out.getAbsolutePath(), Toast.LENGTH_LONG).show();
        } catch (Exception e) {
            Toast.makeText(this, "Export failed", Toast.LENGTH_SHORT).show();
        }
    }
}

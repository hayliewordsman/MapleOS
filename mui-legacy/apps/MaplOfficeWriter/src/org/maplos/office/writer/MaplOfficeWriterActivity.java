package org.maplos.office.writer;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.Intent;
import android.graphics.Typeface;
import android.net.Uri;
import android.os.Bundle;
import android.os.Environment;
import android.text.Editable;
import android.text.Html;
import android.text.Layout;
import android.text.Spannable;
import android.text.SpannableStringBuilder;
import android.text.Spanned;
import android.text.TextWatcher;
import android.text.style.AlignmentSpan;
import android.text.style.RelativeSizeSpan;
import android.text.style.StyleSpan;
import android.text.style.UnderlineSpan;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.widget.Button;
import android.widget.EditText;
import android.widget.HorizontalScrollView;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import android.widget.Toast;

import org.maplos.mui.ui.MaplStyle;
import org.maplos.mui.ui.MaplUiKit;
import org.xmlpull.v1.XmlPullParser;
import org.xmlpull.v1.XmlPullParserFactory;

import java.io.BufferedInputStream;
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.io.StringReader;
import java.text.SimpleDateFormat;
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Comparator;
import java.util.Date;
import java.util.Deque;
import java.util.List;
import java.util.Locale;
import java.util.zip.CRC32;
import java.util.zip.ZipEntry;
import java.util.zip.ZipInputStream;
import java.util.zip.ZipOutputStream;

/**
 * mapl office writer legacy — Low-RAM mobile word processor for Android 4.2.2 (API 17).
 * Supports real OpenDocument Text (.odt) read/write, rich text formatting (Bold, Italic,
 * Underline, Headings, Lists, Alignment), Undo/Redo, Find & Replace, and HTML/TXT export.
 */
public class MaplOfficeWriterActivity extends Activity {
    private MaplStyle style;
    private File docsDir;
    private File currentFile;
    private boolean dirty = false;
    private boolean suppressUndo = false;
    private boolean sidebarVisible = true;
    private boolean findBarVisible = false;

    private LinearLayout sidebar;
    private LinearLayout docListBox;
    private LinearLayout findBar;
    private EditText titleInput;
    private EditText bodyEditor;
    private EditText findInput;
    private EditText replaceInput;
    private TextView statusBar;
    private TextView docCountLabel;

    private final Deque<String> undoStack = new ArrayDeque<String>();
    private final Deque<String> redoStack = new ArrayDeque<String>();
    private String lastHtmlSnapshot = "";

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        style = MaplStyle.of(this);
        docsDir = resolveDocsDir();
        ensureStarterDocument();
        buildUi();

        Intent intent = getIntent();
        if (intent != null && intent.getData() != null) {
            openUri(intent.getData());
        } else {
            List<File> files = listDocs();
            if (!files.isEmpty()) {
                openDocument(files.get(0));
            } else {
                createNewDocument("Untitled document");
            }
        }
        refreshSidebar();
    }

    @Override
    protected void onPause() {
        super.onPause();
        if (dirty && currentFile != null) {
            saveCurrentDocument(false);
        }
    }

    private File resolveDocsDir() {
        File ext = Environment.getExternalStorageDirectory();
        if (ext != null && Environment.MEDIA_MOUNTED.equals(Environment.getExternalStorageState())) {
            File dir = new File(ext, "Documents/mapl-office/Writer");
            if (dir.exists() || dir.mkdirs()) return dir;
        }
        File fallback = new File(getFilesDir(), "writer");
        fallback.mkdirs();
        return fallback;
    }

    private void ensureStarterDocument() {
        if (!listDocs().isEmpty()) return;
        File welcome = new File(docsDir, "Welcome to Writer.odt");
        SpannableStringBuilder sb = new SpannableStringBuilder();
        appendStyled(sb, "Welcome to mapl office writer legacy\n", true, false, false, 1.45f);
        sb.append("\n");
        appendStyled(sb, "A fast, low-memory OpenDocument word processor designed for mUI legacy tablets.\n\n", false, false, false, 1.0f);
        appendStyled(sb, "What you can do\n", true, false, false, 1.22f);
        sb.append("• Format text with ");
        appendStyled(sb, "bold", true, false, false, 1.0f);
        sb.append(", ");
        appendStyled(sb, "italic", false, true, false, 1.0f);
        sb.append(", ");
        appendStyled(sb, "underline", false, false, true, 1.0f);
        sb.append(", headings, lists, and alignment.\n");
        sb.append("• Save real OpenDocument Text (.odt) files compatible with desktop mapl office & LibreOffice.\n");
        sb.append("• Use Find & Replace, Undo/Redo, and export to .html or .txt.\n");
        try {
            writeOdt(welcome, sb);
        } catch (Exception ignored) {}
    }

    private void appendStyled(SpannableStringBuilder sb, String text, boolean bold, boolean italic, boolean underline, float scale) {
        int s = sb.length();
        sb.append(text);
        int e = sb.length();
        if (bold && italic) sb.setSpan(new StyleSpan(Typeface.BOLD_ITALIC), s, e, Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
        else if (bold) sb.setSpan(new StyleSpan(Typeface.BOLD), s, e, Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
        else if (italic) sb.setSpan(new StyleSpan(Typeface.ITALIC), s, e, Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
        if (underline) sb.setSpan(new UnderlineSpan(), s, e, Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
        if (scale != 1.0f) sb.setSpan(new RelativeSizeSpan(scale), s, e, Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
    }

    private void buildUi() {
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setBackgroundColor(style.canvas);

        // Top header bar
        LinearLayout top = MaplUiKit.createToolbar(this, style, "office writer legacy");
        View spacer = new View(this);
        top.addView(spacer, new LinearLayout.LayoutParams(0, 1, 1f));

        addTopBtn(top, "Docs", false, new View.OnClickListener() {
            @Override public void onClick(View v) { toggleSidebar(); }
        });
        addTopBtn(top, "+ New", false, new View.OnClickListener() {
            @Override public void onClick(View v) { promptNewDocument(); }
        });
        addTopBtn(top, "Find", false, new View.OnClickListener() {
            @Override public void onClick(View v) { toggleFindBar(); }
        });
        addTopBtn(top, "Export", false, new View.OnClickListener() {
            @Override public void onClick(View v) { showExportMenu(); }
        });
        addTopBtn(top, "Save", true, new View.OnClickListener() {
            @Override public void onClick(View v) { saveCurrentDocument(true); }
        });
        root.addView(top);
        root.addView(makeRule(true));

        // Formatting ribbon (scrollable horizontal strip — matches mapl office compact toolbar)
        HorizontalScrollView fmtScroll = new HorizontalScrollView(this);
        fmtScroll.setHorizontalScrollBarEnabled(false);
        fmtScroll.setBackgroundColor(style.panel);
        LinearLayout fmtBar = new LinearLayout(this);
        fmtBar.setOrientation(LinearLayout.HORIZONTAL);
        fmtBar.setGravity(Gravity.CENTER_VERTICAL);
        int fp = MaplUiKit.dp(this, 8);
        fmtBar.setPadding(fp, MaplUiKit.dp(this, 6), fp, MaplUiKit.dp(this, 6));

        addFmtBtn(fmtBar, "Undo", new View.OnClickListener() { @Override public void onClick(View v) { performUndo(); } });
        addFmtBtn(fmtBar, "Redo", new View.OnClickListener() { @Override public void onClick(View v) { performRedo(); } });
        addFmtDivider(fmtBar);
        addFmtBtn(fmtBar, "B", new View.OnClickListener() { @Override public void onClick(View v) { toggleStyleSpan(Typeface.BOLD); } });
        addFmtBtn(fmtBar, "I", new View.OnClickListener() { @Override public void onClick(View v) { toggleStyleSpan(Typeface.ITALIC); } });
        addFmtBtn(fmtBar, "U", new View.OnClickListener() { @Override public void onClick(View v) { toggleUnderlineSpan(); } });
        addFmtDivider(fmtBar);
        addFmtBtn(fmtBar, "H1", new View.OnClickListener() { @Override public void onClick(View v) { applyHeading(1.45f); } });
        addFmtBtn(fmtBar, "H2", new View.OnClickListener() { @Override public void onClick(View v) { applyHeading(1.22f); } });
        addFmtBtn(fmtBar, "Body", new View.OnClickListener() { @Override public void onClick(View v) { clearLineHeading(); } });
        addFmtDivider(fmtBar);
        addFmtBtn(fmtBar, "• List", new View.OnClickListener() { @Override public void onClick(View v) { prefixCurrentLine("• "); } });
        addFmtBtn(fmtBar, "1. List", new View.OnClickListener() { @Override public void onClick(View v) { prefixCurrentLine("1. "); } });
        addFmtBtn(fmtBar, "❝ Quote", new View.OnClickListener() { @Override public void onClick(View v) { prefixCurrentLine("│ "); } });
        addFmtDivider(fmtBar);
        addFmtBtn(fmtBar, "Align L", new View.OnClickListener() { @Override public void onClick(View v) { applyAlignment(Layout.Alignment.ALIGN_NORMAL); } });
        addFmtBtn(fmtBar, "Centre", new View.OnClickListener() { @Override public void onClick(View v) { applyAlignment(Layout.Alignment.ALIGN_CENTER); } });
        addFmtBtn(fmtBar, "Align R", new View.OnClickListener() { @Override public void onClick(View v) { applyAlignment(Layout.Alignment.ALIGN_OPPOSITE); } });

        fmtScroll.addView(fmtBar);
        root.addView(fmtScroll);
        root.addView(makeRule(true));

        // Optional Find & Replace bar
        findBar = new LinearLayout(this);
        findBar.setOrientation(LinearLayout.HORIZONTAL);
        findBar.setGravity(Gravity.CENTER_VERTICAL);
        findBar.setBackgroundColor(style.raised);
        findBar.setPadding(fp, MaplUiKit.dp(this, 6), fp, MaplUiKit.dp(this, 6));
        findBar.setVisibility(View.GONE);

        findInput = MaplUiKit.createInputField(this, style, "Find…");
        findInput.setSingleLine(true);
        LinearLayout.LayoutParams flp = new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f);
        flp.rightMargin = MaplUiKit.dp(this, 6);
        findBar.addView(findInput, flp);

        replaceInput = MaplUiKit.createInputField(this, style, "Replace with…");
        replaceInput.setSingleLine(true);
        LinearLayout.LayoutParams rlp = new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f);
        rlp.rightMargin = MaplUiKit.dp(this, 6);
        findBar.addView(replaceInput, rlp);

        addFmtBtn(findBar, "Next", new View.OnClickListener() { @Override public void onClick(View v) { findNext(); } });
        addFmtBtn(findBar, "Replace", new View.OnClickListener() { @Override public void onClick(View v) { replaceSelection(); } });
        addFmtBtn(findBar, "All", new View.OnClickListener() { @Override public void onClick(View v) { replaceAll(); } });
        addFmtBtn(findBar, "✕", new View.OnClickListener() { @Override public void onClick(View v) { toggleFindBar(); } });
        root.addView(findBar);

        // Main workspace: Document sidebar + Paper sheet editor
        LinearLayout bodyRow = new LinearLayout(this);
        bodyRow.setOrientation(LinearLayout.HORIZONTAL);

        sidebar = new LinearLayout(this);
        sidebar.setOrientation(LinearLayout.VERTICAL);
        sidebar.setBackgroundColor(style.panel);
        int sideW = MaplUiKit.dp(this, 220);

        LinearLayout sideHdr = new LinearLayout(this);
        sideHdr.setOrientation(LinearLayout.HORIZONTAL);
        sideHdr.setGravity(Gravity.CENTER_VERTICAL);
        sideHdr.setPadding(MaplUiKit.dp(this, 12), MaplUiKit.dp(this, 10), MaplUiKit.dp(this, 12), MaplUiKit.dp(this, 8));
        docCountLabel = new TextView(this);
        docCountLabel.setText("Documents");
        docCountLabel.setTypeface(MaplStyle.dmSemiBold());
        docCountLabel.setTextColor(style.muted);
        docCountLabel.setTextSize(TypedValue.COMPLEX_UNIT_SP, 12);
        sideHdr.addView(docCountLabel);
        sidebar.addView(sideHdr);

        ScrollView sideScroll = new ScrollView(this);
        docListBox = new LinearLayout(this);
        docListBox.setOrientation(LinearLayout.VERTICAL);
        docListBox.setPadding(MaplUiKit.dp(this, 8), 0, MaplUiKit.dp(this, 8), MaplUiKit.dp(this, 12));
        sideScroll.addView(docListBox);
        sidebar.addView(sideScroll, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, 0, 1f));

        // Hide sidebar automatically on narrow portrait screens so the page stays roomy
        boolean wide = getResources().getDisplayMetrics().widthPixels >= MaplUiKit.dp(this, 700);
        sidebarVisible = wide;
        sidebar.setVisibility(sidebarVisible ? View.VISIBLE : View.GONE);
        bodyRow.addView(sidebar, new LinearLayout.LayoutParams(sideW, ViewGroup.LayoutParams.MATCH_PARENT));

        View vRule = makeRule(false);
        vRule.setTag("vrule");
        vRule.setVisibility(sidebarVisible ? View.VISIBLE : View.GONE);
        bodyRow.addView(vRule);

        // Paper page canvas
        ScrollView pageScroll = new ScrollView(this);
        pageScroll.setFillViewport(true);
        pageScroll.setBackgroundColor(style.canvas);

        LinearLayout pageWrap = new LinearLayout(this);
        pageWrap.setOrientation(LinearLayout.VERTICAL);
        int outerPad = MaplUiKit.dp(this, 16);
        pageWrap.setPadding(outerPad, outerPad, outerPad, outerPad);

        LinearLayout paperCard = new LinearLayout(this);
        paperCard.setOrientation(LinearLayout.VERTICAL);
        paperCard.setBackground(MaplUiKit.cardDrawable(this, style.paper, style.rule, 14));
        int innerPad = MaplUiKit.dp(this, 22);
        paperCard.setPadding(innerPad, MaplUiKit.dp(this, 18), innerPad, MaplUiKit.dp(this, 24));

        titleInput = new EditText(this);
        titleInput.setHint("Document title");
        titleInput.setHintTextColor(style.muted);
        titleInput.setTextColor(style.ink);
        titleInput.setTypeface(MaplStyle.frauncesSemiBold());
        titleInput.setTextSize(TypedValue.COMPLEX_UNIT_SP, 22);
        titleInput.setBackgroundColor(0x00000000);
        titleInput.setSingleLine(true);
        titleInput.setPadding(0, 0, 0, MaplUiKit.dp(this, 8));
        paperCard.addView(titleInput, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));
        paperCard.addView(makeRule(true));

        bodyEditor = new EditText(this);
        bodyEditor.setHint("Start writing your document…");
        bodyEditor.setHintTextColor(style.muted);
        bodyEditor.setTextColor(style.ink);
        bodyEditor.setTypeface(MaplStyle.dmRegular());
        bodyEditor.setTextSize(TypedValue.COMPLEX_UNIT_SP, 16);
        bodyEditor.setLineSpacing(MaplUiKit.dp(this, 4), 1.18f);
        bodyEditor.setGravity(Gravity.TOP | Gravity.LEFT);
        bodyEditor.setBackgroundColor(0x00000000);
        bodyEditor.setPadding(0, MaplUiKit.dp(this, 14), 0, MaplUiKit.dp(this, 48));
        bodyEditor.setMinLines(14);
        bodyEditor.addTextChangedListener(new TextWatcher() {
            @Override public void beforeTextChanged(CharSequence s, int start, int count, int after) {}
            @Override public void onTextChanged(CharSequence s, int start, int before, int count) {}
            @Override public void afterTextChanged(Editable s) {
                dirty = true;
                updateStatusBar();
                if (!suppressUndo) {
                    String snap = Html.toHtml(s);
                    if (!snap.equals(lastHtmlSnapshot)) {
                        if (!lastHtmlSnapshot.isEmpty()) {
                            undoStack.push(lastHtmlSnapshot);
                            while (undoStack.size() > 30) undoStack.removeLast();
                            redoStack.clear();
                        }
                        lastHtmlSnapshot = snap;
                    }
                }
            }
        });
        paperCard.addView(bodyEditor, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT, 1f));

        pageWrap.addView(paperCard, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT, 1f));
        pageScroll.addView(pageWrap);
        bodyRow.addView(pageScroll, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.MATCH_PARENT, 1f));

        root.addView(bodyRow, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, 0, 1f));
        root.addView(makeRule(true));

        // Status footer bar
        statusBar = new TextView(this);
        statusBar.setBackgroundColor(style.panel);
        statusBar.setTypeface(MaplStyle.dmRegular());
        statusBar.setTextColor(style.muted);
        statusBar.setTextSize(TypedValue.COMPLEX_UNIT_SP, 12);
        statusBar.setPadding(MaplUiKit.dp(this, 14), MaplUiKit.dp(this, 7), MaplUiKit.dp(this, 14), MaplUiKit.dp(this, 7));
        root.addView(statusBar);

        setContentView(root);
    }

    private View makeRule(boolean horizontal) {
        View r = new View(this);
        r.setBackgroundColor(style.rule);
        r.setLayoutParams(horizontal
                ? new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, Math.max(1, MaplUiKit.dp(this, 1)))
                : new LinearLayout.LayoutParams(Math.max(1, MaplUiKit.dp(this, 1)), ViewGroup.LayoutParams.MATCH_PARENT));
        return r;
    }

    private void addTopBtn(LinearLayout bar, String label, boolean primary, View.OnClickListener l) {
        Button b = MaplUiKit.createPillButton(this, style, label, primary);
        b.setTextSize(TypedValue.COMPLEX_UNIT_SP, 13);
        b.setPadding(MaplUiKit.dp(this, 12), MaplUiKit.dp(this, 6), MaplUiKit.dp(this, 12), MaplUiKit.dp(this, 6));
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        lp.leftMargin = MaplUiKit.dp(this, 6);
        b.setOnClickListener(l);
        bar.addView(b, lp);
    }

    private void addFmtBtn(LinearLayout bar, String label, View.OnClickListener l) {
        Button b = new Button(this);
        b.setText(label);
        b.setAllCaps(false);
        b.setTypeface(label.equals("B") ? MaplStyle.dmSemiBold() : MaplStyle.dmMedium());
        b.setTextSize(TypedValue.COMPLEX_UNIT_SP, 13);
        b.setTextColor(style.ink);
        b.setBackground(MaplUiKit.cardDrawable(this, style.raised, style.rule, 8));
        b.setPadding(MaplUiKit.dp(this, 11), MaplUiKit.dp(this, 5), MaplUiKit.dp(this, 11), MaplUiKit.dp(this, 5));
        b.setMinimumWidth(0);
        b.setMinWidth(MaplUiKit.dp(this, 36));
        b.setMinHeight(MaplUiKit.dp(this, 32));
        b.setOnClickListener(l);
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        lp.rightMargin = MaplUiKit.dp(this, 6);
        bar.addView(b, lp);
    }

    private void addFmtDivider(LinearLayout bar) {
        View d = new View(this);
        d.setBackgroundColor(style.rule);
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(MaplUiKit.dp(this, 1), MaplUiKit.dp(this, 22));
        lp.rightMargin = MaplUiKit.dp(this, 6);
        bar.addView(d, lp);
    }

    private void toggleSidebar() {
        sidebarVisible = !sidebarVisible;
        sidebar.setVisibility(sidebarVisible ? View.VISIBLE : View.GONE);
        View parent = (View) sidebar.getParent();
        View vr = parent.findViewWithTag("vrule");
        if (vr != null) vr.setVisibility(sidebarVisible ? View.VISIBLE : View.GONE);
        if (sidebarVisible) refreshSidebar();
    }

    private void toggleFindBar() {
        findBarVisible = !findBarVisible;
        findBar.setVisibility(findBarVisible ? View.VISIBLE : View.GONE);
        if (findBarVisible) findInput.requestFocus();
    }

    private List<File> listDocs() {
        File[] arr = docsDir.listFiles();
        List<File> out = new ArrayList<File>();
        if (arr != null) {
            for (File f : arr) {
                if (f.isFile()) {
                    String n = f.getName().toLowerCase(Locale.US);
                    if (n.endsWith(".odt") || n.endsWith(".txt") || n.endsWith(".md") || n.endsWith(".html")) {
                        out.add(f);
                    }
                }
            }
            Arrays.sort(arr, new Comparator<File>() {
                @Override public int compare(File a, File b) {
                    long la = a.lastModified(), lb = b.lastModified();
                    return lb > la ? 1 : (lb < la ? -1 : 0);
                }
            });
            out.clear();
            for (File f : arr) {
                if (f.isFile()) {
                    String n = f.getName().toLowerCase(Locale.US);
                    if (n.endsWith(".odt") || n.endsWith(".txt") || n.endsWith(".md") || n.endsWith(".html")) {
                        out.add(f);
                    }
                }
            }
        }
        return out;
    }

    private void refreshSidebar() {
        docListBox.removeAllViews();
        List<File> files = listDocs();
        docCountLabel.setText("Documents (" + files.size() + ")");
        SimpleDateFormat df = new SimpleDateFormat("MMM d", Locale.CANADA);
        for (final File f : files) {
            boolean active = currentFile != null && f.getAbsolutePath().equals(currentFile.getAbsolutePath());
            LinearLayout card = new LinearLayout(this);
            card.setOrientation(LinearLayout.VERTICAL);
            card.setBackground(MaplUiKit.cardDrawable(this, active ? style.selected : style.surface, style.rule, 10));
            int p = MaplUiKit.dp(this, 10);
            card.setPadding(p, MaplUiKit.dp(this, 8), p, MaplUiKit.dp(this, 8));

            TextView nameTv = new TextView(this);
            nameTv.setText(stripExt(f.getName()));
            nameTv.setTypeface(active ? MaplStyle.dmSemiBold() : MaplStyle.dmMedium());
            nameTv.setTextColor(active ? style.accentText : style.ink);
            nameTv.setTextSize(TypedValue.COMPLEX_UNIT_SP, 14);
            nameTv.setSingleLine(true);
            card.addView(nameTv);

            TextView meta = new TextView(this);
            String ext = f.getName().contains(".") ? f.getName().substring(f.getName().lastIndexOf('.') + 1).toUpperCase(Locale.US) : "DOC";
            meta.setText(ext + " · " + df.format(new Date(f.lastModified())) + " · " + Math.max(1, f.length() / 1024) + " KB");
            meta.setTypeface(MaplStyle.dmRegular());
            meta.setTextColor(style.muted);
            meta.setTextSize(TypedValue.COMPLEX_UNIT_SP, 11);
            card.addView(meta);

            card.setOnClickListener(new View.OnClickListener() {
                @Override public void onClick(View v) {
                    if (dirty && currentFile != null) saveCurrentDocument(false);
                    openDocument(f);
                }
            });
            card.setOnLongClickListener(new View.OnLongClickListener() {
                @Override public boolean onLongClick(View v) {
                    confirmDelete(f);
                    return true;
                }
            });
            LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
            lp.bottomMargin = MaplUiKit.dp(this, 6);
            docListBox.addView(card, lp);
        }
    }

    private void confirmDelete(final File f) {
        new AlertDialog.Builder(this)
                .setTitle("Delete document?")
                .setMessage("Remove \"" + f.getName() + "\" from Writer?")
                .setPositiveButton("Delete", new android.content.DialogInterface.OnClickListener() {
                    @Override public void onClick(android.content.DialogInterface d, int w) {
                        boolean wasCurrent = currentFile != null && f.getAbsolutePath().equals(currentFile.getAbsolutePath());
                        f.delete();
                        if (wasCurrent) {
                            List<File> rem = listDocs();
                            if (!rem.isEmpty()) openDocument(rem.get(0));
                            else createNewDocument("Untitled document");
                        }
                        refreshSidebar();
                    }
                })
                .setNegativeButton("Cancel", null)
                .show();
    }

    private void promptNewDocument() {
        final EditText input = MaplUiKit.createInputField(this, style, "Document name");
        input.setSingleLine(true);
        new AlertDialog.Builder(this)
                .setTitle("New Writer document (.odt)")
                .setView(input)
                .setPositiveButton("Create", new android.content.DialogInterface.OnClickListener() {
                    @Override public void onClick(android.content.DialogInterface d, int w) {
                        if (dirty && currentFile != null) saveCurrentDocument(false);
                        String name = input.getText().toString().trim();
                        if (name.isEmpty()) name = "Untitled " + (listDocs().size() + 1);
                        createNewDocument(name);
                    }
                })
                .setNegativeButton("Cancel", null)
                .show();
    }

    private void createNewDocument(String title) {
        String safe = title.replaceAll("[^a-zA-Z0-9 _.-]", "").trim();
        if (safe.isEmpty()) safe = "Untitled";
        currentFile = new File(docsDir, safe + ".odt");
        suppressUndo = true;
        titleInput.setText(title);
        bodyEditor.setText("");
        undoStack.clear();
        redoStack.clear();
        lastHtmlSnapshot = "";
        suppressUndo = false;
        saveCurrentDocument(false);
        refreshSidebar();
        updateStatusBar();
    }

    private void openUri(Uri uri) {
        try {
            if ("file".equals(uri.getScheme()) && uri.getPath() != null) {
                openDocument(new File(uri.getPath()));
                return;
            }
            InputStream is = getContentResolver().openInputStream(uri);
            if (is != null) {
                byte[] bytes = readAll(is);
                is.close();
                String text = new String(bytes, "UTF-8");
                suppressUndo = true;
                titleInput.setText(uri.getLastPathSegment() != null ? stripExt(uri.getLastPathSegment()) : "Imported document");
                bodyEditor.setText(text);
                currentFile = new File(docsDir, "Imported " + System.currentTimeMillis() + ".odt");
                suppressUndo = false;
                dirty = true;
                updateStatusBar();
            }
        } catch (Exception e) {
            Toast.makeText(this, "Could not open file: " + e.getMessage(), Toast.LENGTH_SHORT).show();
        }
    }

    private void openDocument(File f) {
        currentFile = f;
        suppressUndo = true;
        titleInput.setText(stripExt(f.getName()));
        try {
            String n = f.getName().toLowerCase(Locale.US);
            if (n.endsWith(".odt")) {
                bodyEditor.setText(readOdt(f));
            } else if (n.endsWith(".html")) {
                String raw = new String(readAll(new FileInputStream(f)), "UTF-8");
                bodyEditor.setText(Html.fromHtml(raw));
            } else {
                String raw = new String(readAll(new FileInputStream(f)), "UTF-8");
                bodyEditor.setText(raw);
            }
        } catch (Exception e) {
            bodyEditor.setText("");
            Toast.makeText(this, "Read error: " + e.getMessage(), Toast.LENGTH_SHORT).show();
        }
        undoStack.clear();
        redoStack.clear();
        lastHtmlSnapshot = Html.toHtml(bodyEditor.getText());
        dirty = false;
        suppressUndo = false;
        refreshSidebar();
        updateStatusBar();
    }

    private void saveCurrentDocument(boolean showToast) {
        String desired = titleInput.getText().toString().trim();
        if (desired.isEmpty()) desired = "Untitled";
        String safe = desired.replaceAll("[^a-zA-Z0-9 _.-]", "").trim();
        if (safe.isEmpty()) safe = "Untitled";
        if (currentFile == null) {
            currentFile = new File(docsDir, safe + ".odt");
        } else if (currentFile.getParentFile() != null && currentFile.getParentFile().equals(docsDir)) {
            String ext = currentFile.getName().contains(".") ? currentFile.getName().substring(currentFile.getName().lastIndexOf('.')) : ".odt";
            File renamed = new File(docsDir, safe + ext);
            if (!renamed.equals(currentFile) && !renamed.exists()) {
                currentFile.renameTo(renamed);
                currentFile = renamed;
            }
        }
        try {
            String n = currentFile.getName().toLowerCase(Locale.US);
            if (n.endsWith(".odt")) {
                writeOdt(currentFile, bodyEditor.getText());
            } else if (n.endsWith(".html")) {
                writeBytes(currentFile, Html.toHtml(bodyEditor.getText()).getBytes("UTF-8"));
            } else {
                writeBytes(currentFile, bodyEditor.getText().toString().getBytes("UTF-8"));
            }
            dirty = false;
            refreshSidebar();
            updateStatusBar();
            if (showToast) Toast.makeText(this, "Saved " + currentFile.getName(), Toast.LENGTH_SHORT).show();
        } catch (Exception e) {
            Toast.makeText(this, "Save failed: " + e.getMessage(), Toast.LENGTH_SHORT).show();
        }
    }

    // ---- Rich text formatting actions ----

    private void toggleStyleSpan(int styleFlag) {
        int s = Math.min(bodyEditor.getSelectionStart(), bodyEditor.getSelectionEnd());
        int e = Math.max(bodyEditor.getSelectionStart(), bodyEditor.getSelectionEnd());
        if (s == e) {
            Toast.makeText(this, "Select text first to toggle formatting", Toast.LENGTH_SHORT).show();
            return;
        }
        Editable ed = bodyEditor.getText();
        StyleSpan[] spans = ed.getSpans(s, e, StyleSpan.class);
        boolean found = false;
        for (StyleSpan sp : spans) {
            if (sp.getStyle() == styleFlag) {
                ed.removeSpan(sp);
                found = true;
            }
        }
        if (!found) ed.setSpan(new StyleSpan(styleFlag), s, e, Spannable.SPAN_EXCLUSIVE_EXCLUSIVE);
        dirty = true;
    }

    private void toggleUnderlineSpan() {
        int s = Math.min(bodyEditor.getSelectionStart(), bodyEditor.getSelectionEnd());
        int e = Math.max(bodyEditor.getSelectionStart(), bodyEditor.getSelectionEnd());
        if (s == e) {
            Toast.makeText(this, "Select text first to underline", Toast.LENGTH_SHORT).show();
            return;
        }
        Editable ed = bodyEditor.getText();
        UnderlineSpan[] spans = ed.getSpans(s, e, UnderlineSpan.class);
        if (spans.length > 0) {
            for (UnderlineSpan sp : spans) ed.removeSpan(sp);
        } else {
            ed.setSpan(new UnderlineSpan(), s, e, Spannable.SPAN_EXCLUSIVE_EXCLUSIVE);
        }
        dirty = true;
    }

    private int[] currentLineBounds() {
        Editable ed = bodyEditor.getText();
        int pos = Math.max(0, bodyEditor.getSelectionStart());
        String str = ed.toString();
        int ls = str.lastIndexOf('\n', Math.max(0, pos - 1));
        ls = (ls < 0) ? 0 : ls + 1;
        int le = str.indexOf('\n', pos);
        if (le < 0) le = str.length();
        return new int[] { ls, le };
    }

    private void applyHeading(float scale) {
        int[] b = currentLineBounds();
        if (b[0] == b[1]) return;
        Editable ed = bodyEditor.getText();
        for (RelativeSizeSpan sp : ed.getSpans(b[0], b[1], RelativeSizeSpan.class)) ed.removeSpan(sp);
        ed.setSpan(new RelativeSizeSpan(scale), b[0], b[1], Spannable.SPAN_EXCLUSIVE_EXCLUSIVE);
        ed.setSpan(new StyleSpan(Typeface.BOLD), b[0], b[1], Spannable.SPAN_EXCLUSIVE_EXCLUSIVE);
        dirty = true;
    }

    private void clearLineHeading() {
        int[] b = currentLineBounds();
        if (b[0] == b[1]) return;
        Editable ed = bodyEditor.getText();
        for (RelativeSizeSpan sp : ed.getSpans(b[0], b[1], RelativeSizeSpan.class)) ed.removeSpan(sp);
        for (StyleSpan sp : ed.getSpans(b[0], b[1], StyleSpan.class)) ed.removeSpan(sp);
        dirty = true;
    }

    private void prefixCurrentLine(String prefix) {
        int[] b = currentLineBounds();
        bodyEditor.getText().insert(b[0], prefix);
    }

    private void applyAlignment(Layout.Alignment align) {
        int[] b = currentLineBounds();
        if (b[0] == b[1]) return;
        Editable ed = bodyEditor.getText();
        for (AlignmentSpan.Standard sp : ed.getSpans(b[0], b[1], AlignmentSpan.Standard.class)) ed.removeSpan(sp);
        ed.setSpan(new AlignmentSpan.Standard(align), b[0], b[1], Spannable.SPAN_EXCLUSIVE_EXCLUSIVE);
        dirty = true;
    }

    private void performUndo() {
        if (undoStack.isEmpty()) {
            Toast.makeText(this, "Nothing to undo", Toast.LENGTH_SHORT).show();
            return;
        }
        suppressUndo = true;
        redoStack.push(Html.toHtml(bodyEditor.getText()));
        String prev = undoStack.pop();
        lastHtmlSnapshot = prev;
        bodyEditor.setText(trimTrailingNewlines(Html.fromHtml(prev)));
        bodyEditor.setSelection(bodyEditor.length());
        suppressUndo = false;
        updateStatusBar();
    }

    private void performRedo() {
        if (redoStack.isEmpty()) {
            Toast.makeText(this, "Nothing to redo", Toast.LENGTH_SHORT).show();
            return;
        }
        suppressUndo = true;
        undoStack.push(Html.toHtml(bodyEditor.getText()));
        String next = redoStack.pop();
        lastHtmlSnapshot = next;
        bodyEditor.setText(trimTrailingNewlines(Html.fromHtml(next)));
        bodyEditor.setSelection(bodyEditor.length());
        suppressUndo = false;
        updateStatusBar();
    }

    private CharSequence trimTrailingNewlines(Spanned sp) {
        SpannableStringBuilder sb = new SpannableStringBuilder(sp);
        while (sb.length() > 0 && sb.charAt(sb.length() - 1) == '\n') {
            sb.delete(sb.length() - 1, sb.length());
        }
        return sb;
    }

    // ---- Find & Replace ----

    private void findNext() {
        String q = findInput.getText().toString();
        if (q.isEmpty()) return;
        String full = bodyEditor.getText().toString().toLowerCase(Locale.US);
        String ql = q.toLowerCase(Locale.US);
        int from = Math.max(bodyEditor.getSelectionEnd(), 0);
        int idx = full.indexOf(ql, from);
        if (idx < 0) idx = full.indexOf(ql, 0);
        if (idx >= 0) {
            bodyEditor.requestFocus();
            bodyEditor.setSelection(idx, idx + q.length());
        } else {
            Toast.makeText(this, "No match for \"" + q + "\"", Toast.LENGTH_SHORT).show();
        }
    }

    private void replaceSelection() {
        String q = findInput.getText().toString();
        String rep = replaceInput.getText().toString();
        if (q.isEmpty()) return;
        int s = Math.min(bodyEditor.getSelectionStart(), bodyEditor.getSelectionEnd());
        int e = Math.max(bodyEditor.getSelectionStart(), bodyEditor.getSelectionEnd());
        if (e > s && bodyEditor.getText().subSequence(s, e).toString().equalsIgnoreCase(q)) {
            bodyEditor.getText().replace(s, e, rep);
        }
        findNext();
    }

    private void replaceAll() {
        String q = findInput.getText().toString();
        String rep = replaceInput.getText().toString();
        if (q.isEmpty()) return;
        Editable ed = bodyEditor.getText();
        int count = 0;
        int idx = ed.toString().toLowerCase(Locale.US).indexOf(q.toLowerCase(Locale.US));
        while (idx >= 0) {
            ed.replace(idx, idx + q.length(), rep);
            count++;
            idx = ed.toString().toLowerCase(Locale.US).indexOf(q.toLowerCase(Locale.US), idx + rep.length());
        }
        Toast.makeText(this, "Replaced " + count + " occurrence(s)", Toast.LENGTH_SHORT).show();
    }

    private void showExportMenu() {
        String[] items = new String[] { "Export plain text (.txt)", "Export web page (.html)", "Share document text" };
        new AlertDialog.Builder(this)
                .setTitle("Export / Share")
                .setItems(items, new android.content.DialogInterface.OnClickListener() {
                    @Override public void onClick(android.content.DialogInterface d, int which) {
                        saveCurrentDocument(false);
                        String base = stripExt(currentFile != null ? currentFile.getName() : "document");
                        try {
                            if (which == 0) {
                                File out = new File(docsDir, base + ".txt");
                                writeBytes(out, bodyEditor.getText().toString().getBytes("UTF-8"));
                                Toast.makeText(MaplOfficeWriterActivity.this, "Exported " + out.getName(), Toast.LENGTH_SHORT).show();
                                refreshSidebar();
                            } else if (which == 1) {
                                File out = new File(docsDir, base + ".html");
                                String html = "<!doctype html><html><head><meta charset='utf-8'><title>" + xmlEsc(base)
                                        + "</title><style>body{font-family:sans-serif;max-width:720px;margin:2rem auto;background:#fffaf4;color:#30201c;line-height:1.6}</style></head><body>"
                                        + Html.toHtml(bodyEditor.getText()) + "</body></html>";
                                writeBytes(out, html.getBytes("UTF-8"));
                                Toast.makeText(MaplOfficeWriterActivity.this, "Exported " + out.getName(), Toast.LENGTH_SHORT).show();
                                refreshSidebar();
                            } else {
                                Intent share = new Intent(Intent.ACTION_SEND);
                                share.setType("text/plain");
                                share.putExtra(Intent.EXTRA_SUBJECT, titleInput.getText().toString());
                                share.putExtra(Intent.EXTRA_TEXT, bodyEditor.getText().toString());
                                startActivity(Intent.createChooser(share, "Share document"));
                            }
                        } catch (Exception e) {
                            Toast.makeText(MaplOfficeWriterActivity.this, "Export error: " + e.getMessage(), Toast.LENGTH_SHORT).show();
                        }
                    }
                }).show();
    }

    private void updateStatusBar() {
        String txt = bodyEditor.getText().toString();
        String trimmed = txt.trim();
        int words = trimmed.isEmpty() ? 0 : trimmed.split("\\s+").length;
        int chars = txt.length();
        int mins = Math.max(1, (words + 199) / 200);
        String fname = currentFile != null ? currentFile.getName() : "unsaved";
        statusBar.setText(fname + (dirty ? " *" : " (saved)") + "   ·   " + words + " words  ·  " + chars + " chars  ·  ~" + mins + " min read");
    }

    // ---- OpenDocument Text (.odt) ODF 1.2 Reader & Writer ----

    private Spanned readOdt(File file) throws Exception {
        String xml = null;
        ZipInputStream zis = new ZipInputStream(new BufferedInputStream(new FileInputStream(file)));
        try {
            ZipEntry ze;
            while ((ze = zis.getNextEntry()) != null) {
                if ("content.xml".equals(ze.getName())) {
                    xml = new String(readAll(zis), "UTF-8");
                    break;
                }
            }
        } finally {
            zis.close();
        }
        if (xml == null) return new SpannableStringBuilder("");
        SpannableStringBuilder sb = new SpannableStringBuilder();
        XmlPullParser p = XmlPullParserFactory.newInstance().newPullParser();
        p.setInput(new StringReader(xml));
        boolean inText = false;
        boolean bold = false, italic = false, underline = false;
        float headingScale = 1.0f;
        int ev = p.getEventType();
        while (ev != XmlPullParser.END_DOCUMENT) {
            if (ev == XmlPullParser.START_TAG) {
                String tag = p.getName();
                if ("text:p".equals(tag) || "text:h".equals(tag)) {
                    if (sb.length() > 0) sb.append("\n");
                    inText = true;
                    if ("text:h".equals(tag)) {
                        String lvl = p.getAttributeValue(null, "text:outline-level");
                        headingScale = "1".equals(lvl) ? 1.45f : 1.22f;
                        bold = true;
                    }
                } else if ("text:span".equals(tag)) {
                    String st = p.getAttributeValue(null, "text:style-name");
                    if (st != null) {
                        if (st.contains("B")) bold = true;
                        if (st.contains("I")) italic = true;
                        if (st.contains("U")) underline = true;
                    }
                } else if ("text:s".equals(tag)) {
                    sb.append(" ");
                } else if ("text:tab".equals(tag)) {
                    sb.append("\t");
                } else if ("text:line-break".equals(tag)) {
                    sb.append("\n");
                }
            } else if (ev == XmlPullParser.TEXT && inText) {
                String t = p.getText();
                if (t != null && !t.isEmpty()) {
                    appendStyled(sb, t, bold, italic, underline, headingScale);
                }
            } else if (ev == XmlPullParser.END_TAG) {
                String tag = p.getName();
                if ("text:span".equals(tag)) {
                    bold = (headingScale > 1.0f);
                    italic = false;
                    underline = false;
                } else if ("text:p".equals(tag) || "text:h".equals(tag)) {
                    inText = false;
                    bold = false;
                    italic = false;
                    underline = false;
                    headingScale = 1.0f;
                }
            }
            ev = p.next();
        }
        return sb;
    }

    private void writeOdt(File file, Spanned doc) throws Exception {
        StringBuilder body = new StringBuilder();
        String str = doc.toString();
        int lineStart = 0;
        while (lineStart <= str.length()) {
            int nl = str.indexOf('\n', lineStart);
            int lineEnd = (nl < 0) ? str.length() : nl;
            RelativeSizeSpan[] hSpans = doc.getSpans(lineStart, lineEnd, RelativeSizeSpan.class);
            boolean isH1 = false, isH2 = false;
            for (RelativeSizeSpan rs : hSpans) {
                if (rs.getSizeChange() >= 1.35f) isH1 = true;
                else if (rs.getSizeChange() >= 1.15f) isH2 = true;
            }
            if (isH1) body.append("<text:h text:style-name=\"Heading_20_1\" text:outline-level=\"1\">");
            else if (isH2) body.append("<text:h text:style-name=\"Heading_20_2\" text:outline-level=\"2\">");
            else body.append("<text:p text:style-name=\"Standard\">");

            int pos = lineStart;
            while (pos < lineEnd) {
                int next = doc.nextSpanTransition(pos, lineEnd, Object.class);
                if (next <= pos) next = lineEnd;
                boolean b = false, it = false, u = false;
                for (StyleSpan sp : doc.getSpans(pos, next, StyleSpan.class)) {
                    if (sp.getStyle() == Typeface.BOLD || sp.getStyle() == Typeface.BOLD_ITALIC) b = true;
                    if (sp.getStyle() == Typeface.ITALIC || sp.getStyle() == Typeface.BOLD_ITALIC) it = true;
                }
                if (doc.getSpans(pos, next, UnderlineSpan.class).length > 0) u = true;
                String chunk = xmlEsc(str.substring(pos, next));
                if ((b && !isH1 && !isH2) || it || u) {
                    String sn = "T_" + (b ? "B" : "") + (it ? "I" : "") + (u ? "U" : "");
                    body.append("<text:span text:style-name=\"").append(sn).append("\">").append(chunk).append("</text:span>");
                } else {
                    body.append(chunk);
                }
                pos = next;
            }
            body.append(isH1 || isH2 ? "</text:h>\n" : "</text:p>\n");
            if (nl < 0) break;
            lineStart = nl + 1;
        }

        String contentXml = "<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n"
                + "<office:document-content xmlns:office=\"urn:oasis:names:tc:opendocument:xmlns:office:1.0\""
                + " xmlns:style=\"urn:oasis:names:tc:opendocument:xmlns:style:1.0\""
                + " xmlns:text=\"urn:oasis:names:tc:opendocument:xmlns:text:1.0\""
                + " xmlns:fo=\"urn:oasis:names:tc:opendocument:xmlns:xsl-fo-compatible:1.0\""
                + " office:version=\"1.2\">"
                + "<office:automatic-styles>"
                + "<style:style style:name=\"T_B\" style:family=\"text\"><style:text-properties fo:font-weight=\"bold\"/></style:style>"
                + "<style:style style:name=\"T_I\" style:family=\"text\"><style:text-properties fo:font-style=\"italic\"/></style:style>"
                + "<style:style style:name=\"T_U\" style:family=\"text\"><style:text-properties style:text-underline-style=\"solid\"/></style:style>"
                + "<style:style style:name=\"T_BI\" style:family=\"text\"><style:text-properties fo:font-weight=\"bold\" fo:font-style=\"italic\"/></style:style>"
                + "<style:style style:name=\"T_BU\" style:family=\"text\"><style:text-properties fo:font-weight=\"bold\" style:text-underline-style=\"solid\"/></style:style>"
                + "<style:style style:name=\"T_IU\" style:family=\"text\"><style:text-properties fo:font-style=\"italic\" style:text-underline-style=\"solid\"/></style:style>"
                + "<style:style style:name=\"T_BIU\" style:family=\"text\"><style:text-properties fo:font-weight=\"bold\" fo:font-style=\"italic\" style:text-underline-style=\"solid\"/></style:style>"
                + "</office:automatic-styles>"
                + "<office:body><office:text>\n" + body.toString() + "</office:text></office:body></office:document-content>";

        String manifestXml = "<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n"
                + "<manifest:manifest xmlns:manifest=\"urn:oasis:names:tc:opendocument:xmlns:manifest:1.0\" manifest:version=\"1.2\">"
                + "<manifest:file-entry manifest:full-path=\"/\" manifest:media-type=\"application/vnd.oasis.opendocument.text\"/>"
                + "<manifest:file-entry manifest:full-path=\"content.xml\" manifest:media-type=\"text/xml\"/>"
                + "</manifest:manifest>";

        ZipOutputStream zos = new ZipOutputStream(new FileOutputStream(file));
        try {
            // ODF spec: mimetype must be first entry, stored uncompressed
            byte[] mime = "application/vnd.oasis.opendocument.text".getBytes("UTF-8");
            ZipEntry me = new ZipEntry("mimetype");
            me.setMethod(ZipEntry.STORED);
            me.setSize(mime.length);
            me.setCompressedSize(mime.length);
            CRC32 crc = new CRC32();
            crc.update(mime);
            me.setCrc(crc.getValue());
            zos.putNextEntry(me);
            zos.write(mime);
            zos.closeEntry();

            zos.putNextEntry(new ZipEntry("META-INF/manifest.xml"));
            zos.write(manifestXml.getBytes("UTF-8"));
            zos.closeEntry();

            zos.putNextEntry(new ZipEntry("content.xml"));
            zos.write(contentXml.getBytes("UTF-8"));
            zos.closeEntry();
        } finally {
            zos.close();
        }
    }

    private static String stripExt(String name) {
        int i = name.lastIndexOf('.');
        return i > 0 ? name.substring(0, i) : name;
    }

    private static String xmlEsc(String s) {
        return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("\"", "&quot;");
    }

    private static byte[] readAll(InputStream is) throws Exception {
        ByteArrayOutputStream bos = new ByteArrayOutputStream();
        byte[] buf = new byte[4096];
        int n;
        while ((n = is.read(buf)) > 0) bos.write(buf, 0, n);
        return bos.toByteArray();
    }

    private static void writeBytes(File f, byte[] data) throws Exception {
        FileOutputStream fos = new FileOutputStream(f);
        try { fos.write(data); } finally { fos.close(); }
    }
}

package org.maplos.office.impress;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.Intent;
import android.graphics.Color;
import android.net.Uri;
import android.os.Bundle;
import android.os.Environment;
import android.text.Editable;
import android.text.TextWatcher;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.widget.Button;
import android.widget.EditText;
import android.widget.FrameLayout;
import android.widget.HorizontalScrollView;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import android.widget.Toast;

import org.json.JSONArray;
import org.json.JSONObject;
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
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Comparator;
import java.util.List;
import java.util.Locale;
import java.util.zip.CRC32;
import java.util.zip.ZipEntry;
import java.util.zip.ZipInputStream;
import java.util.zip.ZipOutputStream;

/**
 * mapl office impress legacy — Low-RAM mobile slide deck editor & presenter for Android 4.2.2.
 * Supports multi-slide decks, 4 layouts (Title, Bullets, Two Columns, Quote), 4 MapleOS themes,
 * live visual slide preview, speaker notes, full-screen Present slideshow mode, and real
 * OpenDocument Presentation (.odp) + standalone HTML slideshow export.
 */
public class MaplOfficeImpressActivity extends Activity {
    private static final String[] LAYOUTS = { "Title Slide", "Title & Bullets", "Two Columns", "Quote" };
    private static final String[] THEMES = { "Light Maple", "Dark Maple", "Terracotta", "Sage" };

    private static final class Slide {
        String title = "";
        String body = "";
        String col2 = "";
        String notes = "";
        int layout = 1; // 0=Title, 1=Bullets, 2=TwoCol, 3=Quote
        int theme = 0;  // 0=Light, 1=Dark, 2=Terracotta, 3=Sage
    }

    private MaplStyle style;
    private File decksDir;
    private File currentFile;
    private boolean dirty = false;
    private boolean suppressEdit = false;

    private final List<Slide> slides = new ArrayList<Slide>();
    private int currentIdx = 0;

    private FrameLayout rootFrame;
    private LinearLayout filmstripBox;
    private LinearLayout slidePreview;
    private EditText titleField;
    private EditText bodyField;
    private EditText col2Field;
    private EditText notesField;
    private TextView col2Label;
    private TextView statusBar;
    private FrameLayout presentOverlay;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        style = MaplStyle.of(this);
        decksDir = resolveDir();
        ensureStarterDeck();
        buildUi();

        Intent intent = getIntent();
        if (intent != null && intent.getData() != null) {
            openUri(intent.getData());
        } else {
            List<File> files = listDecks();
            if (!files.isEmpty()) openDeck(files.get(0));
            else createStarterDeck(new File(decksDir, "Welcome Deck.odp"));
        }
    }

    @Override
    protected void onPause() {
        super.onPause();
        if (dirty && currentFile != null) saveCurrentDeck(false);
    }

    @Override
    public void onBackPressed() {
        if (presentOverlay != null && presentOverlay.getVisibility() == View.VISIBLE) {
            exitPresentMode();
            return;
        }
        super.onBackPressed();
    }

    private File resolveDir() {
        File ext = Environment.getExternalStorageDirectory();
        if (ext != null && Environment.MEDIA_MOUNTED.equals(Environment.getExternalStorageState())) {
            File dir = new File(ext, "Documents/mapl-office/Impress");
            if (dir.exists() || dir.mkdirs()) return dir;
        }
        File fb = new File(getFilesDir(), "impress");
        fb.mkdirs();
        return fb;
    }

    private void ensureStarterDeck() {
        if (!listDecks().isEmpty()) return;
        createStarterDeck(new File(decksDir, "Welcome Deck.odp"));
    }

    private void createStarterDeck(File target) {
        slides.clear();
        Slide s1 = new Slide();
        s1.layout = 0; s1.theme = 2;
        s1.title = "mapl office impress legacy";
        s1.body = "Crisp, low-RAM presentations for mUI legacy tablets";
        s1.notes = "Tap Present to launch full-screen slideshow mode.";
        slides.add(s1);

        Slide s2 = new Slide();
        s2.layout = 1; s2.theme = 0;
        s2.title = "Built for older hardware";
        s2.body = "• Instant startup with zero-flash splash\n• Four MapleOS themes & slide layouts\n• Saves standard .odp OpenDocument decks\n• Exports standalone HTML slideshows";
        s2.notes = "Highlight compatibility with desktop mapl office.";
        slides.add(s2);

        Slide s3 = new Slide();
        s3.layout = 3; s3.theme = 1;
        s3.title = "Simple tools should feel calm, clear, and fast.";
        s3.body = "— mUI legacy design note";
        slides.add(s3);

        currentFile = target;
        currentIdx = 0;
        try { writeOdp(target); } catch (Exception ignored) {}
        dirty = false;
        if (filmstripBox != null) loadSlideIntoUi();
    }

    private void buildUi() {
        rootFrame = new FrameLayout(this);
        rootFrame.setBackgroundColor(style.canvas);

        LinearLayout main = new LinearLayout(this);
        main.setOrientation(LinearLayout.VERTICAL);

        // Header toolbar
        LinearLayout top = MaplUiKit.createToolbar(this, style, "office impress legacy");
        View sp = new View(this);
        top.addView(sp, new LinearLayout.LayoutParams(0, 1, 1f));
        addTopBtn(top, "Decks", false, new View.OnClickListener() { @Override public void onClick(View v) { showDeckPicker(); } });
        addTopBtn(top, "+ New", false, new View.OnClickListener() { @Override public void onClick(View v) { promptNewDeck(); } });
        addTopBtn(top, "Export", false, new View.OnClickListener() { @Override public void onClick(View v) { showExportMenu(); } });
        addTopBtn(top, "Save", false, new View.OnClickListener() { @Override public void onClick(View v) { saveCurrentDeck(true); } });
        addTopBtn(top, "Present ▶", true, new View.OnClickListener() { @Override public void onClick(View v) { enterPresentMode(); } });
        main.addView(top);
        main.addView(makeRule(true));

        // Slide controls strip
        HorizontalScrollView ctrlScroll = new HorizontalScrollView(this);
        ctrlScroll.setHorizontalScrollBarEnabled(false);
        ctrlScroll.setBackgroundColor(style.panel);
        LinearLayout ctrlBar = new LinearLayout(this);
        ctrlBar.setOrientation(LinearLayout.HORIZONTAL);
        ctrlBar.setGravity(Gravity.CENTER_VERTICAL);
        int cp = MaplUiKit.dp(this, 8);
        ctrlBar.setPadding(cp, MaplUiKit.dp(this, 6), cp, MaplUiKit.dp(this, 6));

        addToolBtn(ctrlBar, "+ Slide", new View.OnClickListener() { @Override public void onClick(View v) { addNewSlide(); } });
        addToolBtn(ctrlBar, "Duplicate", new View.OnClickListener() { @Override public void onClick(View v) { duplicateSlide(); } });
        addToolBtn(ctrlBar, "↑ Move", new View.OnClickListener() { @Override public void onClick(View v) { moveSlide(-1); } });
        addToolBtn(ctrlBar, "↓ Move", new View.OnClickListener() { @Override public void onClick(View v) { moveSlide(1); } });
        addToolBtn(ctrlBar, "Layout", new View.OnClickListener() { @Override public void onClick(View v) { pickLayout(); } });
        addToolBtn(ctrlBar, "Theme", new View.OnClickListener() { @Override public void onClick(View v) { pickTheme(); } });
        addToolBtn(ctrlBar, "Delete", new View.OnClickListener() { @Override public void onClick(View v) { deleteCurrentSlide(); } });
        ctrlScroll.addView(ctrlBar);
        main.addView(ctrlScroll);
        main.addView(makeRule(true));

        // Workspace: Left filmstrip + Right live preview & editor
        LinearLayout work = new LinearLayout(this);
        work.setOrientation(LinearLayout.HORIZONTAL);

        ScrollView stripScroll = new ScrollView(this);
        stripScroll.setBackgroundColor(style.panel);
        filmstripBox = new LinearLayout(this);
        filmstripBox.setOrientation(LinearLayout.VERTICAL);
        filmstripBox.setPadding(MaplUiKit.dp(this, 8), MaplUiKit.dp(this, 8), MaplUiKit.dp(this, 8), MaplUiKit.dp(this, 12));
        stripScroll.addView(filmstripBox);
        work.addView(stripScroll, new LinearLayout.LayoutParams(MaplUiKit.dp(this, 168), ViewGroup.LayoutParams.MATCH_PARENT));
        work.addView(makeRule(false));

        ScrollView editScroll = new ScrollView(this);
        editScroll.setBackgroundColor(style.canvas);
        LinearLayout rightCol = new LinearLayout(this);
        rightCol.setOrientation(LinearLayout.VERTICAL);
        int pad = MaplUiKit.dp(this, 16);
        rightCol.setPadding(pad, pad, pad, pad);

        // Live 16:9 Slide Canvas Preview
        slidePreview = new LinearLayout(this);
        slidePreview.setOrientation(LinearLayout.VERTICAL);
        LinearLayout.LayoutParams plp = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, MaplUiKit.dp(this, 230));
        plp.bottomMargin = MaplUiKit.dp(this, 14);
        rightCol.addView(slidePreview, plp);

        // Slide content editor fields
        rightCol.addView(makeFieldLabel("Slide title"));
        titleField = MaplUiKit.createInputField(this, style, "Slide headline…");
        titleField.setSingleLine(true);
        titleField.addTextChangedListener(slideWatcher);
        rightCol.addView(titleField, fieldLp());

        rightCol.addView(makeFieldLabel("Body / Bullets (one per line)"));
        bodyField = MaplUiKit.createInputField(this, style, "• Key point one\n• Key point two");
        bodyField.setMinLines(4);
        bodyField.setGravity(Gravity.TOP | Gravity.LEFT);
        bodyField.addTextChangedListener(slideWatcher);
        rightCol.addView(bodyField, fieldLp());

        col2Label = makeFieldLabel("Second column (for Two Columns layout)");
        rightCol.addView(col2Label);
        col2Field = MaplUiKit.createInputField(this, style, "• Right column points…");
        col2Field.setMinLines(3);
        col2Field.setGravity(Gravity.TOP | Gravity.LEFT);
        col2Field.addTextChangedListener(slideWatcher);
        rightCol.addView(col2Field, fieldLp());

        rightCol.addView(makeFieldLabel("Speaker notes"));
        notesField = MaplUiKit.createInputField(this, style, "Private talking points shown in Present mode…");
        notesField.setMinLines(2);
        notesField.setGravity(Gravity.TOP | Gravity.LEFT);
        notesField.addTextChangedListener(slideWatcher);
        rightCol.addView(notesField, fieldLp());

        editScroll.addView(rightCol);
        work.addView(editScroll, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.MATCH_PARENT, 1f));
        main.addView(work, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, 0, 1f));
        main.addView(makeRule(true));

        statusBar = new TextView(this);
        statusBar.setBackgroundColor(style.panel);
        statusBar.setTypeface(MaplStyle.dmRegular());
        statusBar.setTextColor(style.muted);
        statusBar.setTextSize(TypedValue.COMPLEX_UNIT_SP, 12);
        statusBar.setPadding(MaplUiKit.dp(this, 14), MaplUiKit.dp(this, 7), MaplUiKit.dp(this, 14), MaplUiKit.dp(this, 7));
        main.addView(statusBar);

        rootFrame.addView(main, new FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));

        // Full-screen presentation overlay (hidden until Present ▶ is tapped)
        presentOverlay = new FrameLayout(this);
        presentOverlay.setVisibility(View.GONE);
        rootFrame.addView(presentOverlay, new FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));

        setContentView(rootFrame);
    }

    private final TextWatcher slideWatcher = new TextWatcher() {
        @Override public void beforeTextChanged(CharSequence s, int start, int count, int after) {}
        @Override public void onTextChanged(CharSequence s, int start, int before, int count) {}
        @Override public void afterTextChanged(Editable s) {
            if (suppressEdit || slides.isEmpty()) return;
            Slide sl = slides.get(currentIdx);
            sl.title = titleField.getText().toString();
            sl.body = bodyField.getText().toString();
            sl.col2 = col2Field.getText().toString();
            sl.notes = notesField.getText().toString();
            dirty = true;
            renderSlideInto(slidePreview, sl, false);
            refreshFilmstrip();
            updateStatusBar();
        }
    };

    private TextView makeFieldLabel(String text) {
        TextView tv = new TextView(this);
        tv.setText(text);
        tv.setTypeface(MaplStyle.dmSemiBold());
        tv.setTextColor(style.muted);
        tv.setTextSize(TypedValue.COMPLEX_UNIT_SP, 12);
        tv.setPadding(0, MaplUiKit.dp(this, 4), 0, MaplUiKit.dp(this, 4));
        return tv;
    }

    private LinearLayout.LayoutParams fieldLp() {
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        lp.bottomMargin = MaplUiKit.dp(this, 10);
        return lp;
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

    private void addToolBtn(LinearLayout bar, String label, View.OnClickListener l) {
        Button b = new Button(this);
        b.setText(label);
        b.setAllCaps(false);
        b.setTypeface(MaplStyle.dmMedium());
        b.setTextSize(TypedValue.COMPLEX_UNIT_SP, 13);
        b.setTextColor(style.ink);
        b.setBackground(MaplUiKit.cardDrawable(this, style.raised, style.rule, 8));
        b.setPadding(MaplUiKit.dp(this, 11), MaplUiKit.dp(this, 5), MaplUiKit.dp(this, 11), MaplUiKit.dp(this, 5));
        b.setMinHeight(MaplUiKit.dp(this, 32));
        b.setOnClickListener(l);
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        lp.rightMargin = MaplUiKit.dp(this, 6);
        bar.addView(b, lp);
    }

    private int[] themePalette(int theme) {
        // { bg, fg, accent, muted }
        switch (theme) {
            case 1: return new int[] { Color.parseColor("#211d1e"), Color.parseColor("#f5eae0"), Color.parseColor("#e49b82"), Color.parseColor("#cfbdb2") };
            case 2: return new int[] { Color.parseColor("#973f29"), Color.parseColor("#fffaf4"), Color.parseColor("#ffd0bd"), Color.parseColor("#f3d6c8") };
            case 3: return new int[] { Color.parseColor("#354a29"), Color.parseColor("#f5eae0"), Color.parseColor("#bfd3ac"), Color.parseColor("#d9e5ce") };
            default: return new int[] { Color.parseColor("#fffaf4"), Color.parseColor("#30201c"), Color.parseColor("#973f29"), Color.parseColor("#644f48") };
        }
    }

    private void renderSlideInto(LinearLayout container, Slide sl, boolean fullscreen) {
        container.removeAllViews();
        int[] pal = themePalette(sl.theme);
        container.setBackground(MaplUiKit.cardDrawable(this, pal[0], fullscreen ? 0 : style.rule, fullscreen ? 0 : 12));
        int pad = MaplUiKit.dp(this, fullscreen ? 44 : 20);
        container.setPadding(pad, MaplUiKit.dp(this, fullscreen ? 36 : 16), pad, MaplUiKit.dp(this, fullscreen ? 36 : 16));

        float titleSp = fullscreen ? 36f : 20f;
        float bodySp = fullscreen ? 22f : 13f;

        if (sl.layout == 0) {
            // Title Slide (centered)
            container.setGravity(Gravity.CENTER);
            TextView t = new TextView(this);
            t.setText(sl.title.isEmpty() ? "(Untitled slide)" : sl.title);
            t.setTypeface(MaplStyle.frauncesSemiBold());
            t.setTextColor(pal[1]);
            t.setTextSize(TypedValue.COMPLEX_UNIT_SP, titleSp + (fullscreen ? 6 : 3));
            t.setGravity(Gravity.CENTER);
            container.addView(t);

            View accentBar = new View(this);
            accentBar.setBackgroundColor(pal[2]);
            LinearLayout.LayoutParams blp = new LinearLayout.LayoutParams(MaplUiKit.dp(this, fullscreen ? 96 : 56), MaplUiKit.dp(this, 4));
            blp.topMargin = MaplUiKit.dp(this, 10);
            blp.bottomMargin = MaplUiKit.dp(this, 10);
            container.addView(accentBar, blp);

            TextView sub = new TextView(this);
            sub.setText(sl.body);
            sub.setTypeface(MaplStyle.dmRegular());
            sub.setTextColor(pal[3]);
            sub.setTextSize(TypedValue.COMPLEX_UNIT_SP, bodySp);
            sub.setGravity(Gravity.CENTER);
            container.addView(sub);
        } else if (sl.layout == 3) {
            // Big Quote
            container.setGravity(Gravity.CENTER);
            TextView q = new TextView(this);
            q.setText("“" + (sl.title.isEmpty() ? "Add a quote…" : sl.title) + "”");
            q.setTypeface(MaplStyle.frauncesRegular());
            q.setTextColor(pal[1]);
            q.setTextSize(TypedValue.COMPLEX_UNIT_SP, titleSp);
            q.setGravity(Gravity.CENTER);
            container.addView(q);

            TextView by = new TextView(this);
            by.setText(sl.body);
            by.setTypeface(MaplStyle.dmMedium());
            by.setTextColor(pal[2]);
            by.setTextSize(TypedValue.COMPLEX_UNIT_SP, bodySp);
            by.setPadding(0, MaplUiKit.dp(this, 12), 0, 0);
            container.addView(by);
        } else if (sl.layout == 2) {
            // Two Columns
            container.setGravity(Gravity.TOP | Gravity.LEFT);
            TextView t = new TextView(this);
            t.setText(sl.title.isEmpty() ? "(Untitled slide)" : sl.title);
            t.setTypeface(MaplStyle.frauncesSemiBold());
            t.setTextColor(pal[1]);
            t.setTextSize(TypedValue.COMPLEX_UNIT_SP, titleSp);
            container.addView(t);

            LinearLayout cols = new LinearLayout(this);
            cols.setOrientation(LinearLayout.HORIZONTAL);
            cols.setPadding(0, MaplUiKit.dp(this, fullscreen ? 20 : 10), 0, 0);
            TextView left = new TextView(this);
            left.setText(sl.body);
            left.setTypeface(MaplStyle.dmRegular());
            left.setTextColor(pal[1]);
            left.setTextSize(TypedValue.COMPLEX_UNIT_SP, bodySp);
            left.setLineSpacing(MaplUiKit.dp(this, 4), 1.15f);
            LinearLayout.LayoutParams l1 = new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f);
            l1.rightMargin = MaplUiKit.dp(this, 16);
            cols.addView(left, l1);

            TextView right = new TextView(this);
            right.setText(sl.col2);
            right.setTypeface(MaplStyle.dmRegular());
            right.setTextColor(pal[1]);
            right.setTextSize(TypedValue.COMPLEX_UNIT_SP, bodySp);
            right.setLineSpacing(MaplUiKit.dp(this, 4), 1.15f);
            cols.addView(right, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f));
            container.addView(cols, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));
        } else {
            // Title & Bullets
            container.setGravity(Gravity.TOP | Gravity.LEFT);
            TextView t = new TextView(this);
            t.setText(sl.title.isEmpty() ? "(Untitled slide)" : sl.title);
            t.setTypeface(MaplStyle.frauncesSemiBold());
            t.setTextColor(pal[1]);
            t.setTextSize(TypedValue.COMPLEX_UNIT_SP, titleSp);
            container.addView(t);

            View accentBar = new View(this);
            accentBar.setBackgroundColor(pal[2]);
            LinearLayout.LayoutParams blp = new LinearLayout.LayoutParams(MaplUiKit.dp(this, fullscreen ? 72 : 44), MaplUiKit.dp(this, 3));
            blp.topMargin = MaplUiKit.dp(this, 6);
            blp.bottomMargin = MaplUiKit.dp(this, fullscreen ? 18 : 10);
            container.addView(accentBar, blp);

            TextView b = new TextView(this);
            b.setText(sl.body);
            b.setTypeface(MaplStyle.dmRegular());
            b.setTextColor(pal[1]);
            b.setTextSize(TypedValue.COMPLEX_UNIT_SP, bodySp);
            b.setLineSpacing(MaplUiKit.dp(this, fullscreen ? 8 : 3), 1.18f);
            container.addView(b);
        }
    }

    private void loadSlideIntoUi() {
        if (slides.isEmpty()) slides.add(new Slide());
        currentIdx = Math.max(0, Math.min(slides.size() - 1, currentIdx));
        Slide sl = slides.get(currentIdx);
        suppressEdit = true;
        titleField.setText(sl.title);
        bodyField.setText(sl.body);
        col2Field.setText(sl.col2);
        notesField.setText(sl.notes);
        int col2Vis = (sl.layout == 2) ? View.VISIBLE : View.GONE;
        col2Label.setVisibility(col2Vis);
        col2Field.setVisibility(col2Vis);
        suppressEdit = false;
        renderSlideInto(slidePreview, sl, false);
        refreshFilmstrip();
        updateStatusBar();
    }

    private void refreshFilmstrip() {
        filmstripBox.removeAllViews();
        for (int i = 0; i < slides.size(); i++) {
            final int idx = i;
            Slide sl = slides.get(i);
            boolean active = (i == currentIdx);
            int[] pal = themePalette(sl.theme);
            LinearLayout thumb = new LinearLayout(this);
            thumb.setOrientation(LinearLayout.VERTICAL);
            thumb.setBackground(MaplUiKit.cardDrawable(this, pal[0], active ? style.accent : style.rule, 8));
            int p = MaplUiKit.dp(this, 8);
            thumb.setPadding(p, p, p, p);

            TextView num = new TextView(this);
            num.setText((i + 1) + " · " + LAYOUTS[sl.layout]);
            num.setTypeface(MaplStyle.dmSemiBold());
            num.setTextColor(pal[2]);
            num.setTextSize(TypedValue.COMPLEX_UNIT_SP, 10);
            thumb.addView(num);

            TextView tt = new TextView(this);
            tt.setText(sl.title.isEmpty() ? "(Blank slide)" : sl.title);
            tt.setTypeface(MaplStyle.frauncesSemiBold());
            tt.setTextColor(pal[1]);
            tt.setTextSize(TypedValue.COMPLEX_UNIT_SP, 12);
            tt.setMaxLines(2);
            thumb.addView(tt);

            thumb.setOnClickListener(new View.OnClickListener() {
                @Override public void onClick(View v) {
                    currentIdx = idx;
                    loadSlideIntoUi();
                }
            });
            LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, MaplUiKit.dp(this, 78));
            lp.bottomMargin = MaplUiKit.dp(this, 8);
            filmstripBox.addView(thumb, lp);
        }
    }

    private void addNewSlide() {
        Slide s = new Slide();
        s.title = "Slide " + (slides.size() + 1);
        s.body = "• First point\n• Second point";
        slides.add(currentIdx + 1, s);
        currentIdx++;
        dirty = true;
        loadSlideIntoUi();
    }

    private void duplicateSlide() {
        Slide orig = slides.get(currentIdx);
        Slide copy = new Slide();
        copy.title = orig.title; copy.body = orig.body; copy.col2 = orig.col2;
        copy.notes = orig.notes; copy.layout = orig.layout; copy.theme = orig.theme;
        slides.add(currentIdx + 1, copy);
        currentIdx++;
        dirty = true;
        loadSlideIntoUi();
    }

    private void moveSlide(int delta) {
        int target = currentIdx + delta;
        if (target < 0 || target >= slides.size()) return;
        Slide s = slides.remove(currentIdx);
        slides.add(target, s);
        currentIdx = target;
        dirty = true;
        loadSlideIntoUi();
    }

    private void deleteCurrentSlide() {
        if (slides.size() <= 1) {
            Toast.makeText(this, "Deck must keep at least one slide", Toast.LENGTH_SHORT).show();
            return;
        }
        slides.remove(currentIdx);
        if (currentIdx >= slides.size()) currentIdx = slides.size() - 1;
        dirty = true;
        loadSlideIntoUi();
    }

    private void pickLayout() {
        new AlertDialog.Builder(this)
                .setTitle("Slide layout")
                .setItems(LAYOUTS, new android.content.DialogInterface.OnClickListener() {
                    @Override public void onClick(android.content.DialogInterface d, int w) {
                        slides.get(currentIdx).layout = w;
                        dirty = true;
                        loadSlideIntoUi();
                    }
                }).show();
    }

    private void pickTheme() {
        new AlertDialog.Builder(this)
                .setTitle("Slide theme")
                .setItems(THEMES, new android.content.DialogInterface.OnClickListener() {
                    @Override public void onClick(android.content.DialogInterface d, int w) {
                        slides.get(currentIdx).theme = w;
                        dirty = true;
                        loadSlideIntoUi();
                    }
                }).show();
    }

    // ---- Full-screen Slideshow Presentation Mode ----

    private void enterPresentMode() {
        presentOverlay.setVisibility(View.VISIBLE);
        renderPresentSlide();
    }

    private void exitPresentMode() {
        presentOverlay.setVisibility(View.GONE);
        presentOverlay.removeAllViews();
        loadSlideIntoUi();
    }

    private void renderPresentSlide() {
        presentOverlay.removeAllViews();
        final Slide sl = slides.get(currentIdx);
        LinearLayout wrap = new LinearLayout(this);
        wrap.setOrientation(LinearLayout.VERTICAL);
        int[] pal = themePalette(sl.theme);
        wrap.setBackgroundColor(pal[0]);

        LinearLayout canvas = new LinearLayout(this);
        canvas.setOrientation(LinearLayout.VERTICAL);
        renderSlideInto(canvas, sl, true);
        canvas.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) {
                if (currentIdx + 1 < slides.size()) {
                    currentIdx++;
                    renderPresentSlide();
                } else {
                    Toast.makeText(MaplOfficeImpressActivity.this, "End of presentation", Toast.LENGTH_SHORT).show();
                }
            }
        });
        wrap.addView(canvas, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, 0, 1f));

        // Subtle presenter control bar at bottom
        LinearLayout bar = new LinearLayout(this);
        bar.setOrientation(LinearLayout.HORIZONTAL);
        bar.setGravity(Gravity.CENTER_VERTICAL);
        bar.setBackgroundColor(0xCC191617);
        int bp = MaplUiKit.dp(this, 10);
        bar.setPadding(bp, MaplUiKit.dp(this, 8), bp, MaplUiKit.dp(this, 8));

        Button prev = MaplUiKit.createPillButton(this, style, "◀ Prev", false);
        prev.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) { if (currentIdx > 0) { currentIdx--; renderPresentSlide(); } }
        });
        bar.addView(prev);

        TextView counter = new TextView(this);
        counter.setText("  Slide " + (currentIdx + 1) + " / " + slides.size()
                + (sl.notes.trim().isEmpty() ? "" : "   ·   " + sl.notes.trim()));
        counter.setTypeface(MaplStyle.dmRegular());
        counter.setTextColor(0xFFF5EAE0);
        counter.setTextSize(TypedValue.COMPLEX_UNIT_SP, 13);
        counter.setSingleLine(true);
        bar.addView(counter, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f));

        Button next = MaplUiKit.createPillButton(this, style, "Next ▶", true);
        next.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) { if (currentIdx + 1 < slides.size()) { currentIdx++; renderPresentSlide(); } }
        });
        LinearLayout.LayoutParams nlp = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        nlp.rightMargin = MaplUiKit.dp(this, 8);
        bar.addView(next, nlp);

        Button exit = MaplUiKit.createPillButton(this, style, "Exit", false);
        exit.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) { exitPresentMode(); }
        });
        bar.addView(exit);

        wrap.addView(bar);
        presentOverlay.addView(wrap, new FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));
    }

    // ---- File Management & OpenDocument Presentation (.odp) I/O ----

    private List<File> listDecks() {
        File[] arr = decksDir.listFiles();
        List<File> out = new ArrayList<File>();
        if (arr != null) {
            Arrays.sort(arr, new Comparator<File>() {
                @Override public int compare(File a, File b) {
                    long la = a.lastModified(), lb = b.lastModified();
                    return lb > la ? 1 : (lb < la ? -1 : 0);
                }
            });
            for (File f : arr) {
                String n = f.getName().toLowerCase(Locale.US);
                if (f.isFile() && (n.endsWith(".odp") || n.endsWith(".json"))) out.add(f);
            }
        }
        return out;
    }

    private void showDeckPicker() {
        final List<File> files = listDecks();
        String[] labels = new String[files.size()];
        for (int i = 0; i < files.size(); i++) labels[i] = files.get(i).getName();
        new AlertDialog.Builder(this)
                .setTitle("Open presentation (" + files.size() + ")")
                .setItems(labels, new android.content.DialogInterface.OnClickListener() {
                    @Override public void onClick(android.content.DialogInterface d, int w) {
                        if (dirty && currentFile != null) saveCurrentDeck(false);
                        openDeck(files.get(w));
                    }
                })
                .setNegativeButton("Cancel", null)
                .show();
    }

    private void promptNewDeck() {
        final EditText input = MaplUiKit.createInputField(this, style, "Presentation name");
        input.setSingleLine(true);
        new AlertDialog.Builder(this)
                .setTitle("New Impress presentation (.odp)")
                .setView(input)
                .setPositiveButton("Create", new android.content.DialogInterface.OnClickListener() {
                    @Override public void onClick(android.content.DialogInterface d, int w) {
                        if (dirty && currentFile != null) saveCurrentDeck(false);
                        String name = input.getText().toString().trim().replaceAll("[^a-zA-Z0-9 _.-]", "");
                        if (name.isEmpty()) name = "Deck " + (listDecks().size() + 1);
                        slides.clear();
                        Slide s = new Slide();
                        s.layout = 0; s.theme = 0;
                        s.title = name;
                        s.body = "Tap fields below to edit this slide";
                        slides.add(s);
                        currentFile = new File(decksDir, name + ".odp");
                        currentIdx = 0;
                        saveCurrentDeck(false);
                        loadSlideIntoUi();
                    }
                })
                .setNegativeButton("Cancel", null)
                .show();
    }

    private void openUri(Uri uri) {
        if ("file".equals(uri.getScheme()) && uri.getPath() != null) openDeck(new File(uri.getPath()));
    }

    private void openDeck(File f) {
        currentFile = f;
        slides.clear();
        try {
            if (f.getName().toLowerCase(Locale.US).endsWith(".odp")) readOdp(f);
            else parseJsonSlides(new String(readAll(new FileInputStream(f)), "UTF-8"));
        } catch (Exception e) {
            Toast.makeText(this, "Open error: " + e.getMessage(), Toast.LENGTH_SHORT).show();
        }
        if (slides.isEmpty()) slides.add(new Slide());
        currentIdx = 0;
        dirty = false;
        loadSlideIntoUi();
    }

    private void saveCurrentDeck(boolean showToast) {
        if (currentFile == null) currentFile = new File(decksDir, "Presentation.odp");
        try {
            writeOdp(currentFile);
            dirty = false;
            updateStatusBar();
            if (showToast) Toast.makeText(this, "Saved " + currentFile.getName(), Toast.LENGTH_SHORT).show();
        } catch (Exception e) {
            Toast.makeText(this, "Save error: " + e.getMessage(), Toast.LENGTH_SHORT).show();
        }
    }

    private void showExportMenu() {
        String[] items = new String[] { "Export standalone HTML slideshow (.html)", "Share outline text" };
        new AlertDialog.Builder(this)
                .setTitle("Export presentation")
                .setItems(items, new android.content.DialogInterface.OnClickListener() {
                    @Override public void onClick(android.content.DialogInterface d, int w) {
                        saveCurrentDeck(false);
                        if (w == 0) {
                            String base = currentFile != null ? currentFile.getName().replaceAll("\\.[^.]+$", "") : "deck";
                            File out = new File(decksDir, base + ".html");
                            try {
                                FileOutputStream fos = new FileOutputStream(out);
                                fos.write(buildHtmlSlideshow(base).getBytes("UTF-8"));
                                fos.close();
                                Toast.makeText(MaplOfficeImpressActivity.this, "Exported " + out.getName(), Toast.LENGTH_SHORT).show();
                            } catch (Exception e) {
                                Toast.makeText(MaplOfficeImpressActivity.this, "Export error: " + e.getMessage(), Toast.LENGTH_SHORT).show();
                            }
                        } else {
                            StringBuilder sb = new StringBuilder();
                            for (int i = 0; i < slides.size(); i++) {
                                Slide s = slides.get(i);
                                sb.append("--- Slide ").append(i + 1).append(": ").append(s.title).append(" ---\n");
                                if (!s.body.isEmpty()) sb.append(s.body).append("\n");
                                if (!s.col2.isEmpty()) sb.append(s.col2).append("\n");
                                sb.append("\n");
                            }
                            Intent share = new Intent(Intent.ACTION_SEND);
                            share.setType("text/plain");
                            share.putExtra(Intent.EXTRA_TEXT, sb.toString());
                            startActivity(Intent.createChooser(share, "Share presentation outline"));
                        }
                    }
                }).show();
    }

    private String buildHtmlSlideshow(String title) {
        StringBuilder sb = new StringBuilder();
        sb.append("<!doctype html><html><head><meta charset='utf-8'><title>").append(xmlEsc(title))
          .append("</title><style>body{margin:0;background:#191617;font-family:sans-serif}.slide{min-height:100vh;padding:8vh 10vw;box-sizing:border-box;display:flex;flex-direction:column;justify-content:center;border-bottom:4px solid #392e2d}h1{font-family:Georgia,serif;font-size:3rem;margin:0 0 1rem}pre{font-family:inherit;white-space:pre-wrap;font-size:1.5rem;line-height:1.6}</style></head><body>");
        for (Slide sl : slides) {
            int[] pal = themePalette(sl.theme);
            sb.append("<section class='slide' style='background:").append(hex(pal[0])).append(";color:").append(hex(pal[1])).append("'>")
              .append("<h1>").append(xmlEsc(sl.title)).append("</h1>")
              .append("<pre>").append(xmlEsc(sl.body)).append(sl.col2.isEmpty() ? "" : "\n\n" + xmlEsc(sl.col2)).append("</pre></section>");
        }
        sb.append("</body></html>");
        return sb.toString();
    }

    private static String hex(int c) { return String.format("#%06x", (0xFFFFFF & c)); }

    private void updateStatusBar() {
        String fname = currentFile != null ? currentFile.getName() : "unsaved";
        Slide sl = slides.get(currentIdx);
        statusBar.setText(fname + (dirty ? " *" : " (saved)") + "   ·   Slide " + (currentIdx + 1) + " of " + slides.size()
                + "   ·   " + LAYOUTS[sl.layout] + " · " + THEMES[sl.theme]);
    }

    private void readOdp(File file) throws Exception {
        String metaJson = null;
        String contentXml = null;
        ZipInputStream zis = new ZipInputStream(new BufferedInputStream(new FileInputStream(file)));
        try {
            ZipEntry ze;
            while ((ze = zis.getNextEntry()) != null) {
                if ("mapl-slides.json".equals(ze.getName())) metaJson = new String(readAll(zis), "UTF-8");
                else if ("content.xml".equals(ze.getName())) contentXml = new String(readAll(zis), "UTF-8");
            }
        } finally {
            zis.close();
        }
        if (metaJson != null) {
            parseJsonSlides(metaJson);
            return;
        }
        if (contentXml == null) return;
        XmlPullParser p = XmlPullParserFactory.newInstance().newPullParser();
        p.setInput(new StringReader(contentXml));
        Slide cur = null;
        StringBuilder pBuf = new StringBuilder();
        boolean inP = false;
        int ev = p.getEventType();
        while (ev != XmlPullParser.END_DOCUMENT) {
            if (ev == XmlPullParser.START_TAG) {
                String tag = p.getName();
                if ("draw:page".equals(tag)) { cur = new Slide(); slides.add(cur); }
                else if ("text:p".equals(tag)) { inP = true; pBuf.setLength(0); }
            } else if (ev == XmlPullParser.TEXT && inP) {
                pBuf.append(p.getText());
            } else if (ev == XmlPullParser.END_TAG) {
                if ("text:p".equals(p.getName()) && cur != null) {
                    inP = false;
                    String line = pBuf.toString().trim();
                    if (!line.isEmpty()) {
                        if (cur.title.isEmpty()) cur.title = line;
                        else cur.body = cur.body.isEmpty() ? line : cur.body + "\n" + line;
                    }
                }
            }
            ev = p.next();
        }
    }

    private void parseJsonSlides(String json) throws Exception {
        JSONArray arr = new JSONArray(json);
        slides.clear();
        for (int i = 0; i < arr.length(); i++) {
            JSONObject o = arr.getJSONObject(i);
            Slide s = new Slide();
            s.title = o.optString("title", "");
            s.body = o.optString("body", "");
            s.col2 = o.optString("col2", "");
            s.notes = o.optString("notes", "");
            s.layout = Math.max(0, Math.min(LAYOUTS.length - 1, o.optInt("layout", 1)));
            s.theme = Math.max(0, Math.min(THEMES.length - 1, o.optInt("theme", 0)));
            slides.add(s);
        }
    }

    private void writeOdp(File file) throws Exception {
        JSONArray arr = new JSONArray();
        StringBuilder pagesXml = new StringBuilder();
        for (int i = 0; i < slides.size(); i++) {
            Slide s = slides.get(i);
            JSONObject o = new JSONObject();
            o.put("title", s.title);
            o.put("body", s.body);
            o.put("col2", s.col2);
            o.put("notes", s.notes);
            o.put("layout", s.layout);
            o.put("theme", s.theme);
            arr.put(o);

            pagesXml.append("<draw:page draw:name=\"page").append(i + 1).append("\">");
            pagesXml.append("<draw:frame svg:width=\"24cm\" svg:height=\"3.5cm\" svg:x=\"2cm\" svg:y=\"1.5cm\"><draw:text-box><text:p>")
                    .append(xmlEsc(s.title)).append("</text:p></draw:text-box></draw:frame>");
            pagesXml.append("<draw:frame svg:width=\"24cm\" svg:height=\"12cm\" svg:x=\"2cm\" svg:y=\"5.5cm\"><draw:text-box>");
            String combined = s.col2.isEmpty() ? s.body : (s.body + "\n" + s.col2);
            for (String line : combined.split("\\r?\\n")) {
                pagesXml.append("<text:p>").append(xmlEsc(line)).append("</text:p>");
            }
            pagesXml.append("</draw:text-box></draw:frame>");
            if (!s.notes.isEmpty()) {
                pagesXml.append("<presentation:notes><draw:frame><draw:text-box><text:p>")
                        .append(xmlEsc(s.notes)).append("</text:p></draw:text-box></draw:frame></presentation:notes>");
            }
            pagesXml.append("</draw:page>\n");
        }

        String contentXml = "<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n"
                + "<office:document-content xmlns:office=\"urn:oasis:names:tc:opendocument:xmlns:office:1.0\""
                + " xmlns:draw=\"urn:oasis:names:tc:opendocument:xmlns:drawing:1.0\""
                + " xmlns:presentation=\"urn:oasis:names:tc:opendocument:xmlns:presentation:1.0\""
                + " xmlns:text=\"urn:oasis:names:tc:opendocument:xmlns:text:1.0\""
                + " xmlns:svg=\"urn:oasis:names:tc:opendocument:xmlns:svg-compatible:1.0\" office:version=\"1.2\">"
                + "<office:body><office:presentation>\n" + pagesXml.toString()
                + "</office:presentation></office:body></office:document-content>";
        String manifestXml = "<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n"
                + "<manifest:manifest xmlns:manifest=\"urn:oasis:names:tc:opendocument:xmlns:manifest:1.0\" manifest:version=\"1.2\">"
                + "<manifest:file-entry manifest:full-path=\"/\" manifest:media-type=\"application/vnd.oasis.opendocument.presentation\"/>"
                + "<manifest:file-entry manifest:full-path=\"content.xml\" manifest:media-type=\"text/xml\"/>"
                + "</manifest:manifest>";

        ZipOutputStream zos = new ZipOutputStream(new FileOutputStream(file));
        try {
            byte[] mime = "application/vnd.oasis.opendocument.presentation".getBytes("UTF-8");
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

            zos.putNextEntry(new ZipEntry("mapl-slides.json"));
            zos.write(arr.toString(2).getBytes("UTF-8"));
            zos.closeEntry();
        } finally {
            zos.close();
        }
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
}

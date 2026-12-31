package org.maplos.files;

import android.app.Activity;
import android.content.BroadcastReceiver;
import android.content.Intent;
import android.net.Uri;
import android.os.Bundle;
import android.os.Environment;
import android.text.Editable;
import android.text.TextWatcher;
import android.util.TypedValue;
import android.view.View;
import android.view.Window;
import android.webkit.MimeTypeMap;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import android.widget.Toast;

import org.maplos.mui.ui.MaplStyle;
import org.maplos.mui.ui.MaplThemeManager;
import org.maplos.mui.ui.MaplUiKit;

import java.io.File;
import java.util.Arrays;
import java.util.Comparator;

/**
 * mapl files — Ported from MapleOS shell/Files.qml to Android 4.2.2 (API 17).
 * Split-pane Places sidebar (Home, Documents, Downloads, Pictures, Music),
 * live folder filter, hidden-files toggle, and open-with system intents.
 */
public class MaplFilesActivity extends Activity {
    private MaplStyle style;
    private BroadcastReceiver themeReceiver;
    private File currentDir;
    private boolean showHidden = false;
    private String filterQuery = "";
    private TextView pathLabel;
    private LinearLayout listBox;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        requestWindowFeature(Window.FEATURE_NO_TITLE);
        style = MaplStyle.of(this);
        themeReceiver = MaplThemeManager.registerAutoRecreate(this);
        currentDir = Environment.getExternalStorageDirectory();
        buildUi();
        renderDir();
    }

    @Override
    protected void onDestroy() {
        if (themeReceiver != null) unregisterReceiver(themeReceiver);
        super.onDestroy();
    }

    private void buildUi() {
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setBackgroundColor(style.canvas);
        root.addView(MaplUiKit.createToolbar(this, style, "files"));

        View topRule = new View(this);
        topRule.setBackgroundColor(style.rule);
        root.addView(topRule, new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, MaplUiKit.dp(this, 1)));

        LinearLayout split = new LinearLayout(this);
        split.setOrientation(LinearLayout.HORIZONTAL);

        // Places sidebar
        LinearLayout sidebar = new LinearLayout(this);
        sidebar.setOrientation(LinearLayout.VERTICAL);
        sidebar.setBackgroundColor(style.panel);
        int sp = MaplUiKit.dp(this, 12);
        sidebar.setPadding(sp, sp, sp, sp);

        final File sd = Environment.getExternalStorageDirectory();
        addPlace(sidebar, "Home", sd);
        addPlace(sidebar, "Documents", new File(sd, "Documents"));
        addPlace(sidebar, "Downloads", Environment.getExternalStoragePublicDirectory(Environment.DIRECTORY_DOWNLOADS));
        addPlace(sidebar, "Pictures", Environment.getExternalStoragePublicDirectory(Environment.DIRECTORY_PICTURES));
        addPlace(sidebar, "Music", Environment.getExternalStoragePublicDirectory(Environment.DIRECTORY_MUSIC));

        Button hiddenBtn = MaplUiKit.createPillButton(this, style, "Hidden files", false);
        hiddenBtn.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) {
                showHidden = !showHidden;
                renderDir();
            }
        });
        LinearLayout.LayoutParams hlp = new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, LinearLayout.LayoutParams.WRAP_CONTENT);
        hlp.topMargin = MaplUiKit.dp(this, 14);
        sidebar.addView(hiddenBtn, hlp);

        split.addView(sidebar, new LinearLayout.LayoutParams(
                MaplUiKit.dp(this, 180), LinearLayout.LayoutParams.MATCH_PARENT));

        View vRule = new View(this);
        vRule.setBackgroundColor(style.rule);
        split.addView(vRule, new LinearLayout.LayoutParams(
                MaplUiKit.dp(this, 1), LinearLayout.LayoutParams.MATCH_PARENT));

        // Main directory view
        LinearLayout main = new LinearLayout(this);
        main.setOrientation(LinearLayout.VERTICAL);
        int mp = MaplUiKit.dp(this, 14);
        main.setPadding(mp, mp, mp, mp);

        LinearLayout navRow = new LinearLayout(this);
        navRow.setOrientation(LinearLayout.HORIZONTAL);
        Button upBtn = MaplUiKit.createPillButton(this, style, "Up", false);
        upBtn.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) {
                if (currentDir != null && currentDir.getParentFile() != null) {
                    currentDir = currentDir.getParentFile();
                    renderDir();
                }
            }
        });
        navRow.addView(upBtn);

        View gap = new View(this);
        navRow.addView(gap, new LinearLayout.LayoutParams(MaplUiKit.dp(this, 8), 1));

        EditText search = MaplUiKit.createInputField(this, style, "Filter this folder");
        search.addTextChangedListener(new TextWatcher() {
            @Override public void beforeTextChanged(CharSequence s, int a, int b, int c) {}
            @Override public void onTextChanged(CharSequence s, int a, int b, int c) {
                filterQuery = s.toString().trim().toLowerCase();
                renderDir();
            }
            @Override public void afterTextChanged(Editable s) {}
        });
        navRow.addView(search, new LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, 1f));
        main.addView(navRow);

        pathLabel = new TextView(this);
        pathLabel.setTypeface(MaplStyle.dmRegular());
        pathLabel.setTextSize(TypedValue.COMPLEX_UNIT_SP, 12);
        pathLabel.setTextColor(style.muted);
        pathLabel.setPadding(0, MaplUiKit.dp(this, 8), 0, MaplUiKit.dp(this, 8));
        main.addView(pathLabel);

        ScrollView scroll = new ScrollView(this);
        listBox = new LinearLayout(this);
        listBox.setOrientation(LinearLayout.VERTICAL);
        scroll.addView(listBox);
        main.addView(scroll, new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, 0, 1f));

        split.addView(main, new LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.MATCH_PARENT, 1f));
        root.addView(split, new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, 0, 1f));
        setContentView(root);
    }

    private void addPlace(LinearLayout sidebar, String name, final File target) {
        TextView tv = new TextView(this);
        tv.setText(name);
        tv.setTypeface(MaplStyle.dmMedium());
        tv.setTextSize(TypedValue.COMPLEX_UNIT_SP, 15);
        tv.setTextColor(style.ink);
        int p = MaplUiKit.dp(this, 10);
        tv.setPadding(p, p, p, p);
        tv.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) {
                if (!target.exists()) target.mkdirs();
                currentDir = target;
                renderDir();
            }
        });
        sidebar.addView(tv);
    }

    private void renderDir() {
        listBox.removeAllViews();
        if (currentDir == null) return;
        pathLabel.setText(currentDir.getAbsolutePath());
        File[] files = currentDir.listFiles();
        if (files == null) return;
        Arrays.sort(files, new Comparator<File>() {
            @Override public int compare(File a, File b) {
                if (a.isDirectory() != b.isDirectory()) return a.isDirectory() ? -1 : 1;
                return a.getName().compareToIgnoreCase(b.getName());
            }
        });
        for (final File f : files) {
            if (!showHidden && f.getName().startsWith(".")) continue;
            if (!filterQuery.isEmpty() && !f.getName().toLowerCase().contains(filterQuery)) continue;
            TextView row = new TextView(this);
            String prefix = f.isDirectory() ? "[Folder]  " : "";
            String size = f.isDirectory() ? "" : ("  (" + (f.length() / 1024L) + " KB)");
            row.setText(prefix + f.getName() + size);
            row.setTypeface(MaplStyle.dmMedium());
            row.setTextSize(TypedValue.COMPLEX_UNIT_SP, 15);
            row.setTextColor(style.ink);
            row.setBackground(MaplUiKit.cardDrawable(this, style.surface, style.rule, 11));
            int pad = MaplUiKit.dp(this, 12);
            row.setPadding(pad, pad, pad, pad);
            LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(
                    LinearLayout.LayoutParams.MATCH_PARENT, LinearLayout.LayoutParams.WRAP_CONTENT);
            lp.bottomMargin = MaplUiKit.dp(this, 6);
            row.setLayoutParams(lp);
            row.setOnClickListener(new View.OnClickListener() {
                @Override public void onClick(View v) {
                    if (f.isDirectory()) {
                        currentDir = f;
                        renderDir();
                    } else {
                        openWithSystem(f);
                    }
                }
            });
            listBox.addView(row);
        }
    }

    private void openWithSystem(File f) {
        String ext = MimeTypeMap.getFileExtensionFromUrl(Uri.fromFile(f).toString());
        String mime = ext != null ? MimeTypeMap.getSingleton().getMimeTypeFromExtension(ext.toLowerCase()) : null;
        if (mime == null) mime = "*/*";
        Intent view = new Intent(Intent.ACTION_VIEW);
        view.setDataAndType(Uri.fromFile(f), mime);
        try {
            startActivity(view);
        } catch (Exception e) {
            Toast.makeText(this, "No app available to open " + f.getName(), Toast.LENGTH_SHORT).show();
        }
    }
}

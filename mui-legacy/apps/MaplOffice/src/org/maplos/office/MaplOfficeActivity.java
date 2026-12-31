package org.maplos.office;

import android.app.Activity;
import android.content.BroadcastReceiver;
import android.net.Uri;
import android.os.Bundle;
import android.os.Environment;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.View;
import android.view.Window;
import android.widget.Button;
import android.widget.EditText;
import android.widget.HorizontalScrollView;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TableLayout;
import android.widget.TableRow;
import android.widget.TextView;
import android.widget.Toast;

import org.maplos.mui.ui.MaplStyle;
import org.maplos.mui.ui.MaplThemeManager;
import org.maplos.mui.ui.MaplUiKit;
import org.xmlpull.v1.XmlPullParser;
import org.xmlpull.v1.XmlPullParserFactory;

import java.io.BufferedReader;
import java.io.File;
import java.io.FileOutputStream;
import java.io.FileReader;
import java.io.InputStream;
import java.util.zip.ZipEntry;
import java.util.zip.ZipInputStream;

/**
 * mapl office — Lightweight document & spreadsheet suite for mUI legacy (API 17).
 * Supports editing plain text & Markdown, viewing CSV spreadsheets in a maple
 * grid, and reading OpenDocument Text (.odt) archives without external libraries.
 */
public class MaplOfficeActivity extends Activity {
    private MaplStyle style;
    private BroadcastReceiver themeReceiver;
    private EditText docEditor;
    private TableLayout csvGrid;
    private ScrollView editorScroll;
    private HorizontalScrollView sheetScroll;
    private File currentFile;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        requestWindowFeature(Window.FEATURE_NO_TITLE);
        style = MaplStyle.of(this);
        themeReceiver = MaplThemeManager.registerAutoRecreate(this);
        buildUi();

        Uri data = getIntent() != null ? getIntent().getData() : null;
        if (data != null && data.getPath() != null) {
            openFile(new File(data.getPath()));
        }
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

        LinearLayout bar = MaplUiKit.createToolbar(this, style, "office");
        View spacer = new View(this);
        bar.addView(spacer, new LinearLayout.LayoutParams(0, 1, 1f));

        Button saveBtn = MaplUiKit.createPillButton(this, style, "Save document", true);
        saveBtn.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) { saveCurrentDocument(); }
        });
        bar.addView(saveBtn);
        root.addView(bar);

        View rule = new View(this);
        rule.setBackgroundColor(style.rule);
        root.addView(rule, new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, MaplUiKit.dp(this, 1)));

        editorScroll = new ScrollView(this);
        docEditor = new EditText(this);
        docEditor.setBackgroundColor(style.paper);
        docEditor.setTextColor(style.ink);
        docEditor.setHintTextColor(style.muted);
        docEditor.setTypeface(MaplStyle.dmRegular());
        docEditor.setTextSize(TypedValue.COMPLEX_UNIT_SP, 16);
        docEditor.setGravity(Gravity.TOP | Gravity.START);
        int p = MaplUiKit.dp(this, 24);
        docEditor.setPadding(p, p, p, p);
        docEditor.setHint("Untitled document — write in Markdown or plain text, or open .odt / .csv from mapl files.");
        editorScroll.addView(docEditor, new ScrollView.LayoutParams(
                ScrollView.LayoutParams.MATCH_PARENT, ScrollView.LayoutParams.WRAP_CONTENT));
        root.addView(editorScroll, new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, 0, 1f));

        sheetScroll = new HorizontalScrollView(this);
        sheetScroll.setVisibility(View.GONE);
        csvGrid = new TableLayout(this);
        csvGrid.setPadding(p, p, p, p);
        sheetScroll.addView(csvGrid);
        root.addView(sheetScroll, new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, 0, 1f));

        setContentView(root);
    }

    private void openFile(File f) {
        currentFile = f;
        String lower = f.getName().toLowerCase();
        try {
            if (lower.endsWith(".odt")) {
                docEditor.setText(extractOdtText(getContentResolver().openInputStream(Uri.fromFile(f))));
                editorScroll.setVisibility(View.VISIBLE);
                sheetScroll.setVisibility(View.GONE);
            } else if (lower.endsWith(".csv")) {
                renderCsv(f);
                editorScroll.setVisibility(View.GONE);
                sheetScroll.setVisibility(View.VISIBLE);
            } else {
                StringBuilder sb = new StringBuilder();
                BufferedReader br = new BufferedReader(new FileReader(f));
                String line;
                while ((line = br.readLine()) != null) sb.append(line).append('\n');
                br.close();
                docEditor.setText(sb.toString());
                editorScroll.setVisibility(View.VISIBLE);
                sheetScroll.setVisibility(View.GONE);
            }
        } catch (Exception e) {
            Toast.makeText(this, "Could not open " + f.getName(), Toast.LENGTH_SHORT).show();
        }
    }

    private String extractOdtText(InputStream in) throws Exception {
        StringBuilder out = new StringBuilder();
        ZipInputStream zis = new ZipInputStream(in);
        ZipEntry entry;
        while ((entry = zis.getNextEntry()) != null) {
            if ("content.xml".equals(entry.getName())) {
                XmlPullParser parser = XmlPullParserFactory.newInstance().newPullParser();
                parser.setInput(zis, "UTF-8");
                int ev = parser.getEventType();
                while (ev != XmlPullParser.END_DOCUMENT) {
                    if (ev == XmlPullParser.TEXT) out.append(parser.getText());
                    else if (ev == XmlPullParser.END_TAG && ("p".equals(parser.getName()) || "h".equals(parser.getName()))) {
                        out.append("\n\n");
                    }
                    ev = parser.next();
                }
                break;
            }
        }
        zis.close();
        return out.toString().trim();
    }

    private void renderCsv(File f) throws Exception {
        csvGrid.removeAllViews();
        BufferedReader br = new BufferedReader(new FileReader(f));
        String line;
        int rowIdx = 0;
        while ((line = br.readLine()) != null) {
            TableRow tr = new TableRow(this);
            String[] cols = line.split(",");
            for (String c : cols) {
                TextView cell = new TextView(this);
                cell.setText(c.trim());
                cell.setTypeface(rowIdx == 0 ? MaplStyle.dmSemiBold() : MaplStyle.dmRegular());
                cell.setTextColor(rowIdx == 0 ? style.accentText : style.ink);
                cell.setBackground(MaplUiKit.cardDrawable(
                        this, rowIdx == 0 ? style.selected : style.surface, style.rule, 4));
                int cp = MaplUiKit.dp(this, 10);
                cell.setPadding(cp, cp, cp, cp);
                tr.addView(cell);
            }
            csvGrid.addView(tr);
            rowIdx++;
        }
        br.close();
    }

    private void saveCurrentDocument() {
        try {
            File target = currentFile;
            if (target == null) {
                File dir = new File(Environment.getExternalStorageDirectory(), "Documents");
                dir.mkdirs();
                target = new File(dir, "mapl-document.md");
                currentFile = target;
            }
            FileOutputStream fos = new FileOutputStream(target);
            fos.write(docEditor.getText().toString().getBytes("UTF-8"));
            fos.close();
            Toast.makeText(this, "Saved " + target.getName(), Toast.LENGTH_SHORT).show();
        } catch (Exception e) {
            Toast.makeText(this, "Could not save document", Toast.LENGTH_SHORT).show();
        }
    }
}

package org.maplos.office.calc;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.Intent;
import android.net.Uri;
import android.os.Bundle;
import android.os.Environment;
import android.text.TextUtils;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.KeyEvent;
import android.view.View;
import android.view.ViewGroup;
import android.view.inputmethod.EditorInfo;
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
import java.text.DecimalFormat;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Comparator;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.zip.CRC32;
import java.util.zip.ZipEntry;
import java.util.zip.ZipInputStream;
import java.util.zip.ZipOutputStream;

/**
 * mapl office calc legacy — Low-RAM mobile spreadsheet for Android 4.2.2 (API 17).
 * Features a recursive-descent formula engine (SUM, AVG, MIN, MAX, COUNT, ABS, ROUND, IF,
 * cell references & ranges), interactive 2D grid, currency/percent/decimal formats,
 * sorting, and real OpenDocument Spreadsheet (.ods) + CSV read/write.
 */
public class MaplOfficeCalcActivity extends Activity {
    private static final int FMT_AUTO = 0;
    private static final int FMT_CURRENCY = 1;
    private static final int FMT_PERCENT = 2;
    private static final int FMT_FIXED2 = 3;

    private MaplStyle style;
    private File sheetsDir;
    private File currentFile;
    private boolean dirty = false;

    private int numRows = 22;
    private int numCols = 8;
    private String[][] rawCells;
    private int[][] fmtCells;
    private boolean[][] boldCells;
    private TextView[][] cellViews;
    private int activeRow = 0;
    private int activeCol = 0;

    private TextView activeAddrBadge;
    private EditText formulaInput;
    private TextView statusBar;
    private TableLayout gridTable;

    private final DecimalFormat dfAuto = new DecimalFormat("0.####");
    private final DecimalFormat dfCurr = new DecimalFormat("$#,##0.00");
    private final DecimalFormat dfPct = new DecimalFormat("0.0%");
    private final DecimalFormat dfFixed = new DecimalFormat("#,##0.00");

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        style = MaplStyle.of(this);
        sheetsDir = resolveDir();
        initGrid(numRows, numCols);
        ensureStarterSheet();
        buildUi();

        Intent intent = getIntent();
        if (intent != null && intent.getData() != null) {
            openUri(intent.getData());
        } else {
            List<File> files = listSheets();
            if (!files.isEmpty()) openSheet(files.get(0));
            else createStarterBudget(new File(sheetsDir, "Monthly Budget.ods"));
        }
    }

    @Override
    protected void onPause() {
        super.onPause();
        if (dirty && currentFile != null) saveCurrentSheet(false);
    }

    private File resolveDir() {
        File ext = Environment.getExternalStorageDirectory();
        if (ext != null && Environment.MEDIA_MOUNTED.equals(Environment.getExternalStorageState())) {
            File dir = new File(ext, "Documents/mapl-office/Calc");
            if (dir.exists() || dir.mkdirs()) return dir;
        }
        File fb = new File(getFilesDir(), "calc");
        fb.mkdirs();
        return fb;
    }

    private void initGrid(int r, int c) {
        numRows = r;
        numCols = c;
        rawCells = new String[r][c];
        fmtCells = new int[r][c];
        boldCells = new boolean[r][c];
        for (int i = 0; i < r; i++) {
            for (int j = 0; j < c; j++) {
                rawCells[i][j] = "";
            }
        }
    }

    private void ensureStarterSheet() {
        if (!listSheets().isEmpty()) return;
        File f = new File(sheetsDir, "Monthly Budget.ods");
        createStarterBudget(f);
    }

    private void createStarterBudget(File target) {
        initGrid(22, 8);
        setSeed(0, 0, "Category", FMT_AUTO, true);
        setSeed(0, 1, "Planned", FMT_AUTO, true);
        setSeed(0, 2, "Actual", FMT_AUTO, true);
        setSeed(0, 3, "Variance", FMT_AUTO, true);
        setSeed(1, 0, "Housing", FMT_AUTO, false);
        setSeed(1, 1, "1450", FMT_CURRENCY, false);
        setSeed(1, 2, "1450", FMT_CURRENCY, false);
        setSeed(1, 3, "=B2-C2", FMT_CURRENCY, false);
        setSeed(2, 0, "Groceries", FMT_AUTO, false);
        setSeed(2, 1, "420", FMT_CURRENCY, false);
        setSeed(2, 2, "385.50", FMT_CURRENCY, false);
        setSeed(2, 3, "=B3-C3", FMT_CURRENCY, false);
        setSeed(3, 0, "Transit", FMT_AUTO, false);
        setSeed(3, 1, "135", FMT_CURRENCY, false);
        setSeed(3, 2, "120", FMT_CURRENCY, false);
        setSeed(3, 3, "=B4-C4", FMT_CURRENCY, false);
        setSeed(4, 0, "Utilities", FMT_AUTO, false);
        setSeed(4, 1, "160", FMT_CURRENCY, false);
        setSeed(4, 2, "152.25", FMT_CURRENCY, false);
        setSeed(4, 3, "=B5-C5", FMT_CURRENCY, false);
        setSeed(5, 0, "Total", FMT_AUTO, true);
        setSeed(5, 1, "=SUM(B2:B5)", FMT_CURRENCY, true);
        setSeed(5, 2, "=SUM(C2:C5)", FMT_CURRENCY, true);
        setSeed(5, 3, "=SUM(D2:D5)", FMT_CURRENCY, true);
        setSeed(7, 0, "Average item", FMT_AUTO, false);
        setSeed(7, 1, "=AVG(C2:C5)", FMT_CURRENCY, false);
        currentFile = target;
        try { writeOdtOrCsv(target); } catch (Exception ignored) {}
        dirty = false;
        if (gridTable != null) {
            rebuildGridViews();
            selectCell(5, 1);
            updateStatusBar();
        }
    }

    private void setSeed(int r, int c, String val, int fmt, boolean bold) {
        rawCells[r][c] = val;
        fmtCells[r][c] = fmt;
        boldCells[r][c] = bold;
    }

    private void buildUi() {
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setBackgroundColor(style.canvas);

        // Header bar
        LinearLayout top = MaplUiKit.createToolbar(this, style, "office calc legacy");
        View sp = new View(this);
        top.addView(sp, new LinearLayout.LayoutParams(0, 1, 1f));
        addTopBtn(top, "Sheets", false, new View.OnClickListener() { @Override public void onClick(View v) { showSheetPicker(); } });
        addTopBtn(top, "+ New", false, new View.OnClickListener() { @Override public void onClick(View v) { promptNewSheet(); } });
        addTopBtn(top, "Export", false, new View.OnClickListener() { @Override public void onClick(View v) { showExportMenu(); } });
        addTopBtn(top, "Save", true, new View.OnClickListener() { @Override public void onClick(View v) { saveCurrentSheet(true); } });
        root.addView(top);
        root.addView(makeRule());

        // Formula bar
        LinearLayout fBar = new LinearLayout(this);
        fBar.setOrientation(LinearLayout.HORIZONTAL);
        fBar.setGravity(Gravity.CENTER_VERTICAL);
        fBar.setBackgroundColor(style.panel);
        int p = MaplUiKit.dp(this, 8);
        fBar.setPadding(p, MaplUiKit.dp(this, 6), p, MaplUiKit.dp(this, 6));

        activeAddrBadge = new TextView(this);
        activeAddrBadge.setText("A1");
        activeAddrBadge.setTypeface(MaplStyle.dmSemiBold());
        activeAddrBadge.setTextColor(style.accentText);
        activeAddrBadge.setTextSize(TypedValue.COMPLEX_UNIT_SP, 14);
        activeAddrBadge.setGravity(Gravity.CENTER);
        activeAddrBadge.setBackground(MaplUiKit.cardDrawable(this, style.selected, style.rule, 8));
        activeAddrBadge.setPadding(MaplUiKit.dp(this, 10), MaplUiKit.dp(this, 7), MaplUiKit.dp(this, 10), MaplUiKit.dp(this, 7));
        LinearLayout.LayoutParams alp = new LinearLayout.LayoutParams(MaplUiKit.dp(this, 56), ViewGroup.LayoutParams.WRAP_CONTENT);
        alp.rightMargin = MaplUiKit.dp(this, 6);
        fBar.addView(activeAddrBadge, alp);

        addToolBtn(fBar, "fx", new View.OnClickListener() { @Override public void onClick(View v) { showFormulaHelper(); } });

        formulaInput = MaplUiKit.createInputField(this, style, "Value or formula (e.g. =SUM(B2:B5))");
        formulaInput.setSingleLine(true);
        formulaInput.setImeOptions(EditorInfo.IME_ACTION_DONE);
        formulaInput.setOnEditorActionListener(new TextView.OnEditorActionListener() {
            @Override public boolean onEditorAction(TextView v, int actionId, KeyEvent event) {
                if (actionId == EditorInfo.IME_ACTION_DONE || (event != null && event.getKeyCode() == KeyEvent.KEYCODE_ENTER)) {
                    commitFormulaBar();
                    if (activeRow + 1 < numRows) selectCell(activeRow + 1, activeCol);
                    return true;
                }
                return false;
            }
        });
        LinearLayout.LayoutParams flp = new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f);
        flp.rightMargin = MaplUiKit.dp(this, 6);
        fBar.addView(formulaInput, flp);

        Button applyBtn = MaplUiKit.createPillButton(this, style, "✓", true);
        applyBtn.setPadding(MaplUiKit.dp(this, 14), MaplUiKit.dp(this, 7), MaplUiKit.dp(this, 14), MaplUiKit.dp(this, 7));
        applyBtn.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) { commitFormulaBar(); }
        });
        fBar.addView(applyBtn);
        root.addView(fBar);

        // Compact format & structure strip
        HorizontalScrollView toolScroll = new HorizontalScrollView(this);
        toolScroll.setHorizontalScrollBarEnabled(false);
        toolScroll.setBackgroundColor(style.raised);
        LinearLayout toolBar = new LinearLayout(this);
        toolBar.setOrientation(LinearLayout.HORIZONTAL);
        toolBar.setGravity(Gravity.CENTER_VERTICAL);
        toolBar.setPadding(p, MaplUiKit.dp(this, 5), p, MaplUiKit.dp(this, 5));

        addToolBtn(toolBar, "B", new View.OnClickListener() { @Override public void onClick(View v) { toggleCellBold(); } });
        addToolBtn(toolBar, "$", new View.OnClickListener() { @Override public void onClick(View v) { setCellFormat(FMT_CURRENCY); } });
        addToolBtn(toolBar, "%", new View.OnClickListener() { @Override public void onClick(View v) { setCellFormat(FMT_PERCENT); } });
        addToolBtn(toolBar, ".00", new View.OnClickListener() { @Override public void onClick(View v) { setCellFormat(FMT_FIXED2); } });
        addToolBtn(toolBar, "Auto", new View.OnClickListener() { @Override public void onClick(View v) { setCellFormat(FMT_AUTO); } });
        addToolBtn(toolBar, "+ Row", new View.OnClickListener() { @Override public void onClick(View v) { addRow(); } });
        addToolBtn(toolBar, "+ Col", new View.OnClickListener() { @Override public void onClick(View v) { addCol(); } });
        addToolBtn(toolBar, "Sort A→Z", new View.OnClickListener() { @Override public void onClick(View v) { sortByActiveCol(); } });
        addToolBtn(toolBar, "Clear cell", new View.OnClickListener() { @Override public void onClick(View v) { clearActiveCell(); } });
        toolScroll.addView(toolBar);
        root.addView(toolScroll);
        root.addView(makeRule());

        // 2D scrollable spreadsheet grid
        ScrollView vScroll = new ScrollView(this);
        vScroll.setBackgroundColor(style.canvas);
        HorizontalScrollView hScroll = new HorizontalScrollView(this);
        gridTable = new TableLayout(this);
        gridTable.setBackgroundColor(style.rule);
        hScroll.addView(gridTable);
        vScroll.addView(hScroll);
        root.addView(vScroll, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, 0, 1f));
        root.addView(makeRule());

        // Status bar
        statusBar = new TextView(this);
        statusBar.setBackgroundColor(style.panel);
        statusBar.setTypeface(MaplStyle.dmRegular());
        statusBar.setTextColor(style.muted);
        statusBar.setTextSize(TypedValue.COMPLEX_UNIT_SP, 12);
        statusBar.setPadding(MaplUiKit.dp(this, 14), MaplUiKit.dp(this, 7), MaplUiKit.dp(this, 14), MaplUiKit.dp(this, 7));
        root.addView(statusBar);

        setContentView(root);
        rebuildGridViews();
    }

    private View makeRule() {
        View r = new View(this);
        r.setBackgroundColor(style.rule);
        r.setLayoutParams(new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, Math.max(1, MaplUiKit.dp(this, 1))));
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
        b.setTypeface(label.equals("B") ? MaplStyle.dmSemiBold() : MaplStyle.dmMedium());
        b.setTextSize(TypedValue.COMPLEX_UNIT_SP, 13);
        b.setTextColor(style.ink);
        b.setBackground(MaplUiKit.cardDrawable(this, style.surface, style.rule, 8));
        b.setPadding(MaplUiKit.dp(this, 10), MaplUiKit.dp(this, 4), MaplUiKit.dp(this, 10), MaplUiKit.dp(this, 4));
        b.setMinWidth(MaplUiKit.dp(this, 36));
        b.setMinHeight(MaplUiKit.dp(this, 30));
        b.setOnClickListener(l);
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        lp.rightMargin = MaplUiKit.dp(this, 6);
        bar.addView(b, lp);
    }

    private void rebuildGridViews() {
        gridTable.removeAllViews();
        cellViews = new TextView[numRows][numCols];
        int rowHdrW = MaplUiKit.dp(this, 44);
        int colW = MaplUiKit.dp(this, 112);
        int cellH = MaplUiKit.dp(this, 38);
        int gap = Math.max(1, MaplUiKit.dp(this, 1));

        // Column header row
        TableRow hdrRow = new TableRow(this);
        TextView corner = makeHeaderCell(" ", rowHdrW, cellH);
        hdrRow.addView(corner, cellLp(rowHdrW, cellH, gap));
        for (int c = 0; c < numCols; c++) {
            hdrRow.addView(makeHeaderCell(colName(c), colW, cellH), cellLp(colW, cellH, gap));
        }
        gridTable.addView(hdrRow);

        for (int r = 0; r < numRows; r++) {
            TableRow tr = new TableRow(this);
            tr.addView(makeHeaderCell(String.valueOf(r + 1), rowHdrW, cellH), cellLp(rowHdrW, cellH, gap));
            for (int c = 0; c < numCols; c++) {
                final int fr = r;
                final int fc = c;
                TextView tv = new TextView(this);
                tv.setTextSize(TypedValue.COMPLEX_UNIT_SP, 14);
                tv.setSingleLine(true);
                tv.setEllipsize(TextUtils.TruncateAt.END);
                tv.setPadding(MaplUiKit.dp(this, 8), 0, MaplUiKit.dp(this, 8), 0);
                tv.setOnClickListener(new View.OnClickListener() {
                    @Override public void onClick(View v) {
                        commitFormulaBar();
                        selectCell(fr, fc);
                    }
                });
                cellViews[r][c] = tv;
                tr.addView(tv, cellLp(colW, cellH, gap));
            }
            gridTable.addView(tr);
        }
        recalcAndRenderAll();
    }

    private TableRow.LayoutParams cellLp(int w, int h, int gap) {
        TableRow.LayoutParams lp = new TableRow.LayoutParams(w, h);
        lp.setMargins(0, 0, gap, gap);
        return lp;
    }

    private TextView makeHeaderCell(String txt, int w, int h) {
        TextView tv = new TextView(this);
        tv.setText(txt);
        tv.setTypeface(MaplStyle.dmSemiBold());
        tv.setTextColor(style.muted);
        tv.setTextSize(TypedValue.COMPLEX_UNIT_SP, 12);
        tv.setGravity(Gravity.CENTER);
        tv.setBackgroundColor(style.raised);
        return tv;
    }

    private void selectCell(int r, int c) {
        int prevR = activeRow;
        int prevC = activeCol;
        activeRow = Math.max(0, Math.min(numRows - 1, r));
        activeCol = Math.max(0, Math.min(numCols - 1, c));
        activeAddrBadge.setText(colName(activeCol) + (activeRow + 1));
        formulaInput.setText(rawCells[activeRow][activeCol]);
        formulaInput.setSelection(formulaInput.length());
        styleCellBackground(prevR, prevC);
        styleCellBackground(activeRow, activeCol);
        updateStatusBar();
    }

    private void styleCellBackground(int r, int c) {
        if (cellViews == null || r < 0 || r >= numRows || c < 0 || c >= numCols) return;
        TextView tv = cellViews[r][c];
        if (r == activeRow && c == activeCol) {
            tv.setBackground(MaplUiKit.cardDrawable(this, style.selected, style.accent, 0));
        } else {
            tv.setBackgroundColor((r % 2 == 0) ? style.paper : style.surface);
        }
    }

    private void commitFormulaBar() {
        if (activeRow < 0 || activeRow >= numRows || activeCol < 0 || activeCol >= numCols) return;
        String val = formulaInput.getText().toString();
        if (!val.equals(rawCells[activeRow][activeCol])) {
            rawCells[activeRow][activeCol] = val;
            dirty = true;
            recalcAndRenderAll();
            updateStatusBar();
        }
    }

    private void toggleCellBold() {
        boldCells[activeRow][activeCol] = !boldCells[activeRow][activeCol];
        dirty = true;
        recalcAndRenderAll();
    }

    private void setCellFormat(int fmt) {
        fmtCells[activeRow][activeCol] = fmt;
        dirty = true;
        recalcAndRenderAll();
    }

    private void clearActiveCell() {
        rawCells[activeRow][activeCol] = "";
        formulaInput.setText("");
        dirty = true;
        recalcAndRenderAll();
        updateStatusBar();
    }

    private void addRow() {
        commitFormulaBar();
        int nr = numRows + 1;
        String[][] nRaw = new String[nr][numCols];
        int[][] nFmt = new int[nr][numCols];
        boolean[][] nBold = new boolean[nr][numCols];
        for (int r = 0; r < numRows; r++) {
            System.arraycopy(rawCells[r], 0, nRaw[r], 0, numCols);
            System.arraycopy(fmtCells[r], 0, nFmt[r], 0, numCols);
            System.arraycopy(boldCells[r], 0, nBold[r], 0, numCols);
        }
        for (int c = 0; c < numCols; c++) nRaw[numRows][c] = "";
        rawCells = nRaw; fmtCells = nFmt; boldCells = nBold; numRows = nr;
        dirty = true;
        rebuildGridViews();
        selectCell(activeRow, activeCol);
    }

    private void addCol() {
        if (numCols >= 26) {
            Toast.makeText(this, "Maximum 26 columns (A–Z) for low-RAM mode", Toast.LENGTH_SHORT).show();
            return;
        }
        commitFormulaBar();
        int nc = numCols + 1;
        String[][] nRaw = new String[numRows][nc];
        int[][] nFmt = new int[numRows][nc];
        boolean[][] nBold = new boolean[numRows][nc];
        for (int r = 0; r < numRows; r++) {
            System.arraycopy(rawCells[r], 0, nRaw[r], 0, numCols);
            System.arraycopy(fmtCells[r], 0, nFmt[r], 0, numCols);
            System.arraycopy(boldCells[r], 0, nBold[r], 0, numCols);
            nRaw[r][numCols] = "";
        }
        rawCells = nRaw; fmtCells = nFmt; boldCells = nBold; numCols = nc;
        dirty = true;
        rebuildGridViews();
        selectCell(activeRow, activeCol);
    }

    private void sortByActiveCol() {
        commitFormulaBar();
        // Sort non-empty data rows below row 0 (preserving header row 0)
        List<Integer> dataRows = new ArrayList<Integer>();
        for (int r = 1; r < numRows; r++) {
            boolean any = false;
            for (int c = 0; c < numCols; c++) {
                if (!rawCells[r][c].trim().isEmpty()) { any = true; break; }
            }
            if (any) dataRows.add(r);
        }
        if (dataRows.size() < 2) return;
        final int sortCol = activeCol;
        final Map<Integer, String> keys = new HashMap<Integer, String>();
        for (int r : dataRows) keys.put(r, evalDisplay(r, sortCol, new HashSet<String>()));
        Integer[] order = dataRows.toArray(new Integer[dataRows.size()]);
        Arrays.sort(order, new Comparator<Integer>() {
            @Override public int compare(Integer a, Integer b) {
                String sa = keys.get(a);
                String sb = keys.get(b);
                Double da = tryParseDouble(sa);
                Double db = tryParseDouble(sb);
                if (da != null && db != null) return Double.compare(da, db);
                return sa.compareToIgnoreCase(sb);
            }
        });
        String[][] copyRaw = new String[order.length][numCols];
        int[][] copyFmt = new int[order.length][numCols];
        boolean[][] copyBold = new boolean[order.length][numCols];
        for (int i = 0; i < order.length; i++) {
            int src = order[i];
            System.arraycopy(rawCells[src], 0, copyRaw[i], 0, numCols);
            System.arraycopy(fmtCells[src], 0, copyFmt[i], 0, numCols);
            System.arraycopy(boldCells[src], 0, copyBold[i], 0, numCols);
        }
        for (int i = 0; i < order.length; i++) {
            int dst = dataRows.get(i);
            rawCells[dst] = copyRaw[i];
            fmtCells[dst] = copyFmt[i];
            boldCells[dst] = copyBold[i];
        }
        dirty = true;
        recalcAndRenderAll();
        Toast.makeText(this, "Sorted by column " + colName(sortCol), Toast.LENGTH_SHORT).show();
    }

    private void showFormulaHelper() {
        final String col = colName(activeCol);
        final String[] templates = new String[] {
                "=SUM(" + col + "2:" + col + Math.max(2, activeRow) + ")",
                "=AVG(" + col + "2:" + col + Math.max(2, activeRow) + ")",
                "=MIN(" + col + "2:" + col + Math.max(2, activeRow) + ")",
                "=MAX(" + col + "2:" + col + Math.max(2, activeRow) + ")",
                "=COUNT(" + col + "2:" + col + Math.max(2, activeRow) + ")",
                "=ROUND(A2*B2, 2)",
                "=IF(B2>C2, B2-C2, 0)"
        };
        new AlertDialog.Builder(this)
                .setTitle("Insert function into " + colName(activeCol) + (activeRow + 1))
                .setItems(templates, new android.content.DialogInterface.OnClickListener() {
                    @Override public void onClick(android.content.DialogInterface d, int w) {
                        formulaInput.setText(templates[w]);
                        formulaInput.setSelection(formulaInput.length());
                        formulaInput.requestFocus();
                    }
                }).show();
    }

    // ---- Formula Engine ----

    private void recalcAndRenderAll() {
        for (int r = 0; r < numRows; r++) {
            for (int c = 0; c < numCols; c++) {
                TextView tv = cellViews[r][c];
                String raw = rawCells[r][c];
                String disp = evalDisplay(r, c, new HashSet<String>());
                Double numVal = evalNumeric(r, c, new HashSet<String>());
                if (numVal != null && !disp.startsWith("#")) {
                    if (fmtCells[r][c] == FMT_CURRENCY) disp = dfCurr.format(numVal);
                    else if (fmtCells[r][c] == FMT_PERCENT) disp = dfPct.format(numVal);
                    else if (fmtCells[r][c] == FMT_FIXED2) disp = dfFixed.format(numVal);
                    else disp = dfAuto.format(numVal);
                    tv.setGravity(Gravity.CENTER_VERTICAL | Gravity.RIGHT);
                } else {
                    tv.setGravity(Gravity.CENTER_VERTICAL | Gravity.LEFT);
                }
                tv.setText(disp);
                tv.setTypeface(boldCells[r][c] ? MaplStyle.dmSemiBold() : MaplStyle.dmRegular());
                tv.setTextColor(disp.startsWith("#") ? style.accent : style.ink);
                styleCellBackground(r, c);
            }
        }
    }

    private String evalDisplay(int r, int c, Set<String> visiting) {
        String raw = rawCells[r][c];
        if (raw == null || raw.isEmpty()) return "";
        if (!raw.startsWith("=")) return raw;
        String key = r + ":" + c;
        if (!visiting.add(key)) return "#CYCLE!";
        try {
            double val = evalExpr(raw.substring(1).trim(), visiting);
            return dfAuto.format(val);
        } catch (Exception e) {
            return "#ERR!";
        } finally {
            visiting.remove(key);
        }
    }

    private Double evalNumeric(int r, int c, Set<String> visiting) {
        String raw = rawCells[r][c];
        if (raw == null || raw.trim().isEmpty()) return null;
        if (!raw.startsWith("=")) return tryParseDouble(raw);
        String key = r + ":" + c;
        if (!visiting.add(key)) return null;
        try {
            return evalExpr(raw.substring(1).trim(), visiting);
        } catch (Exception e) {
            return null;
        } finally {
            visiting.remove(key);
        }
    }

    private double evalExpr(String expr, Set<String> visiting) {
        FormulaParser p = new FormulaParser(expr, visiting);
        double res = p.parseExpression();
        if (Double.isNaN(res) || Double.isInfinite(res)) throw new IllegalArgumentException("NaN");
        return res;
    }

    private final class FormulaParser {
        private final String s;
        private final Set<String> visiting;
        private int pos = 0;

        FormulaParser(String s, Set<String> visiting) {
            this.s = s;
            this.visiting = visiting;
        }

        private void skipWs() { while (pos < s.length() && Character.isWhitespace(s.charAt(pos))) pos++; }
        private boolean eat(char ch) { skipWs(); if (pos < s.length() && s.charAt(pos) == ch) { pos++; return true; } return false; }

        double parseExpression() {
            double x = parseTerm();
            for (;;) {
                if (eat('+')) x += parseTerm();
                else if (eat('-')) x -= parseTerm();
                else return x;
            }
        }

        private double parseTerm() {
            double x = parsePower();
            for (;;) {
                if (eat('*')) x *= parsePower();
                else if (eat('/')) {
                    double d = parsePower();
                    if (d == 0.0) throw new ArithmeticException("/0");
                    x /= d;
                } else return x;
            }
        }

        private double parsePower() {
            double x = parseUnary();
            if (eat('^')) x = Math.pow(x, parsePower());
            return x;
        }

        private double parseUnary() {
            if (eat('+')) return parseUnary();
            if (eat('-')) return -parseUnary();
            return parsePrimary();
        }

        private double parsePrimary() {
            skipWs();
            if (eat('(')) {
                double x = parseExpression();
                eat(')');
                return x;
            }
            int start = pos;
            if (pos < s.length() && (Character.isDigit(s.charAt(pos)) || s.charAt(pos) == '.')) {
                while (pos < s.length() && (Character.isDigit(s.charAt(pos)) || s.charAt(pos) == '.')) pos++;
                return Double.parseDouble(s.substring(start, pos));
            }
            if (pos < s.length() && Character.isLetter(s.charAt(pos))) {
                while (pos < s.length() && (Character.isLetterOrDigit(s.charAt(pos)) || s.charAt(pos) == '_')) pos++;
                String ident = s.substring(start, pos).toUpperCase(Locale.US);
                skipWs();
                if (pos < s.length() && s.charAt(pos) == '(') {
                    pos++;
                    List<String> argExprs = readArgStrings();
                    return evalFunc(ident, argExprs);
                }
                int[] rc = parseCellRef(ident);
                if (rc == null) throw new IllegalArgumentException("Bad ref " + ident);
                Double v = evalNumeric(rc[0], rc[1], visiting);
                return v != null ? v : 0.0;
            }
            throw new IllegalArgumentException("Unexpected token");
        }

        private List<String> readArgStrings() {
            List<String> args = new ArrayList<String>();
            int depth = 0;
            int argStart = pos;
            while (pos < s.length()) {
                char c = s.charAt(pos);
                if (c == '(') depth++;
                else if (c == ')') {
                    if (depth == 0) {
                        String tail = s.substring(argStart, pos).trim();
                        if (!tail.isEmpty()) args.add(tail);
                        pos++;
                        return args;
                    }
                    depth--;
                } else if (c == ',' && depth == 0) {
                    args.add(s.substring(argStart, pos).trim());
                    argStart = pos + 1;
                }
                pos++;
            }
            throw new IllegalArgumentException("Unclosed (");
        }

        private List<Double> expandArgs(List<String> args) {
            List<Double> vals = new ArrayList<Double>();
            for (String a : args) {
                if (a.contains(":")) {
                    String[] parts = a.split(":");
                    int[] p1 = parseCellRef(parts[0].trim().toUpperCase(Locale.US));
                    int[] p2 = parseCellRef(parts[1].trim().toUpperCase(Locale.US));
                    if (p1 == null || p2 == null) throw new IllegalArgumentException("Bad range");
                    int r1 = Math.min(p1[0], p2[0]), r2 = Math.max(p1[0], p2[0]);
                    int c1 = Math.min(p1[1], p2[1]), c2 = Math.max(p1[1], p2[1]);
                    for (int r = r1; r <= r2; r++) {
                        for (int c = c1; c <= c2; c++) {
                            Double v = evalNumeric(r, c, visiting);
                            if (v != null) vals.add(v);
                        }
                    }
                } else {
                    vals.add(evalExpr(a, visiting));
                }
            }
            return vals;
        }

        private double evalFunc(String fn, List<String> args) {
            if ("IF".equals(fn) && args.size() >= 3) {
                boolean cond = evalCondition(args.get(0));
                return evalExpr(cond ? args.get(1) : args.get(2), visiting);
            }
            List<Double> vals = expandArgs(args);
            if ("SUM".equals(fn)) {
                double sum = 0; for (double v : vals) sum += v; return sum;
            } else if ("AVG".equals(fn) || "AVERAGE".equals(fn)) {
                if (vals.isEmpty()) return 0;
                double sum = 0; for (double v : vals) sum += v; return sum / vals.size();
            } else if ("MIN".equals(fn)) {
                if (vals.isEmpty()) return 0;
                double m = vals.get(0); for (double v : vals) if (v < m) m = v; return m;
            } else if ("MAX".equals(fn)) {
                if (vals.isEmpty()) return 0;
                double m = vals.get(0); for (double v : vals) if (v > m) m = v; return m;
            } else if ("COUNT".equals(fn)) {
                return vals.size();
            } else if ("ABS".equals(fn) && !vals.isEmpty()) {
                return Math.abs(vals.get(0));
            } else if ("ROUND".equals(fn) && !vals.isEmpty()) {
                int dec = vals.size() > 1 ? (int) Math.round(vals.get(1)) : 0;
                double p = Math.pow(10, dec);
                return Math.round(vals.get(0) * p) / p;
            }
            throw new IllegalArgumentException("Unknown fn " + fn);
        }

        private boolean evalCondition(String cond) {
            String[] ops = new String[] { ">=", "<=", "!=", "<>", "=", ">", "<" };
            for (String op : ops) {
                int idx = cond.indexOf(op);
                if (idx > 0) {
                    double l = evalExpr(cond.substring(0, idx), visiting);
                    double r = evalExpr(cond.substring(idx + op.length()), visiting);
                    if (">=".equals(op)) return l >= r;
                    if ("<=".equals(op)) return l <= r;
                    if ("!=".equals(op) || "<>".equals(op)) return Math.abs(l - r) > 1e-9;
                    if ("=".equals(op)) return Math.abs(l - r) <= 1e-9;
                    if (">".equals(op)) return l > r;
                    if ("<".equals(op)) return l < r;
                }
            }
            return evalExpr(cond, visiting) != 0.0;
        }
    }

    private int[] parseCellRef(String ref) {
        if (ref.length() < 2) return null;
        char colCh = ref.charAt(0);
        if (colCh < 'A' || colCh > 'Z') return null;
        int col = colCh - 'A';
        try {
            int row = Integer.parseInt(ref.substring(1)) - 1;
            if (row < 0 || row >= numRows || col < 0 || col >= numCols) return null;
            return new int[] { row, col };
        } catch (NumberFormatException e) {
            return null;
        }
    }

    private static String colName(int c) {
        return String.valueOf((char) ('A' + c));
    }

    private static Double tryParseDouble(String s) {
        if (s == null) return null;
        String t = s.trim().replace("$", "").replace(",", "");
        boolean pct = t.endsWith("%");
        if (pct) t = t.substring(0, t.length() - 1).trim();
        if (t.isEmpty()) return null;
        try {
            double v = Double.parseDouble(t);
            return pct ? v / 100.0 : v;
        } catch (NumberFormatException e) {
            return null;
        }
    }

    // ---- File Manager & ODS/CSV I/O ----

    private List<File> listSheets() {
        File[] arr = sheetsDir.listFiles();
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
                if (f.isFile() && (n.endsWith(".ods") || n.endsWith(".csv") || n.endsWith(".tsv"))) out.add(f);
            }
        }
        return out;
    }

    private void showSheetPicker() {
        final List<File> files = listSheets();
        String[] labels = new String[files.size()];
        for (int i = 0; i < files.size(); i++) labels[i] = files.get(i).getName();
        new AlertDialog.Builder(this)
                .setTitle("Open spreadsheet (" + files.size() + ")")
                .setItems(labels, new android.content.DialogInterface.OnClickListener() {
                    @Override public void onClick(android.content.DialogInterface d, int w) {
                        commitFormulaBar();
                        if (dirty && currentFile != null) saveCurrentSheet(false);
                        openSheet(files.get(w));
                    }
                })
                .setNegativeButton("Cancel", null)
                .show();
    }

    private void promptNewSheet() {
        final EditText input = MaplUiKit.createInputField(this, style, "Spreadsheet name");
        input.setSingleLine(true);
        new AlertDialog.Builder(this)
                .setTitle("New Calc spreadsheet (.ods)")
                .setView(input)
                .setPositiveButton("Blank sheet", new android.content.DialogInterface.OnClickListener() {
                    @Override public void onClick(android.content.DialogInterface d, int w) {
                        commitFormulaBar();
                        if (dirty && currentFile != null) saveCurrentSheet(false);
                        String name = input.getText().toString().trim().replaceAll("[^a-zA-Z0-9 _.-]", "");
                        if (name.isEmpty()) name = "Sheet " + (listSheets().size() + 1);
                        initGrid(22, 8);
                        currentFile = new File(sheetsDir, name + ".ods");
                        saveCurrentSheet(false);
                        rebuildGridViews();
                        selectCell(0, 0);
                    }
                })
                .setNeutralButton("Budget template", new android.content.DialogInterface.OnClickListener() {
                    @Override public void onClick(android.content.DialogInterface d, int w) {
                        String name = input.getText().toString().trim().replaceAll("[^a-zA-Z0-9 _.-]", "");
                        if (name.isEmpty()) name = "Budget " + (listSheets().size() + 1);
                        createStarterBudget(new File(sheetsDir, name + ".ods"));
                    }
                })
                .setNegativeButton("Cancel", null)
                .show();
    }

    private void openUri(Uri uri) {
        if ("file".equals(uri.getScheme()) && uri.getPath() != null) {
            openSheet(new File(uri.getPath()));
        }
    }

    private void openSheet(File f) {
        currentFile = f;
        initGrid(22, 8);
        try {
            if (f.getName().toLowerCase(Locale.US).endsWith(".ods")) readOds(f);
            else readCsv(f);
        } catch (Exception e) {
            Toast.makeText(this, "Open error: " + e.getMessage(), Toast.LENGTH_SHORT).show();
        }
        dirty = false;
        rebuildGridViews();
        selectCell(0, 0);
        updateStatusBar();
    }

    private void saveCurrentSheet(boolean showToast) {
        commitFormulaBar();
        if (currentFile == null) currentFile = new File(sheetsDir, "Untitled.ods");
        try {
            writeOdtOrCsv(currentFile);
            dirty = false;
            updateStatusBar();
            if (showToast) Toast.makeText(this, "Saved " + currentFile.getName(), Toast.LENGTH_SHORT).show();
        } catch (Exception e) {
            Toast.makeText(this, "Save error: " + e.getMessage(), Toast.LENGTH_SHORT).show();
        }
    }

    private void showExportMenu() {
        String[] items = new String[] { "Export CSV (.csv)", "Share CSV text" };
        new AlertDialog.Builder(this)
                .setTitle("Export spreadsheet")
                .setItems(items, new android.content.DialogInterface.OnClickListener() {
                    @Override public void onClick(android.content.DialogInterface d, int w) {
                        saveCurrentSheet(false);
                        String csv = buildCsvString();
                        if (w == 0) {
                            String base = currentFile != null ? currentFile.getName().replaceAll("\\.[^.]+$", "") : "sheet";
                            File out = new File(sheetsDir, base + ".csv");
                            try {
                                FileOutputStream fos = new FileOutputStream(out);
                                fos.write(csv.getBytes("UTF-8"));
                                fos.close();
                                Toast.makeText(MaplOfficeCalcActivity.this, "Exported " + out.getName(), Toast.LENGTH_SHORT).show();
                            } catch (Exception e) {
                                Toast.makeText(MaplOfficeCalcActivity.this, "Export error: " + e.getMessage(), Toast.LENGTH_SHORT).show();
                            }
                        } else {
                            Intent share = new Intent(Intent.ACTION_SEND);
                            share.setType("text/plain");
                            share.putExtra(Intent.EXTRA_TEXT, csv);
                            startActivity(Intent.createChooser(share, "Share CSV"));
                        }
                    }
                }).show();
    }

    private void updateStatusBar() {
        String fname = currentFile != null ? currentFile.getName() : "unsaved";
        String disp = evalDisplay(activeRow, activeCol, new HashSet<String>());
        statusBar.setText(fname + (dirty ? " *" : " (saved)") + "   ·   "
                + colName(activeCol) + (activeRow + 1) + " = " + (disp.isEmpty() ? "(empty)" : disp)
                + "   ·   " + numRows + "×" + numCols);
    }

    private void readCsv(File file) throws Exception {
        byte[] data = readAll(new FileInputStream(file));
        String[] lines = new String(data, "UTF-8").split("\\r?\\n");
        int rows = Math.max(22, lines.length + 4);
        int cols = 8;
        List<List<String>> parsed = new ArrayList<List<String>>();
        for (String line : lines) {
            List<String> row = parseCsvLine(line);
            if (row.size() > cols) cols = Math.min(26, row.size());
            parsed.add(row);
        }
        initGrid(rows, cols);
        for (int r = 0; r < parsed.size(); r++) {
            List<String> row = parsed.get(r);
            for (int c = 0; c < Math.min(cols, row.size()); c++) {
                rawCells[r][c] = row.get(c);
                if (r == 0 && !row.get(c).isEmpty()) boldCells[r][c] = true;
            }
        }
    }

    private static List<String> parseCsvLine(String line) {
        List<String> out = new ArrayList<String>();
        StringBuilder cur = new StringBuilder();
        boolean inQ = false;
        for (int i = 0; i < line.length(); i++) {
            char ch = line.charAt(i);
            if (ch == '"') {
                if (inQ && i + 1 < line.length() && line.charAt(i + 1) == '"') { cur.append('"'); i++; }
                else inQ = !inQ;
            } else if (ch == ',' && !inQ) {
                out.add(cur.toString());
                cur.setLength(0);
            } else {
                cur.append(ch);
            }
        }
        out.add(cur.toString());
        return out;
    }

    private String buildCsvString() {
        int maxR = 0, maxC = 0;
        for (int r = 0; r < numRows; r++) {
            for (int c = 0; c < numCols; c++) {
                if (!rawCells[r][c].isEmpty()) { maxR = Math.max(maxR, r); maxC = Math.max(maxC, c); }
            }
        }
        StringBuilder sb = new StringBuilder();
        for (int r = 0; r <= maxR; r++) {
            for (int c = 0; c <= maxC; c++) {
                if (c > 0) sb.append(',');
                String v = evalDisplay(r, c, new HashSet<String>());
                if (v.contains(",") || v.contains("\"") || v.contains("\n")) {
                    sb.append('"').append(v.replace("\"", "\"\"")).append('"');
                } else {
                    sb.append(v);
                }
            }
            sb.append('\n');
        }
        return sb.toString();
    }

    private void readOds(File file) throws Exception {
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
        if (xml == null) return;
        XmlPullParser p = XmlPullParserFactory.newInstance().newPullParser();
        p.setInput(new StringReader(xml));
        int r = -1, c = 0;
        StringBuilder cellText = new StringBuilder();
        boolean inP = false;
        String curFormula = null;
        int curFmt = FMT_AUTO;
        boolean curBold = false;
        int ev = p.getEventType();
        while (ev != XmlPullParser.END_DOCUMENT) {
            if (ev == XmlPullParser.START_TAG) {
                String tag = p.getName();
                if ("table:table-row".equals(tag)) {
                    r++;
                    c = 0;
                } else if ("table:table-cell".equals(tag)) {
                    cellText.setLength(0);
                    curFormula = p.getAttributeValue(null, "table:formula");
                    if (curFormula != null && curFormula.startsWith("of:")) curFormula = curFormula.substring(3);
                    String vt = p.getAttributeValue(null, "office:value-type");
                    curFmt = "currency".equals(vt) ? FMT_CURRENCY : ("percentage".equals(vt) ? FMT_PERCENT : FMT_AUTO);
                    String st = p.getAttributeValue(null, "table:style-name");
                    curBold = st != null && st.contains("BOLD");
                } else if ("text:p".equals(tag)) {
                    inP = true;
                }
            } else if (ev == XmlPullParser.TEXT && inP) {
                cellText.append(p.getText());
            } else if (ev == XmlPullParser.END_TAG) {
                String tag = p.getName();
                if ("text:p".equals(tag)) {
                    inP = false;
                } else if ("table:table-cell".equals(tag)) {
                    if (r >= 0 && r < numRows && c >= 0 && c < numCols) {
                        rawCells[r][c] = (curFormula != null && curFormula.startsWith("=")) ? curFormula : cellText.toString();
                        fmtCells[r][c] = curFmt;
                        boldCells[r][c] = curBold;
                    }
                    c++;
                }
            }
            ev = p.next();
        }
    }

    private void writeOdtOrCsv(File file) throws Exception {
        if (!file.getName().toLowerCase(Locale.US).endsWith(".ods")) {
            FileOutputStream fos = new FileOutputStream(file);
            fos.write(buildCsvString().getBytes("UTF-8"));
            fos.close();
            return;
        }
        StringBuilder rowsXml = new StringBuilder();
        for (int r = 0; r < numRows; r++) {
            rowsXml.append("<table:table-row>");
            for (int c = 0; c < numCols; c++) {
                String raw = rawCells[r][c];
                String disp = evalDisplay(r, c, new HashSet<String>());
                Double num = evalNumeric(r, c, new HashSet<String>());
                rowsXml.append("<table:table-cell");
                if (boldCells[r][c]) rowsXml.append(" table:style-name=\"CE_BOLD\"");
                if (raw.startsWith("=")) rowsXml.append(" table:formula=\"of:").append(xmlEsc(raw)).append("\"");
                if (num != null) {
                    String vt = (fmtCells[r][c] == FMT_CURRENCY) ? "currency" : (fmtCells[r][c] == FMT_PERCENT ? "percentage" : "float");
                    rowsXml.append(" office:value-type=\"").append(vt).append("\" office:value=\"").append(num).append("\"");
                } else if (!raw.isEmpty()) {
                    rowsXml.append(" office:value-type=\"string\"");
                }
                rowsXml.append(">");
                if (!disp.isEmpty()) rowsXml.append("<text:p>").append(xmlEsc(disp)).append("</text:p>");
                rowsXml.append("</table:table-cell>");
            }
            rowsXml.append("</table:table-row>\n");
        }
        String contentXml = "<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n"
                + "<office:document-content xmlns:office=\"urn:oasis:names:tc:opendocument:xmlns:office:1.0\""
                + " xmlns:table=\"urn:oasis:names:tc:opendocument:xmlns:table:1.0\""
                + " xmlns:text=\"urn:oasis:names:tc:opendocument:xmlns:text:1.0\""
                + " xmlns:style=\"urn:oasis:names:tc:opendocument:xmlns:style:1.0\""
                + " xmlns:fo=\"urn:oasis:names:tc:opendocument:xmlns:xsl-fo-compatible:1.0\" office:version=\"1.2\">"
                + "<office:automatic-styles><style:style style:name=\"CE_BOLD\" style:family=\"table-cell\"><style:text-properties fo:font-weight=\"bold\"/></style:style></office:automatic-styles>"
                + "<office:body><office:spreadsheet><table:table table:name=\"Sheet1\">\n"
                + rowsXml.toString() + "</table:table></office:spreadsheet></office:body></office:document-content>";
        String manifestXml = "<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n"
                + "<manifest:manifest xmlns:manifest=\"urn:oasis:names:tc:opendocument:xmlns:manifest:1.0\" manifest:version=\"1.2\">"
                + "<manifest:file-entry manifest:full-path=\"/\" manifest:media-type=\"application/vnd.oasis.opendocument.spreadsheet\"/>"
                + "<manifest:file-entry manifest:full-path=\"content.xml\" manifest:media-type=\"text/xml\"/>"
                + "</manifest:manifest>";

        ZipOutputStream zos = new ZipOutputStream(new FileOutputStream(file));
        try {
            byte[] mime = "application/vnd.oasis.opendocument.spreadsheet".getBytes("UTF-8");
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

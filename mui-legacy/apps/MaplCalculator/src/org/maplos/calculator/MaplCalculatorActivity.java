package org.maplos.calculator;

import android.app.Activity;
import android.content.BroadcastReceiver;
import android.os.Bundle;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.View;
import android.view.Window;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.TextView;

import org.maplos.mui.ui.MaplStyle;
import org.maplos.mui.ui.MaplThemeManager;
import org.maplos.mui.ui.MaplUiKit;

/** mapl calculator — Warm tactile calculator replacing AOSP Calculator. */
public class MaplCalculatorActivity extends Activity {
    private MaplStyle style;
    private BroadcastReceiver themeReceiver;
    private TextView display;
    private double accumulator = 0;
    private String pendingOp = "";
    private boolean clearOnDigit = true;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        requestWindowFeature(Window.FEATURE_NO_TITLE);
        style = MaplStyle.of(this);
        themeReceiver = MaplThemeManager.registerAutoRecreate(this);

        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setBackgroundColor(style.canvas);
        root.addView(MaplUiKit.createToolbar(this, style, "calculator"));

        display = new TextView(this);
        display.setText("0");
        display.setTypeface(MaplStyle.frauncesSemiBold());
        display.setTextSize(TypedValue.COMPLEX_UNIT_SP, 48);
        display.setTextColor(style.ink);
        display.setGravity(Gravity.END | Gravity.CENTER_VERTICAL);
        int p = MaplUiKit.dp(this, 22);
        display.setPadding(p, p, p, p);
        display.setBackgroundColor(style.paper);
        root.addView(display, new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, MaplUiKit.dp(this, 110)));

        String[][] rows = {
                {"7", "8", "9", "÷"},
                {"4", "5", "6", "×"},
                {"1", "2", "3", "−"},
                {"C", "0", ".", "+"},
                {"="}
        };
        LinearLayout pad = new LinearLayout(this);
        pad.setOrientation(LinearLayout.VERTICAL);
        pad.setPadding(p, p, p, p);

        for (String[] r : rows) {
            LinearLayout row = new LinearLayout(this);
            row.setOrientation(LinearLayout.HORIZONTAL);
            for (final String key : r) {
                boolean accent = "=".equals(key);
                Button b = MaplUiKit.createPillButton(this, style, key, accent);
                b.setTextSize(TypedValue.COMPLEX_UNIT_SP, 22);
                b.setOnClickListener(new View.OnClickListener() {
                    @Override public void onClick(View v) { onKey(key); }
                });
                LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(
                        0, MaplUiKit.dp(this, 62), 1f);
                lp.setMargins(MaplUiKit.dp(this, 5), MaplUiKit.dp(this, 5),
                        MaplUiKit.dp(this, 5), MaplUiKit.dp(this, 5));
                row.addView(b, lp);
            }
            pad.addView(row);
        }
        root.addView(pad, new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, 0, 1f));
        setContentView(root);
    }

    private void onKey(String k) {
        if ("C".equals(k)) {
            accumulator = 0; pendingOp = ""; clearOnDigit = true; display.setText("0");
        } else if ("+".equals(k) || "−".equals(k) || "×".equals(k) || "÷".equals(k)) {
            compute(); pendingOp = k; clearOnDigit = true;
        } else if ("=".equals(k)) {
            compute(); pendingOp = ""; clearOnDigit = true;
        } else {
            String cur = clearOnDigit ? "" : display.getText().toString();
            if (".".equals(k) && cur.contains(".")) return;
            display.setText(cur + k);
            clearOnDigit = false;
        }
    }

    private void compute() {
        double val;
        try { val = Double.parseDouble(display.getText().toString()); }
        catch (NumberFormatException e) { return; }
        if ("+".equals(pendingOp)) accumulator += val;
        else if ("−".equals(pendingOp)) accumulator -= val;
        else if ("×".equals(pendingOp)) accumulator *= val;
        else if ("÷".equals(pendingOp)) accumulator = (val == 0 ? 0 : accumulator / val);
        else accumulator = val;
        String text = (accumulator == (long) accumulator)
                ? String.valueOf((long) accumulator) : String.valueOf(accumulator);
        display.setText(text);
    }

    @Override
    protected void onDestroy() {
        if (themeReceiver != null) unregisterReceiver(themeReceiver);
        super.onDestroy();
    }
}

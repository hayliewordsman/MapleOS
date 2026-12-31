package org.maplos.calculator;

import android.app.Activity;
import android.content.BroadcastReceiver;
import android.graphics.drawable.ColorDrawable;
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

import java.text.DecimalFormat;

/**
 * mapl calculator — Expression & scientific calculator for mUI legacy (API 17).
 * Supports chained expressions, parentheses, %, √, ^, ±, backspace, history line,
 * and Fraunces/DM Sans typography in Light & Dark maple.
 */
public class MaplCalculatorActivity extends Activity {
    private MaplStyle style;
    private BroadcastReceiver themeReceiver;
    private TextView historyView;
    private TextView display;
    private String expr = "";
    private final DecimalFormat fmt = new DecimalFormat("0.##########");

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        requestWindowFeature(Window.FEATURE_NO_TITLE);
        style = MaplStyle.of(this);
        getWindow().setBackgroundDrawable(new ColorDrawable(style.canvas));
        themeReceiver = MaplThemeManager.registerAutoRecreate(this);

        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setBackgroundColor(style.canvas);
        root.addView(MaplUiKit.createToolbar(this, style, "calculator"));

        View topRule = new View(this);
        topRule.setBackgroundColor(style.rule);
        root.addView(topRule, new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, MaplUiKit.dp(this, 1)));

        LinearLayout screen = new LinearLayout(this);
        screen.setOrientation(LinearLayout.VERTICAL);
        screen.setBackgroundColor(style.paper);
        int sp = MaplUiKit.dp(this, 20);
        screen.setPadding(sp, MaplUiKit.dp(this, 12), sp, MaplUiKit.dp(this, 14));

        historyView = new TextView(this);
        historyView.setText("");
        historyView.setTypeface(MaplStyle.dmRegular());
        historyView.setTextSize(TypedValue.COMPLEX_UNIT_SP, 16);
        historyView.setTextColor(style.muted);
        historyView.setGravity(Gravity.END);
        screen.addView(historyView);

        display = new TextView(this);
        display.setText("0");
        display.setTypeface(MaplStyle.frauncesSemiBold());
        display.setTextSize(TypedValue.COMPLEX_UNIT_SP, 44);
        display.setTextColor(style.ink);
        display.setGravity(Gravity.END | Gravity.CENTER_VERTICAL);
        display.setSingleLine(true);
        screen.addView(display);
        root.addView(screen);

        String[][] rows = {
                {"(", ")", "√", "^", "⌫"},
                {"7", "8", "9", "÷", "C"},
                {"4", "5", "6", "×", "%"},
                {"1", "2", "3", "−", "π"},
                {"0", ".", "±", "+", "="}
        };
        LinearLayout pad = new LinearLayout(this);
        pad.setOrientation(LinearLayout.VERTICAL);
        int p = MaplUiKit.dp(this, 14);
        pad.setPadding(p, p, p, p);

        for (String[] r : rows) {
            LinearLayout row = new LinearLayout(this);
            row.setOrientation(LinearLayout.HORIZONTAL);
            for (final String key : r) {
                boolean accent = "=".equals(key);
                Button b = MaplUiKit.createPillButton(this, style, key, accent);
                b.setTextSize(TypedValue.COMPLEX_UNIT_SP, 20);
                b.setOnClickListener(new View.OnClickListener() {
                    @Override public void onClick(View v) { onKey(key); }
                });
                LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(
                        0, MaplUiKit.dp(this, 60), 1f);
                lp.setMargins(MaplUiKit.dp(this, 4), MaplUiKit.dp(this, 4),
                        MaplUiKit.dp(this, 4), MaplUiKit.dp(this, 4));
                row.addView(b, lp);
            }
            pad.addView(row, new LinearLayout.LayoutParams(
                    LinearLayout.LayoutParams.MATCH_PARENT, 0, 1f));
        }
        root.addView(pad, new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, 0, 1f));
        setContentView(root);
    }

    private void onKey(String k) {
        if ("C".equals(k)) {
            expr = "";
            historyView.setText("");
            display.setText("0");
        } else if ("⌫".equals(k)) {
            if (!expr.isEmpty()) expr = expr.substring(0, expr.length() - 1);
            display.setText(expr.isEmpty() ? "0" : expr);
        } else if ("=".equals(k)) {
            if (expr.isEmpty()) return;
            try {
                double res = eval(expr);
                String out = fmt.format(res);
                historyView.setText(expr + " =");
                expr = out;
                display.setText(out);
            } catch (Exception e) {
                historyView.setText(expr);
                display.setText("Error");
                expr = "";
            }
        } else if ("±".equals(k)) {
            if (expr.startsWith("-")) expr = expr.substring(1);
            else if (!expr.isEmpty()) expr = "-" + expr;
            display.setText(expr.isEmpty() ? "0" : expr);
        } else if ("π".equals(k)) {
            expr += "3.1415926536";
            display.setText(expr);
        } else if ("√".equals(k)) {
            expr += "sqrt(";
            display.setText(expr);
        } else if ("%".equals(k)) {
            expr += "/100";
            display.setText(expr);
        } else {
            expr += k;
            display.setText(expr);
        }
    }

    // Recursive-descent parser supporting + - * / ^ ( ) sqrt()
    private static double eval(final String s) {
        final String clean = s.replace('×', '*').replace('÷', '/').replace('−', '-').replace(" ", "");
        return new Object() {
            int pos = -1, ch;
            void next() { ch = (++pos < clean.length()) ? clean.charAt(pos) : -1; }
            boolean eat(int c) {
                if (ch == c) { next(); return true; }
                return false;
            }
            double parse() {
                next();
                double x = parseExpr();
                if (pos < clean.length()) throw new RuntimeException("Unexpected: " + (char) ch);
                return x;
            }
            double parseExpr() {
                double x = parseTerm();
                for (;;) {
                    if (eat('+')) x += parseTerm();
                    else if (eat('-')) x -= parseTerm();
                    else return x;
                }
            }
            double parseTerm() {
                double x = parseFactor();
                for (;;) {
                    if (eat('*')) x *= parseFactor();
                    else if (eat('/')) x /= parseFactor();
                    else return x;
                }
            }
            double parseFactor() {
                if (eat('+')) return parseFactor();
                if (eat('-')) return -parseFactor();
                double x;
                int start = this.pos;
                if (eat('(')) {
                    x = parseExpr();
                    eat(')');
                } else if ((ch >= '0' && ch <= '9') || ch == '.') {
                    while ((ch >= '0' && ch <= '9') || ch == '.') next();
                    x = Double.parseDouble(clean.substring(start, this.pos));
                } else if (ch >= 'a' && ch <= 'z') {
                    while (ch >= 'a' && ch <= 'z') next();
                    String fn = clean.substring(start, this.pos);
                    x = parseFactor();
                    if ("sqrt".equals(fn)) x = Math.sqrt(x);
                    else throw new RuntimeException("Unknown fn: " + fn);
                } else {
                    throw new RuntimeException("Unexpected: " + (char) ch);
                }
                if (eat('^')) x = Math.pow(x, parseFactor());
                return x;
            }
        }.parse();
    }

    @Override
    protected void onDestroy() {
        if (themeReceiver != null) unregisterReceiver(themeReceiver);
        super.onDestroy();
    }
}

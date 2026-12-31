package org.maplos.terminal;

import android.app.Activity;
import android.content.BroadcastReceiver;
import android.graphics.Typeface;
import android.os.Bundle;
import android.util.TypedValue;
import android.view.KeyEvent;
import android.view.View;
import android.view.Window;
import android.view.inputmethod.EditorInfo;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;

import org.maplos.mui.ui.MaplStyle;
import org.maplos.mui.ui.MaplThemeManager;
import org.maplos.mui.ui.MaplUiKit;

import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.io.OutputStream;

/**
 * mapl terminal — Interactive local shell emulator for mUI legacy (Android 4.2.2 / API 17).
 * Adapts to Light/Dark maple palettes with quick-key helper bar and persistent /system/bin/sh session.
 */
public class MaplTerminalActivity extends Activity {
    private MaplStyle style;
    private BroadcastReceiver themeReceiver;
    private TextView outputView;
    private ScrollView scrollView;
    private EditText inputLine;
    private Process shellProcess;
    private OutputStream shellIn;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        requestWindowFeature(Window.FEATURE_NO_TITLE);
        style = MaplStyle.of(this);
        themeReceiver = MaplThemeManager.registerAutoRecreate(this);
        buildUi();
        startShell();
    }

    @Override
    protected void onDestroy() {
        if (shellProcess != null) shellProcess.destroy();
        if (themeReceiver != null) unregisterReceiver(themeReceiver);
        super.onDestroy();
    }

    private void buildUi() {
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setBackgroundColor(style.canvas);

        LinearLayout bar = MaplUiKit.createToolbar(this, style, "terminal");
        View spacer = new View(this);
        bar.addView(spacer, new LinearLayout.LayoutParams(0, 1, 1f));
        Button clearBtn = MaplUiKit.createPillButton(this, style, "Clear", false);
        clearBtn.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) { outputView.setText(""); }
        });
        bar.addView(clearBtn);
        root.addView(bar);

        View rule = new View(this);
        rule.setBackgroundColor(style.rule);
        root.addView(rule, new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, MaplUiKit.dp(this, 1)));

        scrollView = new ScrollView(this);
        scrollView.setBackgroundColor(style.paper);
        outputView = new TextView(this);
        outputView.setTypeface(Typeface.MONOSPACE);
        outputView.setTextSize(TypedValue.COMPLEX_UNIT_SP, 13);
        outputView.setTextColor(style.ink);
        int p = MaplUiKit.dp(this, 14);
        outputView.setPadding(p, p, p, p);
        outputView.setText("mUI legacy 0.1 shell (/system/bin/sh)\n$ ");
        scrollView.addView(outputView);
        root.addView(scrollView, new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, 0, 1f));

        // Quick-symbol bar for tablet typing
        LinearLayout keys = new LinearLayout(this);
        keys.setOrientation(LinearLayout.HORIZONTAL);
        keys.setBackgroundColor(style.panel);
        int kp = MaplUiKit.dp(this, 8);
        keys.setPadding(kp, kp, kp, kp);
        for (final String sym : new String[]{"/", "-", "|", "~", "su", "uname -a"}) {
            Button b = MaplUiKit.createPillButton(this, style, sym, false);
            b.setOnClickListener(new View.OnClickListener() {
                @Override public void onClick(View v) {
                    inputLine.append(sym);
                    inputLine.setSelection(inputLine.getText().length());
                }
            });
            LinearLayout.LayoutParams blp = new LinearLayout.LayoutParams(
                    LinearLayout.LayoutParams.WRAP_CONTENT, LinearLayout.LayoutParams.WRAP_CONTENT);
            blp.rightMargin = MaplUiKit.dp(this, 6);
            keys.addView(b, blp);
        }
        root.addView(keys);

        LinearLayout prompt = new LinearLayout(this);
        prompt.setOrientation(LinearLayout.HORIZONTAL);
        prompt.setBackgroundColor(style.panel);
        prompt.setPadding(kp, 0, kp, kp);

        inputLine = MaplUiKit.createInputField(this, style, "Enter command…");
        inputLine.setTypeface(Typeface.MONOSPACE);
        inputLine.setSingleLine(true);
        inputLine.setImeOptions(EditorInfo.IME_ACTION_SEND);
        inputLine.setOnEditorActionListener(new TextView.OnEditorActionListener() {
            @Override
            public boolean onEditorAction(TextView v, int actionId, KeyEvent event) {
                runCommand();
                return true;
            }
        });
        prompt.addView(inputLine, new LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, 1f));

        View gap = new View(this);
        prompt.addView(gap, new LinearLayout.LayoutParams(MaplUiKit.dp(this, 8), 1));

        Button runBtn = MaplUiKit.createPillButton(this, style, "Run", true);
        runBtn.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) { runCommand(); }
        });
        prompt.addView(runBtn);
        root.addView(prompt);

        setContentView(root);
    }

    private void startShell() {
        try {
            ProcessBuilder pb = new ProcessBuilder("/system/bin/sh");
            pb.redirectErrorStream(true);
            shellProcess = pb.start();
            shellIn = shellProcess.getOutputStream();
            new Thread(new Runnable() {
                @Override
                public void run() {
                    try {
                        BufferedReader reader = new BufferedReader(
                                new InputStreamReader(shellProcess.getInputStream()));
                        String line;
                        while ((line = reader.readLine()) != null) {
                            final String out = line + "\n";
                            runOnUiThread(new Runnable() {
                                @Override public void run() {
                                    outputView.append(out);
                                    scrollView.fullScroll(View.FOCUS_DOWN);
                                }
                            });
                        }
                    } catch (Exception ignored) {}
                }
            }).start();
        } catch (Exception e) {
            outputView.append("\n[Error starting /system/bin/sh: " + e.getMessage() + "]\n");
        }
    }

    private void runCommand() {
        String cmd = inputLine.getText().toString();
        inputLine.setText("");
        outputView.append(cmd + "\n");
        if (shellIn != null) {
            try {
                shellIn.write((cmd + "\n").getBytes("UTF-8"));
                shellIn.flush();
            } catch (Exception e) {
                outputView.append("[Write failed: " + e.getMessage() + "]\n");
            }
        }
    }
}

package org.maplos.keyboard;

import android.app.Activity;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.os.Bundle;
import android.provider.Settings;
import android.util.TypedValue;
import android.view.View;
import android.view.Window;
import android.view.inputmethod.InputMethodManager;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;

import org.maplos.mui.ui.MaplStyle;
import org.maplos.mui.ui.MaplThemeManager;
import org.maplos.mui.ui.MaplUiKit;

/**
 * Setup, preferences, and typing test bench for `mapl keyboard`.
 */
public class MaplKeyboardSettingsActivity extends Activity {
    private MaplStyle style;
    private BroadcastReceiver themeReceiver;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        requestWindowFeature(Window.FEATURE_NO_TITLE);
        style = MaplStyle.of(this);
        themeReceiver = MaplThemeManager.registerAutoRecreate(this);
        buildUi();
    }

    @Override
    protected void onDestroy() {
        if (themeReceiver != null) unregisterReceiver(themeReceiver);
        super.onDestroy();
    }

    private void buildUi() {
        final SharedPreferences prefs = getSharedPreferences(MaplKeyboardService.PREFS, MODE_PRIVATE);
        final boolean haptic = prefs.getBoolean(MaplKeyboardService.KEY_HAPTIC, true);
        final boolean termRow = prefs.getBoolean(MaplKeyboardService.KEY_TERM_ROW, false);

        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setBackgroundColor(style.canvas);
        root.addView(MaplUiKit.createToolbar(this, style, "keyboard"));

        View rule = new View(this);
        rule.setBackgroundColor(style.rule);
        root.addView(rule, new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, MaplUiKit.dp(this, 1)));

        ScrollView scroll = new ScrollView(this);
        LinearLayout body = new LinearLayout(this);
        body.setOrientation(LinearLayout.VERTICAL);
        int p = MaplUiKit.dp(this, 20);
        body.setPadding(p, p, p, p);

        // Setup card
        LinearLayout setupCard = new LinearLayout(this);
        setupCard.setOrientation(LinearLayout.VERTICAL);
        setupCard.setBackground(MaplUiKit.cardDrawable(this, style.surface, style.rule, 18));
        setupCard.setPadding(p, p, p, p);

        TextView title = new TextView(this);
        title.setText("Set up mapl keyboard");
        title.setTypeface(MaplStyle.dmSemiBold());
        title.setTextSize(TypedValue.COMPLEX_UNIT_SP, 19);
        title.setTextColor(style.ink);
        setupCard.addView(title);

        TextView desc = new TextView(this);
        desc.setText("Enable mapl keyboard in Android language & input settings, then choose it as your active input method. Long-press a, e, i, o, u, or c for Canadian French accents.");
        desc.setTypeface(MaplStyle.dmRegular());
        desc.setTextSize(TypedValue.COMPLEX_UNIT_SP, 14);
        desc.setTextColor(style.muted);
        desc.setPadding(0, MaplUiKit.dp(this, 6), 0, MaplUiKit.dp(this, 14));
        setupCard.addView(desc);

        LinearLayout btnRow = new LinearLayout(this);
        btnRow.setOrientation(LinearLayout.HORIZONTAL);
        Button enableBtn = MaplUiKit.createPillButton(this, style, "1. Enable keyboard", true);
        enableBtn.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) {
                startActivity(new Intent(Settings.ACTION_INPUT_METHOD_SETTINGS));
            }
        });
        btnRow.addView(enableBtn);

        View g = new View(this);
        btnRow.addView(g, new LinearLayout.LayoutParams(MaplUiKit.dp(this, 10), 1));

        Button pickBtn = MaplUiKit.createPillButton(this, style, "2. Choose keyboard", false);
        pickBtn.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) {
                InputMethodManager imm = (InputMethodManager) getSystemService(Context.INPUT_METHOD_SERVICE);
                if (imm != null) imm.showInputMethodPicker();
            }
        });
        btnRow.addView(pickBtn);
        setupCard.addView(btnRow);
        body.addView(setupCard);

        // Options card
        LinearLayout optCard = new LinearLayout(this);
        optCard.setOrientation(LinearLayout.VERTICAL);
        optCard.setBackground(MaplUiKit.cardDrawable(this, style.surface, style.rule, 18));
        optCard.setPadding(p, p, p, p);
        LinearLayout.LayoutParams olp = new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, LinearLayout.LayoutParams.WRAP_CONTENT);
        olp.topMargin = MaplUiKit.dp(this, 14);
        optCard.setLayoutParams(olp);

        Button termToggle = MaplUiKit.createPillButton(
                this, style, "Terminal & VNC arrow bar: " + (termRow ? "On" : "Off"), termRow);
        termToggle.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) {
                prefs.edit().putBoolean(MaplKeyboardService.KEY_TERM_ROW, !termRow).apply();
                buildUi();
            }
        });
        optCard.addView(termToggle);

        View g2 = new View(this);
        optCard.addView(g2, new LinearLayout.LayoutParams(1, MaplUiKit.dp(this, 10)));

        Button hapticToggle = MaplUiKit.createPillButton(
                this, style, "Key press vibration: " + (haptic ? "On" : "Off"), haptic);
        hapticToggle.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) {
                prefs.edit().putBoolean(MaplKeyboardService.KEY_HAPTIC, !haptic).apply();
                buildUi();
            }
        });
        optCard.addView(hapticToggle);
        body.addView(optCard);

        // Live typing test box
        EditText testBox = MaplUiKit.createInputField(this, style, "Tap here to test typing with mapl keyboard…");
        LinearLayout.LayoutParams tlp = new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, LinearLayout.LayoutParams.WRAP_CONTENT);
        tlp.topMargin = MaplUiKit.dp(this, 16);
        testBox.setLayoutParams(tlp);
        body.addView(testBox);

        scroll.addView(body);
        root.addView(scroll, new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, 0, 1f));
        setContentView(root);
    }
}

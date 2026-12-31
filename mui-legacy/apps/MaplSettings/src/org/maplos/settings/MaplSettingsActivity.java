package org.maplos.settings;

import android.app.Activity;
import android.bluetooth.BluetoothAdapter;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.media.AudioManager;
import android.net.wifi.WifiManager;
import android.os.Build;
import android.os.Bundle;
import android.os.Environment;
import android.os.StatFs;
import android.provider.Settings;
import android.util.DisplayMetrics;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.View;
import android.view.Window;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.SeekBar;
import android.widget.TextView;
import android.widget.Toast;

import org.maplos.mui.ui.MaplStyle;
import org.maplos.mui.ui.MaplThemeManager;
import org.maplos.mui.ui.MaplUiKit;

/**
 * Redone System Settings for mUI legacy (Android 4.2.2 / API 17).
 * Mirrors MapleOS shell/SettingsApp.qml split-pane tablet layout with Canadian
 * spellings, Light maple default + systemwide Dark maple toggle, Connections
 * (Wi-Fi, Bluetooth, mapl share), Sound & display, Multi-user boot selector,
 * Storage, Apps, and About mUI legacy. Zero Holo chrome.
 */
public class MaplSettingsActivity extends Activity {
    private static final String[] SECTIONS = {
            "Appearance", "Connections", "Sound & display",
            "Users", "Storage & battery", "About mUI legacy"
    };

    private MaplStyle style;
    private BroadcastReceiver themeReceiver;
    private String activeSection = "Appearance";
    private LinearLayout detailContainer;
    private LinearLayout navContainer;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        requestWindowFeature(Window.FEATURE_NO_TITLE);
        if (savedInstanceState != null) {
            activeSection = savedInstanceState.getString("section", "Appearance");
        }
        style = MaplStyle.of(this);
        themeReceiver = MaplThemeManager.registerAutoRecreate(this);
        buildUi();
    }

    @Override
    protected void onSaveInstanceState(Bundle outState) {
        super.onSaveInstanceState(outState);
        outState.putString("section", activeSection);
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

        root.addView(MaplUiKit.createToolbar(this, style, "settings"));

        View topRule = new View(this);
        topRule.setBackgroundColor(style.rule);
        root.addView(topRule, new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, MaplUiKit.dp(this, 1)));

        LinearLayout split = new LinearLayout(this);
        split.setOrientation(LinearLayout.HORIZONTAL);

        // Sidebar navigation
        ScrollView navScroll = new ScrollView(this);
        navScroll.setBackgroundColor(style.panel);
        navContainer = new LinearLayout(this);
        navContainer.setOrientation(LinearLayout.VERTICAL);
        int np = MaplUiKit.dp(this, 12);
        navContainer.setPadding(np, np, np, np);
        navScroll.addView(navContainer);
        split.addView(navScroll, new LinearLayout.LayoutParams(
                MaplUiKit.dp(this, 220), LinearLayout.LayoutParams.MATCH_PARENT));

        View vRule = new View(this);
        vRule.setBackgroundColor(style.rule);
        split.addView(vRule, new LinearLayout.LayoutParams(
                MaplUiKit.dp(this, 1), LinearLayout.LayoutParams.MATCH_PARENT));

        // Detail pane
        ScrollView detailScroll = new ScrollView(this);
        detailContainer = new LinearLayout(this);
        detailContainer.setOrientation(LinearLayout.VERTICAL);
        int dpPad = MaplUiKit.dp(this, 22);
        detailContainer.setPadding(dpPad, dpPad, dpPad, dpPad);
        detailScroll.addView(detailContainer);
        split.addView(detailScroll, new LinearLayout.LayoutParams(
                0, LinearLayout.LayoutParams.MATCH_PARENT, 1f));

        root.addView(split, new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, 0, 1f));
        setContentView(root);
        renderNav();
        renderDetail();
    }

    private void renderNav() {
        navContainer.removeAllViews();
        for (final String sec : SECTIONS) {
            boolean selected = sec.equals(activeSection);
            TextView row = new TextView(this);
            row.setText(sec);
            row.setTypeface(selected ? MaplStyle.dmSemiBold() : MaplStyle.dmMedium());
            row.setTextSize(TypedValue.COMPLEX_UNIT_SP, 15);
            row.setTextColor(selected ? style.accentText : style.ink);
            row.setBackground(MaplUiKit.cardDrawable(
                    this, selected ? style.selected : 0, 0, 12));
            int h = MaplUiKit.dp(this, 12);
            int v = MaplUiKit.dp(this, 12);
            row.setPadding(h, v, h, v);
            LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(
                    LinearLayout.LayoutParams.MATCH_PARENT, LinearLayout.LayoutParams.WRAP_CONTENT);
            lp.bottomMargin = MaplUiKit.dp(this, 4);
            row.setLayoutParams(lp);
            row.setOnClickListener(new View.OnClickListener() {
                @Override
                public void onClick(View v) {
                    activeSection = sec;
                    renderNav();
                    renderDetail();
                }
            });
            navContainer.addView(row);
        }
    }

    private void renderDetail() {
        detailContainer.removeAllViews();
        TextView heading = new TextView(this);
        heading.setText(activeSection);
        heading.setTypeface(MaplStyle.dmSemiBold());
        heading.setTextSize(TypedValue.COMPLEX_UNIT_SP, 24);
        heading.setTextColor(style.ink);
        heading.setPadding(0, 0, 0, MaplUiKit.dp(this, 16));
        detailContainer.addView(heading);

        if ("Appearance".equals(activeSection)) {
            renderAppearance();
        } else if ("Connections".equals(activeSection)) {
            renderConnections();
        } else if ("Sound & display".equals(activeSection)) {
            renderSoundDisplay();
        } else if ("Users".equals(activeSection)) {
            renderUsers();
        } else if ("Storage & battery".equals(activeSection)) {
            renderStorage();
        } else {
            renderAbout();
        }
    }

    private void renderAppearance() {
        addMutedLabel("Colour scheme (systemwide)");
        LinearLayout row = new LinearLayout(this);
        row.setOrientation(LinearLayout.HORIZONTAL);
        row.addView(makeThemeCard("Light maple", "Default warm paper palette", false));
        View gap = new View(this);
        row.addView(gap, new LinearLayout.LayoutParams(MaplUiKit.dp(this, 12), 1));
        row.addView(makeThemeCard("Dark maple", "Warm bark & walnut palette", true));
        detailContainer.addView(row);

        addInfoCard("Typography & region",
                "UI font: DM Sans (static API 17)\n"
                + "Editorial & wordmark stem: Fraunces SemiBold\n"
                + "Region & spelling: Canadian English (en-CA)");
    }

    private View makeThemeCard(String title, String subtitle, final boolean isDarkCard) {
        boolean chosen = (style.dark == isDarkCard);
        LinearLayout card = new LinearLayout(this);
        card.setOrientation(LinearLayout.VERTICAL);
        card.setBackground(MaplUiKit.cardDrawable(
                this,
                isDarkCard ? MaplStyle.DARK_PANEL : MaplStyle.LIGHT_PANEL,
                chosen ? style.accent : style.rule,
                16));
        int p = MaplUiKit.dp(this, 16);
        card.setPadding(p, p, p, p);

        TextView t = new TextView(this);
        t.setText(title + (chosen ? "  ✓" : ""));
        t.setTypeface(MaplStyle.dmSemiBold());
        t.setTextSize(TypedValue.COMPLEX_UNIT_SP, 16);
        t.setTextColor(isDarkCard ? MaplStyle.DARK_INK : MaplStyle.LIGHT_INK);
        card.addView(t);

        TextView s = new TextView(this);
        s.setText(subtitle);
        s.setTypeface(MaplStyle.dmRegular());
        s.setTextSize(TypedValue.COMPLEX_UNIT_SP, 13);
        s.setTextColor(isDarkCard ? MaplStyle.DARK_MUTED : MaplStyle.LIGHT_MUTED);
        s.setPadding(0, MaplUiKit.dp(this, 4), 0, 0);
        card.addView(s);

        card.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                MaplThemeManager.setDark(MaplSettingsActivity.this, isDarkCard);
            }
        });
        return card;
    }

    private void renderConnections() {
        final WifiManager wm = (WifiManager) getSystemService(Context.WIFI_SERVICE);
        final boolean wifiOn = wm != null && wm.isWifiEnabled();
        addToggleCard("Wi-Fi", wifiOn ? "Enabled" : "Off", wifiOn, new View.OnClickListener() {
            @Override public void onClick(View v) {
                if (wm != null) wm.setWifiEnabled(!wm.isWifiEnabled());
                renderDetail();
            }
        });

        final BluetoothAdapter bt = BluetoothAdapter.getDefaultAdapter();
        final boolean btOn = bt != null && bt.isEnabled();
        addToggleCard("Bluetooth", bt == null ? "Unavailable" : (btOn ? "Enabled" : "Off"),
                btOn, new View.OnClickListener() {
            @Override public void onClick(View v) {
                if (bt == null) return;
                if (bt.isEnabled()) bt.disable(); else bt.enable();
                renderDetail();
            }
        });

        Button shareBtn = MaplUiKit.createPillButton(this, style, "Open mapl share (Wi-Fi Direct & SSID tool)", true);
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.WRAP_CONTENT, LinearLayout.LayoutParams.WRAP_CONTENT);
        lp.topMargin = MaplUiKit.dp(this, 12);
        shareBtn.setLayoutParams(lp);
        shareBtn.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) {
                Intent i = getPackageManager().getLaunchIntentForPackage("org.maplos.share");
                if (i != null) startActivity(i);
                else Toast.makeText(MaplSettingsActivity.this, "mapl share not installed", Toast.LENGTH_SHORT).show();
            }
        });
        detailContainer.addView(shareBtn);

        Button wifiPickerBtn = MaplUiKit.createPillButton(this, style, "Choose Wi-Fi network…", false);
        LinearLayout.LayoutParams wlp = new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.WRAP_CONTENT, LinearLayout.LayoutParams.WRAP_CONTENT);
        wlp.topMargin = MaplUiKit.dp(this, 10);
        wifiPickerBtn.setLayoutParams(wlp);
        wifiPickerBtn.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) {
                try {
                    startActivity(new Intent(Settings.ACTION_WIFI_SETTINGS));
                } catch (Exception e) {
                    Toast.makeText(MaplSettingsActivity.this, "Wi-Fi picker unavailable", Toast.LENGTH_SHORT).show();
                }
            }
        });
        detailContainer.addView(wifiPickerBtn);
    }

    private void renderSoundDisplay() {
        final AudioManager am = (AudioManager) getSystemService(Context.AUDIO_SERVICE);
        if (am != null) {
            addMutedLabel("Output volume");
            SeekBar vol = new SeekBar(this);
            vol.setMax(am.getStreamMaxVolume(AudioManager.STREAM_MUSIC));
            vol.setProgress(am.getStreamVolume(AudioManager.STREAM_MUSIC));
            vol.setOnSeekBarChangeListener(new SeekBar.OnSeekBarChangeListener() {
                @Override public void onProgressChanged(SeekBar sb, int p, boolean fromUser) {
                    if (fromUser) am.setStreamVolume(AudioManager.STREAM_MUSIC, p, 0);
                }
                @Override public void onStartTrackingTouch(SeekBar sb) {}
                @Override public void onStopTrackingTouch(SeekBar sb) {}
            });
            detailContainer.addView(vol);
        }

        addMutedLabel("Screen brightness");
        SeekBar bright = new SeekBar(this);
        bright.setMax(255);
        int cur = 160;
        try { cur = Settings.System.getInt(getContentResolver(), Settings.System.SCREEN_BRIGHTNESS); }
        catch (Exception ignored) {}
        bright.setProgress(cur);
        bright.setOnSeekBarChangeListener(new SeekBar.OnSeekBarChangeListener() {
            @Override public void onProgressChanged(SeekBar sb, int p, boolean fromUser) {
                if (fromUser) {
                    try {
                        Settings.System.putInt(getContentResolver(),
                                Settings.System.SCREEN_BRIGHTNESS, Math.max(16, p));
                    } catch (SecurityException ignored) {}
                }
            }
            @Override public void onStartTrackingTouch(SeekBar sb) {}
            @Override public void onStopTrackingTouch(SeekBar sb) {}
        });
        detailContainer.addView(bright);
    }

    private void renderUsers() {
        addInfoCard("Multi-user profiles (up to 4 users)",
                "mUI legacy enables native Android 4.2.2 tablet multi-user profiles.\n"
                + "• User selector appears on boot before unlock\n"
                + "• Switch profiles anytime from Quick Settings (Control Centre)");

        boolean bootPicker = true;
        try {
            Class<?> sp = Class.forName("android.os.SystemProperties");
            bootPicker = (Boolean) sp.getMethod("getBoolean", String.class, boolean.class)
                    .invoke(null, "persist.sys.mapl.boot_user_picker", true);
        } catch (Exception ignored) {}
        final boolean currentBootPicker = bootPicker;
        addToggleCard("Show user selector on boot",
                currentBootPicker ? "Enabled on Keyguard startup" : "Disabled",
                currentBootPicker, new View.OnClickListener() {
            @Override public void onClick(View v) {
                try {
                    Class<?> sp = Class.forName("android.os.SystemProperties");
                    sp.getMethod("set", String.class, String.class)
                            .invoke(null, "persist.sys.mapl.boot_user_picker", currentBootPicker ? "false" : "true");
                } catch (Exception ignored) {}
                renderDetail();
            }
        });
    }

    private void renderStorage() {
        StatFs fs = new StatFs(Environment.getDataDirectory().getPath());
        long blockSize = fs.getBlockSize();
        long totalMb = (fs.getBlockCount() * blockSize) / (1024L * 1024L);
        long freeMb = (fs.getAvailableBlocks() * blockSize) / (1024L * 1024L);
        addInfoCard("Internal storage (/data)",
                freeMb + " MB free of " + totalMb + " MB\nTablet Wi-Fi only (no cellular radio or SMS)");
    }

    private void renderAbout() {
        LinearLayout card = new LinearLayout(this);
        card.setOrientation(LinearLayout.VERTICAL);
        card.setGravity(Gravity.CENTER_HORIZONTAL);
        card.setBackground(MaplUiKit.cardDrawable(this, style.surface, style.rule, 18));
        int p = MaplUiKit.dp(this, 24);
        card.setPadding(p, p, p, p);

        TextView mark = MaplUiKit.createHeaderWordmark(this, style, "mUI legacy", 34);
        card.addView(mark);

        TextView from = new TextView(this);
        from.setText(MaplUiKit.twoFontMark("from ", "mapl"));
        from.setTextColor(style.accent);
        from.setTextSize(TypedValue.COMPLEX_UNIT_SP, 16);
        from.setPadding(0, MaplUiKit.dp(this, 4), 0, MaplUiKit.dp(this, 16));
        card.addView(from);

        DisplayMetrics dm = getResources().getDisplayMetrics();
        TextView info = new TextView(this);
        info.setText("Version " + MaplStyle.VERSION
                + "\nBase: Android " + Build.VERSION.RELEASE + " (API " + Build.VERSION.SDK_INT + ", CM 10.1)"
                + "\nDevice: " + Build.MODEL + " (" + Build.DEVICE + ")"
                + "\nDisplay: " + dm.widthPixels + " × " + dm.heightPixels + " px (" + dm.densityDpi + " dpi)"
                + "\nFonts: DM Sans & Fraunces (SIL OFL)");
        info.setTypeface(MaplStyle.dmRegular());
        info.setTextSize(TypedValue.COMPLEX_UNIT_SP, 14);
        info.setTextColor(style.muted);
        info.setGravity(Gravity.CENTER_HORIZONTAL);
        card.addView(info);
        detailContainer.addView(card);
    }

    private void addMutedLabel(String text) {
        TextView tv = new TextView(this);
        tv.setText(text);
        tv.setTypeface(MaplStyle.dmMedium());
        tv.setTextSize(TypedValue.COMPLEX_UNIT_SP, 14);
        tv.setTextColor(style.muted);
        tv.setPadding(0, MaplUiKit.dp(this, 10), 0, MaplUiKit.dp(this, 8));
        detailContainer.addView(tv);
    }

    private void addInfoCard(String title, String body) {
        LinearLayout card = new LinearLayout(this);
        card.setOrientation(LinearLayout.VERTICAL);
        card.setBackground(MaplUiKit.cardDrawable(this, style.surface, style.rule, 16));
        int p = MaplUiKit.dp(this, 16);
        card.setPadding(p, p, p, p);
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, LinearLayout.LayoutParams.WRAP_CONTENT);
        lp.topMargin = MaplUiKit.dp(this, 14);
        card.setLayoutParams(lp);

        TextView t = new TextView(this);
        t.setText(title);
        t.setTypeface(MaplStyle.dmSemiBold());
        t.setTextSize(TypedValue.COMPLEX_UNIT_SP, 16);
        t.setTextColor(style.ink);
        card.addView(t);

        TextView b = new TextView(this);
        b.setText(body);
        b.setTypeface(MaplStyle.dmRegular());
        b.setTextSize(TypedValue.COMPLEX_UNIT_SP, 14);
        b.setTextColor(style.muted);
        b.setPadding(0, MaplUiKit.dp(this, 6), 0, 0);
        card.addView(b);
        detailContainer.addView(card);
    }

    private void addToggleCard(String title, String subtitle, boolean on, View.OnClickListener click) {
        LinearLayout row = new LinearLayout(this);
        row.setOrientation(LinearLayout.HORIZONTAL);
        row.setGravity(Gravity.CENTER_VERTICAL);
        row.setBackground(MaplUiKit.cardDrawable(this, style.surface, style.rule, 14));
        int p = MaplUiKit.dp(this, 16);
        row.setPadding(p, p, p, p);
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, LinearLayout.LayoutParams.WRAP_CONTENT);
        lp.bottomMargin = MaplUiKit.dp(this, 10);
        row.setLayoutParams(lp);

        LinearLayout textCol = new LinearLayout(this);
        textCol.setOrientation(LinearLayout.VERTICAL);
        TextView t = new TextView(this);
        t.setText(title);
        t.setTypeface(MaplStyle.dmSemiBold());
        t.setTextSize(TypedValue.COMPLEX_UNIT_SP, 15);
        t.setTextColor(style.ink);
        textCol.addView(t);
        TextView s = new TextView(this);
        s.setText(subtitle);
        s.setTypeface(MaplStyle.dmRegular());
        s.setTextSize(TypedValue.COMPLEX_UNIT_SP, 13);
        s.setTextColor(style.muted);
        textCol.addView(s);
        row.addView(textCol, new LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, 1f));

        Button btn = MaplUiKit.createPillButton(this, style, on ? "On" : "Off", on);
        btn.setOnClickListener(click);
        row.addView(btn);
        detailContainer.addView(row);
    }
}

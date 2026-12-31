package org.maplos.launcher;

import android.app.Activity;
import android.content.BroadcastReceiver;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.content.pm.ResolveInfo;
import android.graphics.drawable.Drawable;
import android.os.Bundle;
import android.text.TextUtils;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.view.Window;
import android.widget.BaseAdapter;
import android.widget.GridView;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.TextView;

import org.maplos.mui.ui.MaplStyle;
import org.maplos.mui.ui.MaplThemeManager;
import org.maplos.mui.ui.MaplUiKit;

import java.util.ArrayList;
import java.util.Collections;
import java.util.Comparator;
import java.util.List;

/**
 * mUI legacy Home & Apps launcher for tablets (Android 4.2.2 / API 17).
 * Uses MapleOS typography (Fraunces SemiBold + DM Sans Medium), lowercase mapl
 * app labels, Light maple default with live Dark maple switch, and zero Holo chrome.
 */
public class MaplLauncherActivity extends Activity {
    private MaplStyle style;
    private BroadcastReceiver themeReceiver;
    private final List<AppEntry> apps = new ArrayList<AppEntry>();

    private static final class AppEntry {
        final String label;
        final String packageName;
        final String activityName;
        final Drawable icon;
        AppEntry(String label, String pkg, String act, Drawable icon) {
            this.label = label;
            this.packageName = pkg;
            this.activityName = act;
            this.icon = icon;
        }
    }

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        requestWindowFeature(Window.FEATURE_NO_TITLE);
        style = MaplStyle.of(this);
        themeReceiver = MaplThemeManager.registerAutoRecreate(this);
        loadApps();
        buildUi();
    }

    @Override
    protected void onDestroy() {
        if (themeReceiver != null) unregisterReceiver(themeReceiver);
        super.onDestroy();
    }

    private void loadApps() {
        apps.clear();
        PackageManager pm = getPackageManager();
        Intent query = new Intent(Intent.ACTION_MAIN, null);
        query.addCategory(Intent.CATEGORY_LAUNCHER);
        List<ResolveInfo> resolved = pm.queryIntentActivities(query, 0);
        for (ResolveInfo ri : resolved) {
            if (getPackageName().equals(ri.activityInfo.packageName)) continue;
            CharSequence raw = ri.loadLabel(pm);
            String label = raw != null ? raw.toString() : ri.activityInfo.packageName;
            apps.add(new AppEntry(label, ri.activityInfo.packageName, ri.activityInfo.name, ri.loadIcon(pm)));
        }
        Collections.sort(apps, new Comparator<AppEntry>() {
            @Override
            public int compare(AppEntry a, AppEntry b) {
                return a.label.compareToIgnoreCase(b.label);
            }
        });
    }

    private void buildUi() {
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setBackgroundColor(style.canvas);

        // Top bar: mUI legacy wordmark + quick Light/Dark toggle + mapl settings button
        LinearLayout bar = MaplUiKit.createToolbar(this, style, "mUI legacy");
        View spacer = new View(this);
        bar.addView(spacer, new LinearLayout.LayoutParams(0, 1, 1f));

        View themeBtn = MaplUiKit.createPillButton(
                this, style, style.dark ? "Light maple" : "Dark maple", false);
        themeBtn.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                MaplThemeManager.setDark(MaplLauncherActivity.this, !style.dark);
            }
        });
        bar.addView(themeBtn);
        root.addView(bar);

        View divider = new View(this);
        divider.setBackgroundColor(style.rule);
        root.addView(divider, new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, MaplUiKit.dp(this, 1)));

        // Responsive tablet app grid (4 columns portrait, 5-6 columns landscape via auto_fit)
        GridView grid = new GridView(this);
        grid.setColumnWidth(MaplUiKit.dp(this, 132));
        grid.setNumColumns(GridView.AUTO_FIT);
        grid.setHorizontalSpacing(MaplUiKit.dp(this, 12));
        grid.setVerticalSpacing(MaplUiKit.dp(this, 14));
        int p = MaplUiKit.dp(this, 18);
        grid.setPadding(p, p, p, p);
        grid.setClipToPadding(false);
        grid.setAdapter(new BaseAdapter() {
            @Override public int getCount() { return apps.size(); }
            @Override public Object getItem(int pos) { return apps.get(pos); }
            @Override public long getItemId(int pos) { return pos; }

            @Override
            public View getView(int position, View convertView, ViewGroup parent) {
                final AppEntry entry = apps.get(position);
                LinearLayout card = new LinearLayout(MaplLauncherActivity.this);
                card.setOrientation(LinearLayout.VERTICAL);
                card.setGravity(Gravity.CENTER_HORIZONTAL);
                card.setBackground(MaplUiKit.cardDrawable(MaplLauncherActivity.this, style.surface, style.rule, 18));
                int cp = MaplUiKit.dp(MaplLauncherActivity.this, 14);
                card.setPadding(cp, cp, cp, cp);

                ImageView iv = new ImageView(MaplLauncherActivity.this);
                iv.setImageDrawable(entry.icon);
                int iconSize = MaplUiKit.dp(MaplLauncherActivity.this, 60);
                card.addView(iv, new LinearLayout.LayoutParams(iconSize, iconSize));

                TextView tv = new TextView(MaplLauncherActivity.this);
                tv.setGravity(Gravity.CENTER);
                tv.setSingleLine(true);
                tv.setEllipsize(TextUtils.TruncateAt.END);
                tv.setTextColor(style.ink);
                tv.setTextSize(TypedValue.COMPLEX_UNIT_SP, 14);
                tv.setPadding(0, MaplUiKit.dp(MaplLauncherActivity.this, 8), 0, 0);
                if (entry.label.startsWith("mapl ")) {
                    tv.setText(MaplUiKit.productWordmark(entry.label.substring(5)));
                } else {
                    tv.setTypeface(MaplStyle.dmMedium());
                    tv.setText(entry.label.toLowerCase());
                }
                card.addView(tv);

                card.setOnClickListener(new View.OnClickListener() {
                    @Override
                    public void onClick(View v) {
                        Intent launch = new Intent(Intent.ACTION_MAIN);
                        launch.addCategory(Intent.CATEGORY_LAUNCHER);
                        launch.setClassName(entry.packageName, entry.activityName);
                        launch.setFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_RESET_TASK_IF_NEEDED);
                        startActivity(launch);
                    }
                });
                return card;
            }
        });

        root.addView(grid, new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, 0, 1f));
        setContentView(root);
    }

    @Override
    public void onBackPressed() {
        // Home launcher absorbs Back
    }
}

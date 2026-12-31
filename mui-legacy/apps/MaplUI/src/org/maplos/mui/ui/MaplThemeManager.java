package org.maplos.mui.ui;

import android.app.Activity;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.provider.Settings;

/**
 * Manages systemwide Light maple (default) / Dark maple state across mUI legacy.
 */
public final class MaplThemeManager {
    private MaplThemeManager() {}

    public static boolean isDark(Context ctx) {
        String val = Settings.System.getString(ctx.getContentResolver(), MaplStyle.SETTING_THEME);
        if (val == null || val.length() == 0) {
            val = ctx.getSharedPreferences("mapl_theme", Context.MODE_PRIVATE).getString("mode", "light");
        }
        return "dark".equalsIgnoreCase(val);
    }

    public static void setDark(Context ctx, boolean dark) {
        String mode = dark ? "dark" : "light";
        try {
            Settings.System.putString(ctx.getContentResolver(), MaplStyle.SETTING_THEME, mode);
        } catch (SecurityException ignored) {
            // Non-system fallback stored per-app if WRITE_SETTINGS isn't granted
            ctx.getSharedPreferences("mapl_theme", Context.MODE_PRIVATE)
                    .edit().putString("mode", mode).apply();
        }
        try {
            Class<?> sp = Class.forName("android.os.SystemProperties");
            sp.getMethod("set", String.class, String.class).invoke(null, MaplStyle.PROP_THEME, mode);
        } catch (Exception ignored) {
            // SystemProperties.set requires system UID; safe no-op otherwise
        }
        Intent broadcast = new Intent(MaplStyle.ACTION_THEME_CHANGED);
        broadcast.putExtra("mode", mode);
        ctx.sendBroadcast(broadcast);
    }

    public static BroadcastReceiver registerAutoRecreate(final Activity activity) {
        BroadcastReceiver receiver = new BroadcastReceiver() {
            @Override
            public void onReceive(Context context, Intent intent) {
                activity.recreate();
            }
        };
        activity.registerReceiver(receiver, new IntentFilter(MaplStyle.ACTION_THEME_CHANGED));
        return receiver;
    }
}

package org.maplos.clock;

import android.app.Activity;
import android.content.BroadcastReceiver;
import android.os.Bundle;
import android.os.Handler;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.View;
import android.view.Window;
import android.widget.LinearLayout;
import android.widget.TextView;

import org.maplos.mui.ui.MaplStyle;
import org.maplos.mui.ui.MaplThemeManager;
import org.maplos.mui.ui.MaplUiKit;

import java.text.SimpleDateFormat;
import java.util.Date;
import java.util.Locale;

/** mapl clock — Fraunces timepiece & date display replacing AOSP DeskClock. */
public class MaplClockActivity extends Activity {
    private MaplStyle style;
    private BroadcastReceiver themeReceiver;
    private TextView timeView;
    private TextView dateView;
    private final Handler handler = new Handler();
    private final Runnable tick = new Runnable() {
        @Override public void run() {
            Date now = new Date();
            timeView.setText(new SimpleDateFormat("HH:mm:ss", Locale.CANADA).format(now));
            dateView.setText(new SimpleDateFormat("EEEE, MMMM d, yyyy", Locale.CANADA).format(now));
            handler.postDelayed(this, 1000);
        }
    };

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        requestWindowFeature(Window.FEATURE_NO_TITLE);
        style = MaplStyle.of(this);
        themeReceiver = MaplThemeManager.registerAutoRecreate(this);

        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setBackgroundColor(style.canvas);
        root.addView(MaplUiKit.createToolbar(this, style, "clock"));

        View rule = new View(this);
        rule.setBackgroundColor(style.rule);
        root.addView(rule, new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, MaplUiKit.dp(this, 1)));

        LinearLayout centre = new LinearLayout(this);
        centre.setOrientation(LinearLayout.VERTICAL);
        centre.setGravity(Gravity.CENTER);

        timeView = new TextView(this);
        timeView.setTypeface(MaplStyle.frauncesSemiBold());
        timeView.setTextSize(TypedValue.COMPLEX_UNIT_SP, 68);
        timeView.setTextColor(style.ink);
        centre.addView(timeView);

        dateView = new TextView(this);
        dateView.setTypeface(MaplStyle.dmMedium());
        dateView.setTextSize(TypedValue.COMPLEX_UNIT_SP, 20);
        dateView.setTextColor(style.muted);
        centre.addView(dateView);

        root.addView(centre, new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, 0, 1f));
        setContentView(root);
        handler.post(tick);
    }

    @Override
    protected void onDestroy() {
        handler.removeCallbacks(tick);
        if (themeReceiver != null) unregisterReceiver(themeReceiver);
        super.onDestroy();
    }
}

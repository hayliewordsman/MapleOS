package org.maplos.clock;

import android.app.Activity;
import android.app.AlarmManager;
import android.app.AlertDialog;
import android.app.PendingIntent;
import android.app.TimePickerDialog;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.DialogInterface;
import android.content.Intent;
import android.content.SharedPreferences;
import android.graphics.drawable.ColorDrawable;
import android.media.Ringtone;
import android.media.RingtoneManager;
import android.net.Uri;
import android.os.Bundle;
import android.os.Handler;
import android.os.SystemClock;
import android.os.Vibrator;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.View;
import android.view.Window;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import android.widget.TimePicker;
import android.widget.Toast;

import org.maplos.mui.ui.MaplStyle;
import org.maplos.mui.ui.MaplThemeManager;
import org.maplos.mui.ui.MaplUiKit;

import java.text.SimpleDateFormat;
import java.util.ArrayList;
import java.util.Calendar;
import java.util.Date;
import java.util.List;
import java.util.Locale;
import java.util.TimeZone;

/**
 * mapl clock — Full 4-tab Clock for mUI legacy (API 17):
 *   1. Alarms (persistent alarms with AlarmManager scheduling, toggle, delete, dismiss)
 *   2. World Clock (live local + Canadian & global cities)
 *   3. Stopwatch (millisecond timer with Start / Pause / Lap / Reset & lap history)
 *   4. Timer (preset & custom countdown with real ringtone + vibration alert)
 */
public class MaplClockActivity extends Activity {
    private static final String PREFS = "mapl_clock_alarms";
    private static final String[] TABS = {"Alarms", "Clock", "Stopwatch", "Timer"};
    private static final String[][] WORLD_CITIES = {
            {"Vancouver", "America/Vancouver"},
            {"Calgary", "America/Edmonton"},
            {"Winnipeg", "America/Winnipeg"},
            {"Toronto", "America/Toronto"},
            {"Halifax", "America/Halifax"},
            {"St. John's", "America/St_Johns"},
            {"London", "Europe/London"},
            {"Tokyo", "Asia/Tokyo"}
    };

    private static final class AlarmItem {
        int id;
        int hour;
        int minute;
        boolean enabled;
        String label;
    }

    private MaplStyle style;
    private BroadcastReceiver themeReceiver;
    private int activeTab = 0;
    private LinearLayout tabBar;
    private LinearLayout contentPane;
    private final List<AlarmItem> alarms = new ArrayList<AlarmItem>();

    // Stopwatch state
    private boolean swRunning = false;
    private long swStartMs = 0L;
    private long swElapsedMs = 0L;
    private final List<String> swLaps = new ArrayList<String>();
    private TextView swDisplay;
    private LinearLayout swLapList;

    // Timer state
    private boolean timerRunning = false;
    private long timerRemainingMs = 5 * 60 * 1000L;
    private long timerEndMs = 0L;
    private TextView timerDisplay;

    // World clock views
    private TextView mainClockTime;
    private TextView mainClockDate;
    private final List<TextView> cityClockViews = new ArrayList<TextView>();

    private final Handler handler = new Handler();
    private final Runnable ticker = new Runnable() {
        @Override
        public void run() {
            updateLiveViews();
            handler.postDelayed(this, swRunning ? 50 : 250);
        }
    };

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        requestWindowFeature(Window.FEATURE_NO_TITLE);
        style = MaplStyle.of(this);
        getWindow().setBackgroundDrawable(new ColorDrawable(style.canvas));
        themeReceiver = MaplThemeManager.registerAutoRecreate(this);
        loadAlarms();
        buildUi();
        handler.post(ticker);
        checkRinging(getIntent());
    }

    @Override
    protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        checkRinging(intent);
    }

    @Override
    protected void onDestroy() {
        handler.removeCallbacks(ticker);
        if (themeReceiver != null) unregisterReceiver(themeReceiver);
        super.onDestroy();
    }

    private void checkRinging(Intent intent) {
        if (intent != null && intent.getBooleanExtra("alarm_ringing", false)) {
            String label = intent.getStringExtra("alarm_label");
            new AlertDialog.Builder(this)
                    .setTitle("mapl clock")
                    .setMessage(label != null ? label : "Alarm ringing")
                    .setPositiveButton("Dismiss", new DialogInterface.OnClickListener() {
                        @Override public void onClick(DialogInterface d, int w) {
                            MaplAlarmReceiver.stopRingtone();
                        }
                    })
                    .show();
        }
    }

    private void buildUi() {
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setBackgroundColor(style.canvas);

        LinearLayout bar = MaplUiKit.createToolbar(this, style, "clock");
        if (MaplAlarmReceiver.activeRingtone != null) {
            View sp = new View(this);
            bar.addView(sp, new LinearLayout.LayoutParams(0, 1, 1f));
            Button stopBtn = MaplUiKit.createPillButton(this, style, "Stop alarm", true);
            stopBtn.setOnClickListener(new View.OnClickListener() {
                @Override public void onClick(View v) { MaplAlarmReceiver.stopRingtone(); buildUi(); }
            });
            bar.addView(stopBtn);
        }
        root.addView(bar);

        // 4-tab switcher bar
        tabBar = new LinearLayout(this);
        tabBar.setOrientation(LinearLayout.HORIZONTAL);
        tabBar.setBackgroundColor(style.panel);
        int tp = MaplUiKit.dp(this, 8);
        tabBar.setPadding(tp, tp, tp, tp);
        root.addView(tabBar);

        View rule = new View(this);
        rule.setBackgroundColor(style.rule);
        root.addView(rule, new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, MaplUiKit.dp(this, 1)));

        ScrollView scroll = new ScrollView(this);
        contentPane = new LinearLayout(this);
        contentPane.setOrientation(LinearLayout.VERTICAL);
        int cp = MaplUiKit.dp(this, 20);
        contentPane.setPadding(cp, cp, cp, cp);
        scroll.addView(contentPane);
        root.addView(scroll, new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, 0, 1f));

        setContentView(root);
        renderTabs();
        renderTabContent();
    }

    private void renderTabs() {
        tabBar.removeAllViews();
        for (int i = 0; i < TABS.length; i++) {
            final int idx = i;
            boolean sel = (idx == activeTab);
            TextView tv = new TextView(this);
            tv.setText(TABS[i]);
            tv.setGravity(Gravity.CENTER);
            tv.setTypeface(sel ? MaplStyle.dmSemiBold() : MaplStyle.dmMedium());
            tv.setTextSize(TypedValue.COMPLEX_UNIT_SP, 15);
            tv.setTextColor(sel ? style.surface : style.muted);
            tv.setBackground(MaplUiKit.cardDrawable(this, sel ? style.accent : style.raised, 0, 14));
            int p = MaplUiKit.dp(this, 10);
            tv.setPadding(p, p, p, p);
            tv.setOnClickListener(new View.OnClickListener() {
                @Override public void onClick(View v) {
                    activeTab = idx;
                    renderTabs();
                    renderTabContent();
                }
            });
            LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, 1f);
            lp.setMargins(MaplUiKit.dp(this, 4), 0, MaplUiKit.dp(this, 4), 0);
            tabBar.addView(tv, lp);
        }
    }

    private void renderTabContent() {
        contentPane.removeAllViews();
        swDisplay = null;
        timerDisplay = null;
        mainClockTime = null;
        cityClockViews.clear();

        if (activeTab == 0) renderAlarmsTab();
        else if (activeTab == 1) renderWorldClockTab();
        else if (activeTab == 2) renderStopwatchTab();
        else renderTimerTab();
    }

    private void renderAlarmsTab() {
        Button addBtn = MaplUiKit.createPillButton(this, style, "+ Add alarm", true);
        addBtn.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) {
                Calendar now = Calendar.getInstance();
                new TimePickerDialog(MaplClockActivity.this, new TimePickerDialog.OnTimeSetListener() {
                    @Override public void onTimeSet(TimePicker view, int hourOfDay, int minute) {
                        AlarmItem item = new AlarmItem();
                        item.id = (int) (System.currentTimeMillis() % 100000);
                        item.hour = hourOfDay;
                        item.minute = minute;
                        item.enabled = true;
                        item.label = String.format(Locale.CANADA, "Alarm %02d:%02d", hourOfDay, minute);
                        alarms.add(item);
                        saveAlarms();
                        scheduleAlarm(item);
                        renderTabContent();
                    }
                }, now.get(Calendar.HOUR_OF_DAY), now.get(Calendar.MINUTE), true).show();
            }
        });
        contentPane.addView(addBtn);

        if (alarms.isEmpty()) {
            TextView empty = new TextView(this);
            empty.setText("No alarms set. Tap + Add alarm to create one.");
            empty.setTypeface(MaplStyle.dmRegular());
            empty.setTextColor(style.muted);
            empty.setPadding(0, MaplUiKit.dp(this, 18), 0, 0);
            contentPane.addView(empty);
            return;
        }

        for (final AlarmItem a : alarms) {
            LinearLayout card = new LinearLayout(this);
            card.setOrientation(LinearLayout.HORIZONTAL);
            card.setGravity(Gravity.CENTER_VERTICAL);
            card.setBackground(MaplUiKit.cardDrawable(this, style.surface, style.rule, 16));
            int p = MaplUiKit.dp(this, 16);
            card.setPadding(p, p, p, p);
            LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(
                    LinearLayout.LayoutParams.MATCH_PARENT, LinearLayout.LayoutParams.WRAP_CONTENT);
            lp.topMargin = MaplUiKit.dp(this, 10);
            card.setLayoutParams(lp);

            TextView time = new TextView(this);
            time.setText(String.format(Locale.CANADA, "%02d:%02d", a.hour, a.minute));
            time.setTypeface(MaplStyle.frauncesSemiBold());
            time.setTextSize(TypedValue.COMPLEX_UNIT_SP, 30);
            time.setTextColor(a.enabled ? style.ink : style.muted);
            card.addView(time, new LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, 1f));

            Button toggle = MaplUiKit.createPillButton(this, style, a.enabled ? "On" : "Off", a.enabled);
            toggle.setOnClickListener(new View.OnClickListener() {
                @Override public void onClick(View v) {
                    a.enabled = !a.enabled;
                    saveAlarms();
                    if (a.enabled) scheduleAlarm(a); else cancelAlarm(a);
                    renderTabContent();
                }
            });
            card.addView(toggle);

            View g = new View(this);
            card.addView(g, new LinearLayout.LayoutParams(MaplUiKit.dp(this, 8), 1));

            Button del = MaplUiKit.createPillButton(this, style, "Delete", false);
            del.setOnClickListener(new View.OnClickListener() {
                @Override public void onClick(View v) {
                    cancelAlarm(a);
                    alarms.remove(a);
                    saveAlarms();
                    renderTabContent();
                }
            });
            card.addView(del);
            contentPane.addView(card);
        }
    }

    private void renderWorldClockTab() {
        LinearLayout hero = new LinearLayout(this);
        hero.setOrientation(LinearLayout.VERTICAL);
        hero.setGravity(Gravity.CENTER_HORIZONTAL);
        hero.setBackground(MaplUiKit.cardDrawable(this, style.surface, style.rule, 18));
        int p = MaplUiKit.dp(this, 22);
        hero.setPadding(p, p, p, p);

        mainClockTime = new TextView(this);
        mainClockTime.setTypeface(MaplStyle.frauncesSemiBold());
        mainClockTime.setTextSize(TypedValue.COMPLEX_UNIT_SP, 58);
        mainClockTime.setTextColor(style.ink);
        hero.addView(mainClockTime);

        mainClockDate = new TextView(this);
        mainClockDate.setTypeface(MaplStyle.dmMedium());
        mainClockDate.setTextSize(TypedValue.COMPLEX_UNIT_SP, 16);
        mainClockDate.setTextColor(style.muted);
        hero.addView(mainClockDate);
        contentPane.addView(hero);

        for (String[] city : WORLD_CITIES) {
            LinearLayout row = new LinearLayout(this);
            row.setOrientation(LinearLayout.HORIZONTAL);
            row.setGravity(Gravity.CENTER_VERTICAL);
            row.setBackground(MaplUiKit.cardDrawable(this, style.surface, style.rule, 14));
            int rp = MaplUiKit.dp(this, 14);
            row.setPadding(rp, rp, rp, rp);
            LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(
                    LinearLayout.LayoutParams.MATCH_PARENT, LinearLayout.LayoutParams.WRAP_CONTENT);
            lp.topMargin = MaplUiKit.dp(this, 8);
            row.setLayoutParams(lp);

            TextView name = new TextView(this);
            name.setText(city[0]);
            name.setTypeface(MaplStyle.dmSemiBold());
            name.setTextSize(TypedValue.COMPLEX_UNIT_SP, 16);
            name.setTextColor(style.ink);
            row.addView(name, new LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, 1f));

            TextView ct = new TextView(this);
            ct.setTag(city[1]);
            ct.setTypeface(MaplStyle.frauncesSemiBold());
            ct.setTextSize(TypedValue.COMPLEX_UNIT_SP, 20);
            ct.setTextColor(style.accent);
            cityClockViews.add(ct);
            row.addView(ct);
            contentPane.addView(row);
        }
        updateLiveViews();
    }

    private void renderStopwatchTab() {
        LinearLayout card = new LinearLayout(this);
        card.setOrientation(LinearLayout.VERTICAL);
        card.setGravity(Gravity.CENTER_HORIZONTAL);
        card.setBackground(MaplUiKit.cardDrawable(this, style.surface, style.rule, 18));
        int p = MaplUiKit.dp(this, 24);
        card.setPadding(p, p, p, p);

        swDisplay = new TextView(this);
        swDisplay.setTypeface(MaplStyle.frauncesSemiBold());
        swDisplay.setTextSize(TypedValue.COMPLEX_UNIT_SP, 52);
        swDisplay.setTextColor(style.ink);
        card.addView(swDisplay);

        LinearLayout btns = new LinearLayout(this);
        btns.setOrientation(LinearLayout.HORIZONTAL);
        btns.setGravity(Gravity.CENTER);
        btns.setPadding(0, MaplUiKit.dp(this, 18), 0, 0);

        Button startStop = MaplUiKit.createPillButton(this, style, swRunning ? "Pause" : "Start", true);
        startStop.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) {
                if (swRunning) {
                    swElapsedMs += SystemClock.elapsedRealtime() - swStartMs;
                    swRunning = false;
                } else {
                    swStartMs = SystemClock.elapsedRealtime();
                    swRunning = true;
                }
                renderTabContent();
            }
        });
        btns.addView(startStop);

        View g1 = new View(this);
        btns.addView(g1, new LinearLayout.LayoutParams(MaplUiKit.dp(this, 10), 1));

        Button lapBtn = MaplUiKit.createPillButton(this, style, "Lap", false);
        lapBtn.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) {
                long ms = swElapsedMs + (swRunning ? (SystemClock.elapsedRealtime() - swStartMs) : 0);
                swLaps.add(0, "Lap " + (swLaps.size() + 1) + "   ·   " + formatMillis(ms));
                renderTabContent();
            }
        });
        btns.addView(lapBtn);

        View g2 = new View(this);
        btns.addView(g2, new LinearLayout.LayoutParams(MaplUiKit.dp(this, 10), 1));

        Button resetBtn = MaplUiKit.createPillButton(this, style, "Reset", false);
        resetBtn.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) {
                swRunning = false;
                swElapsedMs = 0L;
                swLaps.clear();
                renderTabContent();
            }
        });
        btns.addView(resetBtn);
        card.addView(btns);
        contentPane.addView(card);

        swLapList = new LinearLayout(this);
        swLapList.setOrientation(LinearLayout.VERTICAL);
        for (String lap : swLaps) {
            TextView tv = new TextView(this);
            tv.setText(lap);
            tv.setTypeface(MaplStyle.dmMedium());
            tv.setTextColor(style.ink);
            tv.setBackground(MaplUiKit.cardDrawable(this, style.surface, style.rule, 12));
            int lp = MaplUiKit.dp(this, 12);
            tv.setPadding(lp, lp, lp, lp);
            LinearLayout.LayoutParams params = new LinearLayout.LayoutParams(
                    LinearLayout.LayoutParams.MATCH_PARENT, LinearLayout.LayoutParams.WRAP_CONTENT);
            params.topMargin = MaplUiKit.dp(this, 6);
            swLapList.addView(tv, params);
        }
        contentPane.addView(swLapList);
        updateLiveViews();
    }

    private void renderTimerTab() {
        LinearLayout card = new LinearLayout(this);
        card.setOrientation(LinearLayout.VERTICAL);
        card.setGravity(Gravity.CENTER_HORIZONTAL);
        card.setBackground(MaplUiKit.cardDrawable(this, style.surface, style.rule, 18));
        int p = MaplUiKit.dp(this, 24);
        card.setPadding(p, p, p, p);

        timerDisplay = new TextView(this);
        timerDisplay.setTypeface(MaplStyle.frauncesSemiBold());
        timerDisplay.setTextSize(TypedValue.COMPLEX_UNIT_SP, 56);
        timerDisplay.setTextColor(style.ink);
        card.addView(timerDisplay);

        // Quick preset buttons
        LinearLayout presets = new LinearLayout(this);
        presets.setOrientation(LinearLayout.HORIZONTAL);
        presets.setGravity(Gravity.CENTER);
        presets.setPadding(0, MaplUiKit.dp(this, 14), 0, 0);
        for (final int mins : new int[]{1, 3, 5, 10, 15, 30}) {
            Button b = MaplUiKit.createPillButton(this, style, mins + "m", false);
            b.setOnClickListener(new View.OnClickListener() {
                @Override public void onClick(View v) {
                    timerRunning = false;
                    timerRemainingMs = mins * 60 * 1000L;
                    renderTabContent();
                }
            });
            LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(
                    LinearLayout.LayoutParams.WRAP_CONTENT, LinearLayout.LayoutParams.WRAP_CONTENT);
            lp.setMargins(MaplUiKit.dp(this, 4), 0, MaplUiKit.dp(this, 4), 0);
            presets.addView(b, lp);
        }
        card.addView(presets);

        LinearLayout btns = new LinearLayout(this);
        btns.setOrientation(LinearLayout.HORIZONTAL);
        btns.setGravity(Gravity.CENTER);
        btns.setPadding(0, MaplUiKit.dp(this, 16), 0, 0);

        Button goBtn = MaplUiKit.createPillButton(this, style, timerRunning ? "Pause" : "Start timer", true);
        goBtn.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) {
                if (timerRunning) {
                    timerRemainingMs = Math.max(0L, timerEndMs - SystemClock.elapsedRealtime());
                    timerRunning = false;
                } else {
                    if (timerRemainingMs <= 0) timerRemainingMs = 60 * 1000L;
                    timerEndMs = SystemClock.elapsedRealtime() + timerRemainingMs;
                    timerRunning = true;
                }
                renderTabContent();
            }
        });
        btns.addView(goBtn);

        View g = new View(this);
        btns.addView(g, new LinearLayout.LayoutParams(MaplUiKit.dp(this, 10), 1));

        Button resetBtn = MaplUiKit.createPillButton(this, style, "+1 min", false);
        resetBtn.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) {
                if (timerRunning) timerEndMs += 60 * 1000L;
                else timerRemainingMs += 60 * 1000L;
                updateLiveViews();
            }
        });
        btns.addView(resetBtn);
        card.addView(btns);
        contentPane.addView(card);
        updateLiveViews();
    }

    private void updateLiveViews() {
        if (mainClockTime != null) {
            Date now = new Date();
            mainClockTime.setText(new SimpleDateFormat("HH:mm:ss", Locale.CANADA).format(now));
            mainClockDate.setText(new SimpleDateFormat("EEEE, MMMM d, yyyy", Locale.CANADA).format(now));
            for (TextView tv : cityClockViews) {
                SimpleDateFormat sdf = new SimpleDateFormat("HH:mm", Locale.CANADA);
                sdf.setTimeZone(TimeZone.getTimeZone((String) tv.getTag()));
                tv.setText(sdf.format(now));
            }
        }
        if (swDisplay != null) {
            long ms = swElapsedMs + (swRunning ? (SystemClock.elapsedRealtime() - swStartMs) : 0);
            swDisplay.setText(formatMillis(ms));
        }
        if (timerRunning) {
            long rem = timerEndMs - SystemClock.elapsedRealtime();
            if (rem <= 0) {
                timerRunning = false;
                timerRemainingMs = 0L;
                onTimerFinished();
            } else {
                timerRemainingMs = rem;
            }
        }
        if (timerDisplay != null) {
            long totalSec = (timerRemainingMs + 999) / 1000;
            long h = totalSec / 3600;
            long m = (totalSec % 3600) / 60;
            long s = totalSec % 60;
            timerDisplay.setText(h > 0
                    ? String.format(Locale.CANADA, "%d:%02d:%02d", h, m, s)
                    : String.format(Locale.CANADA, "%02d:%02d", m, s));
        }
    }

    private void onTimerFinished() {
        Toast.makeText(this, "Timer complete!", Toast.LENGTH_LONG).show();
        try {
            Uri uri = RingtoneManager.getDefaultUri(RingtoneManager.TYPE_ALARM);
            if (uri != null) {
                Ringtone r = RingtoneManager.getRingtone(this, uri);
                if (r != null) {
                    MaplAlarmReceiver.activeRingtone = r;
                    r.play();
                }
            }
            Vibrator v = (Vibrator) getSystemService(Context.VIBRATOR_SERVICE);
            if (v != null && v.hasVibrator()) v.vibrate(new long[]{0, 400, 200, 400}, -1);
        } catch (Exception ignored) {}
        buildUi();
    }

    private static String formatMillis(long ms) {
        long tenths = (ms / 100) % 10;
        long sec = (ms / 1000) % 60;
        long min = (ms / 60000);
        return String.format(Locale.CANADA, "%02d:%02d.%d", min, sec, tenths);
    }

    private void scheduleAlarm(AlarmItem a) {
        Calendar cal = Calendar.getInstance();
        cal.set(Calendar.HOUR_OF_DAY, a.hour);
        cal.set(Calendar.MINUTE, a.minute);
        cal.set(Calendar.SECOND, 0);
        if (cal.getTimeInMillis() <= System.currentTimeMillis()) {
            cal.add(Calendar.DAY_OF_YEAR, 1);
        }
        Intent i = new Intent(this, MaplAlarmReceiver.class);
        i.putExtra("label", a.label);
        PendingIntent pi = PendingIntent.getBroadcast(this, a.id, i, PendingIntent.FLAG_UPDATE_CURRENT);
        AlarmManager am = (AlarmManager) getSystemService(Context.ALARM_SERVICE);
        if (am != null) am.set(AlarmManager.RTC_WAKEUP, cal.getTimeInMillis(), pi);
    }

    private void cancelAlarm(AlarmItem a) {
        Intent i = new Intent(this, MaplAlarmReceiver.class);
        PendingIntent pi = PendingIntent.getBroadcast(this, a.id, i, PendingIntent.FLAG_UPDATE_CURRENT);
        AlarmManager am = (AlarmManager) getSystemService(Context.ALARM_SERVICE);
        if (am != null) am.cancel(pi);
    }

    private void saveAlarms() {
        StringBuilder sb = new StringBuilder();
        for (AlarmItem a : alarms) {
            sb.append(a.id).append('|').append(a.hour).append('|').append(a.minute)
              .append('|').append(a.enabled ? 1 : 0).append('|').append(a.label).append('\n');
        }
        getSharedPreferences(PREFS, MODE_PRIVATE).edit().putString("list", sb.toString()).apply();
    }

    private void loadAlarms() {
        alarms.clear();
        String raw = getSharedPreferences(PREFS, MODE_PRIVATE).getString("list", "");
        for (String line : raw.split("\n")) {
            String[] parts = line.split("\\|");
            if (parts.length >= 5) {
                AlarmItem a = new AlarmItem();
                a.id = Integer.parseInt(parts[0]);
                a.hour = Integer.parseInt(parts[1]);
                a.minute = Integer.parseInt(parts[2]);
                a.enabled = "1".equals(parts[3]);
                a.label = parts[4];
                alarms.add(a);
            }
        }
    }
}

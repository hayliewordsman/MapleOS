package org.maplos.music;

import android.app.Activity;
import android.content.BroadcastReceiver;
import android.database.Cursor;
import android.media.MediaPlayer;
import android.os.Bundle;
import android.os.Environment;
import android.provider.MediaStore;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.View;
import android.view.Window;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;

import org.maplos.mui.ui.MaplStyle;
import org.maplos.mui.ui.MaplThemeManager;
import org.maplos.mui.ui.MaplUiKit;

import java.io.File;
import java.io.IOException;
import java.util.ArrayList;
import java.util.List;

/**
 * mapl music — Ported from MapleOS shell/Music.qml to Android 4.2.2 (API 17).
 * Scans MediaStore & /sdcard/Music, presents a warm maple split-pane play queue,
 * and drives native MediaPlayer playback with zero Holo chrome.
 */
public class MaplMusicActivity extends Activity {
    private static final class Track {
        final String title;
        final String artist;
        final String path;
        Track(String title, String artist, String path) {
            this.title = title; this.artist = artist; this.path = path;
        }
    }

    private MaplStyle style;
    private BroadcastReceiver themeReceiver;
    private final List<Track> queue = new ArrayList<Track>();
    private MediaPlayer player;
    private int currentIndex = -1;
    private TextView nowTitle;
    private TextView nowArtist;
    private Button playBtn;
    private LinearLayout queueList;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        requestWindowFeature(Window.FEATURE_NO_TITLE);
        style = MaplStyle.of(this);
        themeReceiver = MaplThemeManager.registerAutoRecreate(this);
        scanTracks();
        buildUi();
    }

    @Override
    protected void onDestroy() {
        if (player != null) {
            player.release();
            player = null;
        }
        if (themeReceiver != null) unregisterReceiver(themeReceiver);
        super.onDestroy();
    }

    private void scanTracks() {
        queue.clear();
        String[] proj = {
                MediaStore.Audio.Media.TITLE,
                MediaStore.Audio.Media.ARTIST,
                MediaStore.Audio.Media.DATA
        };
        Cursor c = getContentResolver().query(
                MediaStore.Audio.Media.EXTERNAL_CONTENT_URI, proj,
                MediaStore.Audio.Media.IS_MUSIC + "!= 0", null,
                MediaStore.Audio.Media.TITLE + " ASC");
        if (c != null) {
            while (c.moveToNext()) {
                queue.add(new Track(c.getString(0), c.getString(1), c.getString(2)));
            }
            c.close();
        }
        if (queue.isEmpty()) {
            File musicDir = new File(Environment.getExternalStorageDirectory(), "Music");
            File[] files = musicDir.listFiles();
            if (files != null) {
                for (File f : files) {
                    String n = f.getName().toLowerCase();
                    if (n.endsWith(".mp3") || n.endsWith(".ogg") || n.endsWith(".flac") || n.endsWith(".wav")) {
                        queue.add(new Track(f.getName(), "Local folder", f.getAbsolutePath()));
                    }
                }
            }
        }
    }

    private void buildUi() {
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setBackgroundColor(style.paper);
        root.addView(MaplUiKit.createToolbar(this, style, "music"));

        View topRule = new View(this);
        topRule.setBackgroundColor(style.rule);
        root.addView(topRule, new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, MaplUiKit.dp(this, 1)));

        // Now-playing banner
        LinearLayout hero = new LinearLayout(this);
        hero.setOrientation(LinearLayout.VERTICAL);
        hero.setBackground(MaplUiKit.cardDrawable(this, style.panel, style.rule, 18));
        int p = MaplUiKit.dp(this, 18);
        hero.setPadding(p, p, p, p);
        LinearLayout.LayoutParams hlp = new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, LinearLayout.LayoutParams.WRAP_CONTENT);
        hlp.setMargins(p, p, p, MaplUiKit.dp(this, 10));
        hero.setLayoutParams(hlp);

        nowTitle = new TextView(this);
        nowTitle.setText(queue.isEmpty() ? "No tracks in Music folder" : "Select a track");
        nowTitle.setTypeface(MaplStyle.frauncesSemiBold());
        nowTitle.setTextSize(TypedValue.COMPLEX_UNIT_SP, 22);
        nowTitle.setTextColor(style.ink);
        hero.addView(nowTitle);

        nowArtist = new TextView(this);
        nowArtist.setText("Place MP3, OGG, FLAC, or WAV files in /sdcard/Music");
        nowArtist.setTypeface(MaplStyle.dmRegular());
        nowArtist.setTextSize(TypedValue.COMPLEX_UNIT_SP, 14);
        nowArtist.setTextColor(style.muted);
        hero.addView(nowArtist);
        root.addView(hero);

        ScrollView scroll = new ScrollView(this);
        queueList = new LinearLayout(this);
        queueList.setOrientation(LinearLayout.VERTICAL);
        queueList.setPadding(p, 0, p, p);
        scroll.addView(queueList);
        root.addView(scroll, new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, 0, 1f));

        View botRule = new View(this);
        botRule.setBackgroundColor(style.rule);
        root.addView(botRule, new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, MaplUiKit.dp(this, 1)));

        LinearLayout controls = new LinearLayout(this);
        controls.setOrientation(LinearLayout.HORIZONTAL);
        controls.setGravity(Gravity.CENTER);
        controls.setBackgroundColor(style.panel);
        int cp = MaplUiKit.dp(this, 12);
        controls.setPadding(cp, cp, cp, cp);

        Button prevBtn = MaplUiKit.createPillButton(this, style, "Previous", false);
        prevBtn.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) { step(-1); }
        });
        controls.addView(prevBtn);

        View g1 = new View(this);
        controls.addView(g1, new LinearLayout.LayoutParams(MaplUiKit.dp(this, 12), 1));

        playBtn = MaplUiKit.createPillButton(this, style, "Play", true);
        playBtn.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) { togglePlay(); }
        });
        controls.addView(playBtn);

        View g2 = new View(this);
        controls.addView(g2, new LinearLayout.LayoutParams(MaplUiKit.dp(this, 12), 1));

        Button nextBtn = MaplUiKit.createPillButton(this, style, "Next", false);
        nextBtn.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) { step(1); }
        });
        controls.addView(nextBtn);

        root.addView(controls);
        setContentView(root);
        renderQueue();
    }

    private void renderQueue() {
        queueList.removeAllViews();
        for (int i = 0; i < queue.size(); i++) {
            final int idx = i;
            Track t = queue.get(i);
            boolean active = (i == currentIndex);
            TextView row = new TextView(this);
            row.setText((i + 1) + ".  " + t.title + "  ·  " + t.artist);
            row.setTypeface(active ? MaplStyle.dmSemiBold() : MaplStyle.dmRegular());
            row.setTextSize(TypedValue.COMPLEX_UNIT_SP, 15);
            row.setTextColor(active ? style.accentText : style.ink);
            row.setBackground(MaplUiKit.cardDrawable(this, active ? style.selected : style.surface, style.rule, 12));
            int pad = MaplUiKit.dp(this, 14);
            row.setPadding(pad, pad, pad, pad);
            LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(
                    LinearLayout.LayoutParams.MATCH_PARENT, LinearLayout.LayoutParams.WRAP_CONTENT);
            lp.bottomMargin = MaplUiKit.dp(this, 6);
            row.setLayoutParams(lp);
            row.setOnClickListener(new View.OnClickListener() {
                @Override public void onClick(View v) { playIndex(idx); }
            });
            queueList.addView(row);
        }
    }

    private void playIndex(int idx) {
        if (idx < 0 || idx >= queue.size()) return;
        currentIndex = idx;
        Track t = queue.get(idx);
        if (player == null) player = new MediaPlayer();
        try {
            player.reset();
            player.setDataSource(t.path);
            player.prepare();
            player.start();
            player.setOnCompletionListener(new MediaPlayer.OnCompletionListener() {
                @Override public void onCompletion(MediaPlayer mp) { step(1); }
            });
            nowTitle.setText(t.title);
            nowArtist.setText(t.artist);
            playBtn.setText("Pause");
            renderQueue();
        } catch (IOException ignored) {}
    }

    private void togglePlay() {
        if (queue.isEmpty()) return;
        if (currentIndex < 0) {
            playIndex(0);
            return;
        }
        if (player != null && player.isPlaying()) {
            player.pause();
            playBtn.setText("Play");
        } else if (player != null) {
            player.start();
            playBtn.setText("Pause");
        }
    }

    private void step(int delta) {
        if (queue.isEmpty()) return;
        int next = (currentIndex + delta + queue.size()) % queue.size();
        playIndex(next);
    }
}

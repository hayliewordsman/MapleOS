package org.maplos.keyboard;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.content.SharedPreferences;
import android.inputmethodservice.InputMethodService;
import android.os.Handler;
import android.os.SystemClock;
import android.os.Vibrator;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.KeyEvent;
import android.view.MotionEvent;
import android.view.View;
import android.view.inputmethod.EditorInfo;
import android.view.inputmethod.InputConnection;
import android.widget.LinearLayout;
import android.widget.TextView;

import org.maplos.mui.ui.MaplStyle;
import org.maplos.mui.ui.MaplUiKit;

import java.util.HashMap;
import java.util.Map;

/**
 * mapl keyboard — Zero-Holo software keyboard (InputMethodService) for mUI legacy
 * (Android 4.2.2 / API 17).
 *
 * Features:
 *  - Light maple default + live Dark maple theme switching
 *  - DM Sans keycaps with tactile press highlights
 *  - Tap Shift for one capital, double-tap for Caps Lock
 *  - Hold Backspace for smooth repeat deletion
 *  - Long-press vowels / c for inline Canadian French accents (é è ê ë à â ç ô ù û)
 *  - Numbers/Symbols (?123) and Extended Symbols (=\<) layers
 *  - Optional Terminal / VNC utility row (Esc, Tab, Ctrl, arrows, /, |, ~)
 */
public class MaplKeyboardService extends InputMethodService {
    public static final String PREFS = "mapl_keyboard_prefs";
    public static final String KEY_HAPTIC = "haptic";
    public static final String KEY_TERM_ROW = "term_row";

    private static final int MODE_ALPHA = 0;
    private static final int MODE_SYM1 = 1;
    private static final int MODE_SYM2 = 2;

    private static final int SHIFT_OFF = 0;
    private static final int SHIFT_ONCE = 1;
    private static final int SHIFT_CAPS = 2;

    private static final String[][] ALPHA_ROWS = {
            {"q", "w", "e", "r", "t", "y", "u", "i", "o", "p"},
            {"a", "s", "d", "f", "g", "h", "j", "k", "l"},
            {"SHIFT", "z", "x", "c", "v", "b", "n", "m", "DEL"}
    };

    private static final String[][] SYM1_ROWS = {
            {"1", "2", "3", "4", "5", "6", "7", "8", "9", "0"},
            {"@", "#", "$", "%", "&", "-", "+", "(", ")"},
            {"SYM2", "*", "\"", "'", ":", ";", "!", "?", "DEL"}
    };

    private static final String[][] SYM2_ROWS = {
            {"~", "`", "|", "•", "°", "«", "»", "{", "}", "^"},
            {"£", "¢", "€", "_", "=", "[", "]", "\\", "/"},
            {"SYM1", "<", ">", "—", "…", "©", "®", "™", "DEL"}
    };

    private static final String[] TERM_KEYS = {
            "ESC", "TAB", "CTRL", "←", "↓", "↑", "→", "/", "|", "~"
    };

    private static final Map<String, String[]> ACCENTS = new HashMap<String, String[]>();
    static {
        ACCENTS.put("e", new String[]{"é", "è", "ê", "ë"});
        ACCENTS.put("a", new String[]{"à", "â", "æ", "ä"});
        ACCENTS.put("u", new String[]{"ù", "û", "ü"});
        ACCENTS.put("i", new String[]{"î", "ï"});
        ACCENTS.put("o", new String[]{"ô", "œ", "ö"});
        ACCENTS.put("c", new String[]{"ç"});
        ACCENTS.put("n", new String[]{"ñ"});
        ACCENTS.put(".", new String[]{",", "?", "!", "…", "@", ".ca", ".com"});
    }

    private MaplStyle style;
    private BroadcastReceiver themeReceiver;
    private LinearLayout rootTray;
    private LinearLayout accentStrip;
    private LinearLayout termStrip;
    private LinearLayout keysContainer;

    private int mode = MODE_ALPHA;
    private int shiftState = SHIFT_OFF;
    private long lastShiftTapMs = 0L;
    private boolean ctrlArmed = false;
    private boolean showTermRow = false;
    private boolean hapticEnabled = true;
    private String actionLabel = "return";
    private int currentImeAction = EditorInfo.IME_ACTION_NONE;

    private final Handler repeatHandler = new Handler();
    private boolean deletingHeld = false;
    private final Runnable repeatDelete = new Runnable() {
        @Override
        public void run() {
            if (!deletingHeld) return;
            deleteBackward();
            repeatHandler.postDelayed(this, 65);
        }
    };

    @Override
    public void onCreate() {
        super.onCreate();
        style = MaplStyle.of(this);
        loadPrefs();
        themeReceiver = new BroadcastReceiver() {
            @Override
            public void onReceive(Context context, Intent intent) {
                style = MaplStyle.of(MaplKeyboardService.this);
                if (rootTray != null) rebuildKeyboard();
            }
        };
        registerReceiver(themeReceiver, new IntentFilter(MaplStyle.ACTION_THEME_CHANGED));
    }

    @Override
    public void onDestroy() {
        deletingHeld = false;
        repeatHandler.removeCallbacks(repeatDelete);
        if (themeReceiver != null) unregisterReceiver(themeReceiver);
        super.onDestroy();
    }

    private void loadPrefs() {
        SharedPreferences p = getSharedPreferences(PREFS, MODE_PRIVATE);
        hapticEnabled = p.getBoolean(KEY_HAPTIC, true);
        showTermRow = p.getBoolean(KEY_TERM_ROW, false);
    }

    @Override
    public View onCreateInputView() {
        style = MaplStyle.of(this);
        loadPrefs();
        rootTray = new LinearLayout(this);
        rootTray.setOrientation(LinearLayout.VERTICAL);
        rebuildKeyboard();
        return rootTray;
    }

    @Override
    public void onStartInputView(EditorInfo info, boolean restarting) {
        super.onStartInputView(info, restarting);
        style = MaplStyle.of(this);
        loadPrefs();
        mode = MODE_ALPHA;
        ctrlArmed = false;

        int imeOpts = info != null ? (info.imeOptions & EditorInfo.IME_MASK_ACTION) : EditorInfo.IME_ACTION_NONE;
        currentImeAction = imeOpts;
        switch (imeOpts) {
            case EditorInfo.IME_ACTION_GO:     actionLabel = "go"; break;
            case EditorInfo.IME_ACTION_SEARCH: actionLabel = "search"; break;
            case EditorInfo.IME_ACTION_SEND:   actionLabel = "send"; break;
            case EditorInfo.IME_ACTION_NEXT:   actionLabel = "next"; break;
            case EditorInfo.IME_ACTION_DONE:   actionLabel = "done"; break;
            default:                           actionLabel = "return"; break;
        }
        // Auto-capitalise first character when requested by field
        InputConnection ic = getCurrentInputConnection();
        if (info != null && ic != null && ic.getCursorCapsMode(info.inputType) != 0) {
            shiftState = SHIFT_ONCE;
        } else {
            shiftState = SHIFT_OFF;
        }
        if (rootTray != null) rebuildKeyboard();
    }

    private void rebuildKeyboard() {
        rootTray.removeAllViews();
        rootTray.setBackgroundColor(style.canvas);

        View topRule = new View(this);
        topRule.setBackgroundColor(style.rule);
        rootTray.addView(topRule, new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, MaplUiKit.dp(this, 1)));

        // Compact utility header bar: wordmark + Canadian accent hint + Term/VNC row toggle + Hide
        LinearLayout header = new LinearLayout(this);
        header.setOrientation(LinearLayout.HORIZONTAL);
        header.setGravity(Gravity.CENTER_VERTICAL);
        header.setBackgroundColor(style.panel);
        int hp = MaplUiKit.dp(this, 8);
        header.setPadding(MaplUiKit.dp(this, 12), MaplUiKit.dp(this, 5), MaplUiKit.dp(this, 10), MaplUiKit.dp(this, 5));

        TextView mark = MaplUiKit.createHeaderWordmark(this, style, "keyboard", 13);
        mark.setTextColor(style.muted);
        header.addView(mark);

        View sp = new View(this);
        header.addView(sp, new LinearLayout.LayoutParams(0, 1, 1f));

        header.addView(makeChip(showTermRow ? "term bar ✓" : "term bar", showTermRow, new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                showTermRow = !showTermRow;
                getSharedPreferences(PREFS, MODE_PRIVATE).edit().putBoolean(KEY_TERM_ROW, showTermRow).apply();
                rebuildKeyboard();
            }
        }));

        View g = new View(this);
        header.addView(g, new LinearLayout.LayoutParams(MaplUiKit.dp(this, 6), 1));

        header.addView(makeChip("hide", false, new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                requestHideSelf(0);
            }
        }));
        rootTray.addView(header);

        // Inline Canadian French accent bar (shown on long-press of a/e/i/o/u/c/n/.)
        accentStrip = new LinearLayout(this);
        accentStrip.setOrientation(LinearLayout.HORIZONTAL);
        accentStrip.setGravity(Gravity.CENTER);
        accentStrip.setBackgroundColor(style.selected);
        accentStrip.setPadding(hp, MaplUiKit.dp(this, 6), hp, MaplUiKit.dp(this, 6));
        accentStrip.setVisibility(View.GONE);
        rootTray.addView(accentStrip);

        // Optional Terminal / VNC key bar (Esc, Tab, Ctrl, Arrows, /, |, ~)
        termStrip = new LinearLayout(this);
        termStrip.setOrientation(LinearLayout.HORIZONTAL);
        termStrip.setPadding(MaplUiKit.dp(this, 6), MaplUiKit.dp(this, 6), MaplUiKit.dp(this, 6), 0);
        termStrip.setVisibility(showTermRow ? View.VISIBLE : View.GONE);
        for (final String tk : TERM_KEYS) {
            boolean active = "CTRL".equals(tk) && ctrlArmed;
            TextView key = buildKeyView(tk.toLowerCase(), active, true, false);
            key.setTextSize(TypedValue.COMPLEX_UNIT_SP, 12);
            key.setOnClickListener(new View.OnClickListener() {
                @Override
                public void onClick(View v) {
                    tapHaptic();
                    handleTermKey(tk);
                }
            });
            LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(0, MaplUiKit.dp(this, 36), 1f);
            lp.setMargins(MaplUiKit.dp(this, 2), 0, MaplUiKit.dp(this, 2), 0);
            termStrip.addView(key, lp);
        }
        rootTray.addView(termStrip);

        // Main key grid
        keysContainer = new LinearLayout(this);
        keysContainer.setOrientation(LinearLayout.VERTICAL);
        keysContainer.setPadding(MaplUiKit.dp(this, 6), MaplUiKit.dp(this, 6),
                MaplUiKit.dp(this, 6), MaplUiKit.dp(this, 10));
        rootTray.addView(keysContainer);
        renderKeyRows();
    }

    private TextView makeChip(String label, boolean active, View.OnClickListener click) {
        TextView tv = new TextView(this);
        tv.setText(label);
        tv.setTypeface(MaplStyle.dmMedium());
        tv.setTextSize(TypedValue.COMPLEX_UNIT_SP, 12);
        tv.setTextColor(active ? style.surface : style.muted);
        tv.setBackground(MaplUiKit.cardDrawable(this, active ? style.accent : style.raised, 0, 10));
        tv.setPadding(MaplUiKit.dp(this, 10), MaplUiKit.dp(this, 4), MaplUiKit.dp(this, 10), MaplUiKit.dp(this, 4));
        tv.setOnClickListener(click);
        return tv;
    }

    private void renderKeyRows() {
        keysContainer.removeAllViews();
        String[][] rows = (mode == MODE_ALPHA) ? ALPHA_ROWS
                : (mode == MODE_SYM1) ? SYM1_ROWS : SYM2_ROWS;

        int keyHeight = MaplUiKit.dp(this, 48);
        int gap = MaplUiKit.dp(this, 3);

        for (int r = 0; r < rows.length; r++) {
            LinearLayout row = new LinearLayout(this);
            row.setOrientation(LinearLayout.HORIZONTAL);
            row.setGravity(Gravity.CENTER);
            int sideInset = (r == 1 && mode == MODE_ALPHA) ? MaplUiKit.dp(this, 18) : 0;
            row.setPadding(sideInset, 0, sideInset, MaplUiKit.dp(this, 6));

            for (final String code : rows[r]) {
                boolean isSpecial = "SHIFT".equals(code) || "DEL".equals(code)
                        || "SYM1".equals(code) || "SYM2".equals(code);
                boolean isAccent = ("SHIFT".equals(code) && shiftState != SHIFT_OFF);
                float weight = isSpecial ? 1.5f : 1f;

                String label = displayLabel(code);
                final TextView key = buildKeyView(label, isAccent, isSpecial, false);

                if ("DEL".equals(code)) {
                    key.setOnTouchListener(new View.OnTouchListener() {
                        @Override
                        public boolean onTouch(View v, MotionEvent event) {
                            if (event.getAction() == MotionEvent.ACTION_DOWN) {
                                tapHaptic();
                                setPressedStyle(key, true, true, false);
                                deleteBackward();
                                deletingHeld = true;
                                repeatHandler.removeCallbacks(repeatDelete);
                                repeatHandler.postDelayed(repeatDelete, 360);
                                return true;
                            } else if (event.getAction() == MotionEvent.ACTION_UP
                                    || event.getAction() == MotionEvent.ACTION_CANCEL) {
                                deletingHeld = false;
                                repeatHandler.removeCallbacks(repeatDelete);
                                setPressedStyle(key, false, true, false);
                                return true;
                            }
                            return false;
                        }
                    });
                } else {
                    attachPressVisual(key, isAccent, isSpecial, false);
                    key.setOnClickListener(new View.OnClickListener() {
                        @Override
                        public void onClick(View v) {
                            tapHaptic();
                            accentStrip.setVisibility(View.GONE);
                            handleKey(code);
                        }
                    });
                    if (mode == MODE_ALPHA && ACCENTS.containsKey(code)) {
                        key.setOnLongClickListener(new View.OnLongClickListener() {
                            @Override
                            public boolean onLongClick(View v) {
                                tapHaptic();
                                showAccents(code);
                                return true;
                            }
                        });
                    }
                }

                LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(0, keyHeight, weight);
                lp.setMargins(gap, 0, gap, 0);
                row.addView(key, lp);
            }
            keysContainer.addView(row);
        }

        // Bottom row: ?123/abc, comma, spacebar (Canadian English), period, Enter/Action
        LinearLayout bottom = new LinearLayout(this);
        bottom.setOrientation(LinearLayout.HORIZONTAL);
        bottom.setGravity(Gravity.CENTER);

        TextView modeKey = buildKeyView(mode == MODE_ALPHA ? "?123" : "abc", false, true, false);
        attachPressVisual(modeKey, false, true, false);
        modeKey.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                tapHaptic();
                accentStrip.setVisibility(View.GONE);
                mode = (mode == MODE_ALPHA) ? MODE_SYM1 : MODE_ALPHA;
                renderKeyRows();
            }
        });
        addBottomKey(bottom, modeKey, 1.5f, keyHeight, gap);

        TextView commaKey = buildKeyView(",", false, true, false);
        attachPressVisual(commaKey, false, true, false);
        commaKey.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) { tapHaptic(); commitChar(","); }
        });
        addBottomKey(bottom, commaKey, 1.0f, keyHeight, gap);

        TextView spaceKey = buildKeyView("English (Canada)", false, false, false);
        spaceKey.setTextSize(TypedValue.COMPLEX_UNIT_SP, 13);
        spaceKey.setTextColor(style.muted);
        attachPressVisual(spaceKey, false, false, false);
        spaceKey.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) {
                tapHaptic();
                accentStrip.setVisibility(View.GONE);
                commitChar(" ");
            }
        });
        addBottomKey(bottom, spaceKey, 4.6f, keyHeight, gap);

        TextView dotKey = buildKeyView(".", false, true, false);
        attachPressVisual(dotKey, false, true, false);
        dotKey.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) { tapHaptic(); commitChar("."); }
        });
        dotKey.setOnLongClickListener(new View.OnLongClickListener() {
            @Override public boolean onLongClick(View v) { tapHaptic(); showAccents("."); return true; }
        });
        addBottomKey(bottom, dotKey, 1.0f, keyHeight, gap);

        TextView enterKey = buildKeyView(actionLabel, true, true, true);
        enterKey.setTextSize(TypedValue.COMPLEX_UNIT_SP, 14);
        attachPressVisual(enterKey, true, true, true);
        enterKey.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) {
                tapHaptic();
                accentStrip.setVisibility(View.GONE);
                handleEnter();
            }
        });
        addBottomKey(bottom, enterKey, 1.9f, keyHeight, gap);

        keysContainer.addView(bottom);
    }

    private void addBottomKey(LinearLayout row, View key, float weight, int h, int gap) {
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(0, h, weight);
        lp.setMargins(gap, 0, gap, 0);
        row.addView(key, lp);
    }

    private String displayLabel(String code) {
        if ("SHIFT".equals(code)) return shiftState == SHIFT_CAPS ? "CAPS" : (shiftState == SHIFT_ONCE ? "⇧" : "shift");
        if ("DEL".equals(code)) return "⌫";
        if ("SYM1".equals(code)) return "?123";
        if ("SYM2".equals(code)) return "=\\<";
        if (mode == MODE_ALPHA && shiftState != SHIFT_OFF) return code.toUpperCase();
        return code;
    }

    private TextView buildKeyView(String label, boolean accent, boolean special, boolean primaryAction) {
        TextView tv = new TextView(this);
        tv.setText(label);
        tv.setGravity(Gravity.CENTER);
        tv.setSingleLine(true);
        tv.setTypeface((accent || primaryAction) ? MaplStyle.dmSemiBold() : MaplStyle.dmMedium());
        tv.setTextSize(TypedValue.COMPLEX_UNIT_SP, special ? 15 : 19);
        setPressedStyle(tv, false, special, accent || primaryAction);
        return tv;
    }

    private void setPressedStyle(TextView tv, boolean pressed, boolean special, boolean accent) {
        int bg;
        int fg;
        if (accent) {
            bg = pressed ? style.accentText : style.accent;
            fg = style.surface;
        } else if (pressed) {
            bg = style.selected;
            fg = style.accentText;
        } else if (special) {
            bg = style.raised;
            fg = style.ink;
        } else {
            bg = style.surface;
            fg = style.ink;
        }
        tv.setBackground(MaplUiKit.cardDrawable(this, bg, accent ? 0 : style.rule, 10));
        tv.setTextColor(fg);
    }

    private void attachPressVisual(final TextView tv, final boolean accent,
                                   final boolean special, final boolean primaryAction) {
        tv.setOnTouchListener(new View.OnTouchListener() {
            @Override
            public boolean onTouch(View v, MotionEvent event) {
                if (event.getAction() == MotionEvent.ACTION_DOWN) {
                    setPressedStyle(tv, true, special, accent || primaryAction);
                } else if (event.getAction() == MotionEvent.ACTION_UP
                        || event.getAction() == MotionEvent.ACTION_CANCEL) {
                    setPressedStyle(tv, false, special, accent || primaryAction);
                }
                return false;
            }
        });
    }

    private void showAccents(String base) {
        String[] opts = ACCENTS.get(base);
        if (opts == null) return;
        accentStrip.removeAllViews();
        for (final String ch : opts) {
            final String out = (shiftState != SHIFT_OFF && ch.length() == 1) ? ch.toUpperCase() : ch;
            TextView tv = new TextView(this);
            tv.setText(out);
            tv.setTypeface(MaplStyle.dmSemiBold());
            tv.setTextSize(TypedValue.COMPLEX_UNIT_SP, 18);
            tv.setTextColor(style.accentText);
            tv.setGravity(Gravity.CENTER);
            tv.setBackground(MaplUiKit.cardDrawable(this, style.surface, style.rule, 10));
            tv.setPadding(MaplUiKit.dp(this, 14), MaplUiKit.dp(this, 6),
                    MaplUiKit.dp(this, 14), MaplUiKit.dp(this, 6));
            tv.setOnClickListener(new View.OnClickListener() {
                @Override
                public void onClick(View v) {
                    tapHaptic();
                    commitChar(out);
                    accentStrip.setVisibility(View.GONE);
                    if (shiftState == SHIFT_ONCE) {
                        shiftState = SHIFT_OFF;
                        renderKeyRows();
                    }
                }
            });
            LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(
                    LinearLayout.LayoutParams.WRAP_CONTENT, LinearLayout.LayoutParams.WRAP_CONTENT);
            lp.setMargins(MaplUiKit.dp(this, 4), 0, MaplUiKit.dp(this, 4), 0);
            accentStrip.addView(tv, lp);
        }
        accentStrip.setVisibility(View.VISIBLE);
    }

    private void handleKey(String code) {
        if ("SHIFT".equals(code)) {
            long now = SystemClock.uptimeMillis();
            if (shiftState == SHIFT_ONCE && (now - lastShiftTapMs) < 380) {
                shiftState = SHIFT_CAPS;
            } else if (shiftState == SHIFT_OFF) {
                shiftState = SHIFT_ONCE;
            } else {
                shiftState = SHIFT_OFF;
            }
            lastShiftTapMs = now;
            renderKeyRows();
            return;
        }
        if ("SYM2".equals(code)) {
            mode = MODE_SYM2;
            renderKeyRows();
            return;
        }
        if ("SYM1".equals(code)) {
            mode = MODE_SYM1;
            renderKeyRows();
            return;
        }

        if (ctrlArmed && code.length() == 1) {
            char ch = Character.toLowerCase(code.charAt(0));
            ctrlArmed = false;
            rebuildKeyboard();
            if (ch >= 'a' && ch <= 'z') {
                commitChar(String.valueOf((char) (ch - 'a' + 1)));
                return;
            }
        }

        String out = (mode == MODE_ALPHA && shiftState != SHIFT_OFF) ? code.toUpperCase() : code;
        commitChar(out);
        if (shiftState == SHIFT_ONCE) {
            shiftState = SHIFT_OFF;
            renderKeyRows();
        }
    }

    private void handleTermKey(String tk) {
        InputConnection ic = getCurrentInputConnection();
        if (ic == null) return;
        if ("CTRL".equals(tk)) {
            ctrlArmed = !ctrlArmed;
            rebuildKeyboard();
        } else if ("ESC".equals(tk)) {
            sendDownUpKeyEvents(KeyEvent.KEYCODE_ESCAPE);
        } else if ("TAB".equals(tk)) {
            sendDownUpKeyEvents(KeyEvent.KEYCODE_TAB);
        } else if ("←".equals(tk)) {
            sendDownUpKeyEvents(KeyEvent.KEYCODE_DPAD_LEFT);
        } else if ("↓".equals(tk)) {
            sendDownUpKeyEvents(KeyEvent.KEYCODE_DPAD_DOWN);
        } else if ("↑".equals(tk)) {
            sendDownUpKeyEvents(KeyEvent.KEYCODE_DPAD_UP);
        } else if ("→".equals(tk)) {
            sendDownUpKeyEvents(KeyEvent.KEYCODE_DPAD_RIGHT);
        } else {
            ic.commitText(tk, 1);
        }
    }

    private void commitChar(String text) {
        InputConnection ic = getCurrentInputConnection();
        if (ic != null) ic.commitText(text, 1);
    }

    private void deleteBackward() {
        InputConnection ic = getCurrentInputConnection();
        if (ic == null) return;
        CharSequence selected = ic.getSelectedText(0);
        if (selected != null && selected.length() > 0) {
            ic.commitText("", 1);
        } else {
            ic.deleteSurroundingText(1, 0);
        }
    }

    private void handleEnter() {
        InputConnection ic = getCurrentInputConnection();
        if (ic == null) return;
        if (currentImeAction != EditorInfo.IME_ACTION_NONE
                && currentImeAction != EditorInfo.IME_ACTION_UNSPECIFIED) {
            ic.performEditorAction(currentImeAction);
        } else {
            sendDownUpKeyEvents(KeyEvent.KEYCODE_ENTER);
        }
    }

    private void tapHaptic() {
        if (!hapticEnabled) return;
        try {
            Vibrator v = (Vibrator) getSystemService(Context.VIBRATOR_SERVICE);
            if (v != null && v.hasVibrator()) v.vibrate(14);
        } catch (Exception ignored) {}
    }
}

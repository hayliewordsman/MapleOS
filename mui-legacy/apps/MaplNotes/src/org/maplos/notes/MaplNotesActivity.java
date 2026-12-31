package org.maplos.notes;

import android.app.Activity;
import android.content.BroadcastReceiver;
import android.content.SharedPreferences;
import android.os.Bundle;
import android.text.Editable;
import android.text.TextWatcher;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.View;
import android.view.Window;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;

import org.maplos.mui.ui.MaplStyle;
import org.maplos.mui.ui.MaplThemeManager;
import org.maplos.mui.ui.MaplUiKit;

import java.text.SimpleDateFormat;
import java.util.ArrayDeque;
import java.util.Date;
import java.util.Deque;
import java.util.Locale;

/**
 * mapl notes — Ported from MapleOS shell/Notes.qml to Android 4.2.2 (API 17).
 * Features Fraunces editorial titles, DM Sans editor, undo/redo stack,
 * checklist insertion, Canadian English copy, and persistent local drafts.
 */
public class MaplNotesActivity extends Activity {
    private static final String PREFS = "mapl_notes_store";
    private MaplStyle style;
    private BroadcastReceiver themeReceiver;
    private EditText titleInput;
    private EditText bodyInput;
    private final Deque<String> undoStack = new ArrayDeque<String>();
    private final Deque<String> redoStack = new ArrayDeque<String>();
    private boolean internalEdit = false;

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
        saveDraft();
        if (themeReceiver != null) unregisterReceiver(themeReceiver);
        super.onDestroy();
    }

    private void buildUi() {
        SharedPreferences prefs = getSharedPreferences(PREFS, MODE_PRIVATE);
        String savedTitle = prefs.getString("title", "Field notes");
        String savedBody = prefs.getString("body",
                "The first maples are turning along the north trail. The colours are brightest just past the footbridge.");

        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setBackgroundColor(style.paper);

        root.addView(MaplUiKit.createToolbar(this, style, "notes"));

        View topRule = new View(this);
        topRule.setBackgroundColor(style.rule);
        root.addView(topRule, new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, MaplUiKit.dp(this, 1)));

        ScrollView scroll = new ScrollView(this);
        LinearLayout col = new LinearLayout(this);
        col.setOrientation(LinearLayout.VERTICAL);
        int pad = MaplUiKit.dp(this, 24);
        col.setPadding(pad, MaplUiKit.dp(this, 18), pad, pad);

        TextView dateLabel = new TextView(this);
        String today = new SimpleDateFormat("EEEE, MMMM d", Locale.CANADA).format(new Date()).toUpperCase(Locale.CANADA);
        dateLabel.setText(today);
        dateLabel.setTypeface(MaplStyle.dmSemiBold());
        dateLabel.setTextSize(TypedValue.COMPLEX_UNIT_SP, 12);
        dateLabel.setTextColor(style.accent);
        col.addView(dateLabel);

        titleInput = new EditText(this);
        titleInput.setText(savedTitle);
        titleInput.setHint("Note title");
        titleInput.setHintTextColor(style.muted);
        titleInput.setTextColor(style.ink);
        titleInput.setTypeface(MaplStyle.frauncesSemiBold());
        titleInput.setTextSize(TypedValue.COMPLEX_UNIT_SP, 32);
        titleInput.setBackground(null);
        titleInput.setPadding(0, MaplUiKit.dp(this, 8), 0, MaplUiKit.dp(this, 8));
        col.addView(titleInput);

        bodyInput = new EditText(this);
        bodyInput.setText(savedBody);
        bodyInput.setHint("Write a note…");
        bodyInput.setHintTextColor(style.muted);
        bodyInput.setTextColor(style.ink);
        bodyInput.setTypeface(MaplStyle.dmRegular());
        bodyInput.setTextSize(TypedValue.COMPLEX_UNIT_SP, 17);
        bodyInput.setBackground(null);
        bodyInput.setGravity(Gravity.TOP | Gravity.START);
        bodyInput.setMinLines(10);
        bodyInput.addTextChangedListener(new TextWatcher() {
            private String before;
            @Override public void beforeTextChanged(CharSequence s, int start, int count, int after) {
                if (!internalEdit) before = s.toString();
            }
            @Override public void onTextChanged(CharSequence s, int start, int beforeCount, int count) {}
            @Override public void afterTextChanged(Editable s) {
                if (!internalEdit && before != null && !before.equals(s.toString())) {
                    undoStack.push(before);
                    redoStack.clear();
                    saveDraft();
                }
            }
        });
        col.addView(bodyInput);

        scroll.addView(col);
        root.addView(scroll, new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, 0, 1f));

        View botRule = new View(this);
        botRule.setBackgroundColor(style.rule);
        root.addView(botRule, new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, MaplUiKit.dp(this, 1)));

        LinearLayout footer = new LinearLayout(this);
        footer.setOrientation(LinearLayout.HORIZONTAL);
        footer.setGravity(Gravity.CENTER_VERTICAL);
        footer.setBackgroundColor(style.panel);
        int fp = MaplUiKit.dp(this, 12);
        footer.setPadding(fp, fp, fp, fp);

        Button undoBtn = MaplUiKit.createPillButton(this, style, "Undo", false);
        undoBtn.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) {
                if (!undoStack.isEmpty()) {
                    internalEdit = true;
                    redoStack.push(bodyInput.getText().toString());
                    bodyInput.setText(undoStack.pop());
                    bodyInput.setSelection(bodyInput.getText().length());
                    internalEdit = false;
                    saveDraft();
                }
            }
        });
        footer.addView(undoBtn);

        View g1 = new View(this);
        footer.addView(g1, new LinearLayout.LayoutParams(MaplUiKit.dp(this, 8), 1));

        Button redoBtn = MaplUiKit.createPillButton(this, style, "Redo", false);
        redoBtn.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) {
                if (!redoStack.isEmpty()) {
                    internalEdit = true;
                    undoStack.push(bodyInput.getText().toString());
                    bodyInput.setText(redoStack.pop());
                    bodyInput.setSelection(bodyInput.getText().length());
                    internalEdit = false;
                    saveDraft();
                }
            }
        });
        footer.addView(redoBtn);

        View g2 = new View(this);
        footer.addView(g2, new LinearLayout.LayoutParams(MaplUiKit.dp(this, 8), 1));

        Button bulletBtn = MaplUiKit.createPillButton(this, style, "• List item", false);
        bulletBtn.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) {
                int pos = Math.max(0, bodyInput.getSelectionStart());
                bodyInput.getText().insert(pos, "\n• ");
            }
        });
        footer.addView(bulletBtn);

        View spacer = new View(this);
        footer.addView(spacer, new LinearLayout.LayoutParams(0, 1, 1f));

        TextView draftState = new TextView(this);
        draftState.setText("Local draft");
        draftState.setTypeface(MaplStyle.dmRegular());
        draftState.setTextSize(TypedValue.COMPLEX_UNIT_SP, 13);
        draftState.setTextColor(style.muted);
        footer.addView(draftState);

        root.addView(footer);
        setContentView(root);
    }

    private void saveDraft() {
        if (titleInput == null || bodyInput == null) return;
        getSharedPreferences(PREFS, MODE_PRIVATE).edit()
                .putString("title", titleInput.getText().toString())
                .putString("body", bodyInput.getText().toString())
                .apply();
    }
}

package org.maplos.vnc;

import android.app.Activity;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.SharedPreferences;
import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.Rect;
import android.os.Bundle;
import android.util.TypedValue;
import android.view.MotionEvent;
import android.view.SurfaceHolder;
import android.view.SurfaceView;
import android.view.View;
import android.view.Window;
import android.view.inputmethod.InputMethodManager;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.TextView;
import android.widget.Toast;

import org.maplos.mui.ui.MaplStyle;
import org.maplos.mui.ui.MaplThemeManager;
import org.maplos.mui.ui.MaplUiKit;

/**
 * mapl vnc — Mapl-themed VNC Viewer (RFB 3.3 / 3.8) for remote desktops on Android 4.2.2.
 * Supports saved host/port/password profiles, live framebuffer rendering, touch-to-pointer
 * input, soft keyboard toggle, and Ctrl+Alt+Del / Disconnect controls.
 */
public class MaplVncActivity extends Activity {
    private static final String PREFS = "mapl_vnc_profiles";
    private MaplStyle style;
    private BroadcastReceiver themeReceiver;

    private LinearLayout connectPane;
    private LinearLayout sessionPane;
    private EditText hostField;
    private EditText portField;
    private EditText passField;
    private TextView sessionStatus;
    private SurfaceView canvasView;
    private RfBClient rfbClient;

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
        disconnect();
        if (themeReceiver != null) unregisterReceiver(themeReceiver);
        super.onDestroy();
    }

    private void buildUi() {
        SharedPreferences prefs = getSharedPreferences(PREFS, MODE_PRIVATE);

        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setBackgroundColor(style.canvas);
        root.addView(MaplUiKit.createToolbar(this, style, "vnc"));

        View topRule = new View(this);
        topRule.setBackgroundColor(style.rule);
        root.addView(topRule, new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, MaplUiKit.dp(this, 1)));

        // Connection profile card
        connectPane = new LinearLayout(this);
        connectPane.setOrientation(LinearLayout.VERTICAL);
        int pad = MaplUiKit.dp(this, 22);
        connectPane.setPadding(pad, pad, pad, pad);

        LinearLayout card = new LinearLayout(this);
        card.setOrientation(LinearLayout.VERTICAL);
        card.setBackground(MaplUiKit.cardDrawable(this, style.surface, style.rule, 18));
        card.setPadding(pad, pad, pad, pad);

        TextView heading = new TextView(this);
        heading.setText("Remote desktop connection");
        heading.setTypeface(MaplStyle.dmSemiBold());
        heading.setTextSize(TypedValue.COMPLEX_UNIT_SP, 19);
        heading.setTextColor(style.ink);
        heading.setPadding(0, 0, 0, MaplUiKit.dp(this, 12));
        card.addView(heading);

        hostField = MaplUiKit.createInputField(this, style, "Host or IP address (e.g. 192.168.1.50)");
        hostField.setText(prefs.getString("host", ""));
        card.addView(hostField);

        View g1 = new View(this);
        card.addView(g1, new LinearLayout.LayoutParams(1, MaplUiKit.dp(this, 10)));

        portField = MaplUiKit.createInputField(this, style, "Port (default 5900)");
        portField.setText(String.valueOf(prefs.getInt("port", 5900)));
        card.addView(portField);

        View g2 = new View(this);
        card.addView(g2, new LinearLayout.LayoutParams(1, MaplUiKit.dp(this, 10)));

        passField = MaplUiKit.createInputField(this, style, "VNC password (optional)");
        passField.setText(prefs.getString("password", ""));
        card.addView(passField);

        Button connectBtn = MaplUiKit.createPillButton(this, style, "Connect to desktop", true);
        LinearLayout.LayoutParams blp = new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.WRAP_CONTENT, LinearLayout.LayoutParams.WRAP_CONTENT);
        blp.topMargin = MaplUiKit.dp(this, 16);
        connectBtn.setLayoutParams(blp);
        connectBtn.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) { connect(); }
        });
        card.addView(connectBtn);
        connectPane.addView(card);
        root.addView(connectPane);

        // Active remote desktop session view
        sessionPane = new LinearLayout(this);
        sessionPane.setOrientation(LinearLayout.VERTICAL);
        sessionPane.setVisibility(View.GONE);

        LinearLayout toolbar = new LinearLayout(this);
        toolbar.setOrientation(LinearLayout.HORIZONTAL);
        toolbar.setBackgroundColor(style.panel);
        int tp = MaplUiKit.dp(this, 8);
        toolbar.setPadding(tp, tp, tp, tp);

        sessionStatus = new TextView(this);
        sessionStatus.setTypeface(MaplStyle.dmMedium());
        sessionStatus.setTextColor(style.muted);
        sessionStatus.setTextSize(TypedValue.COMPLEX_UNIT_SP, 13);
        toolbar.addView(sessionStatus, new LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, 1f));

        Button kbBtn = MaplUiKit.createPillButton(this, style, "Keyboard", false);
        kbBtn.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) {
                InputMethodManager imm = (InputMethodManager) getSystemService(Context.INPUT_METHOD_SERVICE);
                if (imm != null) imm.toggleSoftInput(InputMethodManager.SHOW_FORCED, 0);
            }
        });
        toolbar.addView(kbBtn);

        View g3 = new View(this);
        toolbar.addView(g3, new LinearLayout.LayoutParams(MaplUiKit.dp(this, 8), 1));

        Button discBtn = MaplUiKit.createPillButton(this, style, "Disconnect", true);
        discBtn.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) { disconnect(); }
        });
        toolbar.addView(discBtn);
        sessionPane.addView(toolbar);

        canvasView = new SurfaceView(this);
        canvasView.setOnTouchListener(new View.OnTouchListener() {
            @Override
            public boolean onTouch(View v, MotionEvent event) {
                if (rfbClient == null || !rfbClient.isConnected()) return false;
                int rx = (int) (event.getX() * rfbClient.getFbWidth() / Math.max(1, v.getWidth()));
                int ry = (int) (event.getY() * rfbClient.getFbHeight() / Math.max(1, v.getHeight()));
                int mask = (event.getAction() == MotionEvent.ACTION_DOWN
                        || event.getAction() == MotionEvent.ACTION_MOVE) ? 1 : 0;
                rfbClient.sendPointerEvent(mask, rx, ry);
                return true;
            }
        });
        sessionPane.addView(canvasView, new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, 0, 1f));
        root.addView(sessionPane, new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, 0, 1f));

        setContentView(root);
    }

    private void connect() {
        final String host = hostField.getText().toString().trim();
        int port = 5900;
        try { port = Integer.parseInt(portField.getText().toString().trim()); }
        catch (NumberFormatException ignored) {}
        final String pass = passField.getText().toString();

        if (host.isEmpty()) {
            Toast.makeText(this, "Enter a VNC host or IP address", Toast.LENGTH_SHORT).show();
            return;
        }
        getSharedPreferences(PREFS, MODE_PRIVATE).edit()
                .putString("host", host)
                .putInt("port", port)
                .putString("password", pass)
                .apply();

        connectPane.setVisibility(View.GONE);
        sessionPane.setVisibility(View.VISIBLE);
        sessionStatus.setText("Connecting to " + host + ":" + port + "…");

        final int targetPort = port;
        rfbClient = new RfBClient(host, targetPort, pass, new RfBClient.Listener() {
            @Override
            public void onConnected(final String desktopName, final int w, final int h) {
                runOnUiThread(new Runnable() {
                    @Override public void run() {
                        sessionStatus.setText(desktopName + "  (" + w + " × " + h + ")");
                    }
                });
            }

            @Override
            public void onFrame(final Bitmap fb) {
                SurfaceHolder holder = canvasView.getHolder();
                Canvas c = holder.lockCanvas();
                if (c != null) {
                    try {
                        c.drawBitmap(fb, null, new Rect(0, 0, c.getWidth(), c.getHeight()), null);
                    } finally {
                        holder.unlockCanvasAndPost(c);
                    }
                }
            }

            @Override
            public void onError(final String message) {
                runOnUiThread(new Runnable() {
                    @Override public void run() {
                        Toast.makeText(MaplVncActivity.this, message, Toast.LENGTH_LONG).show();
                        disconnect();
                    }
                });
            }
        });
        rfbClient.start();
    }

    private void disconnect() {
        if (rfbClient != null) {
            rfbClient.close();
            rfbClient = null;
        }
        if (sessionPane != null) sessionPane.setVisibility(View.GONE);
        if (connectPane != null) connectPane.setVisibility(View.VISIBLE);
    }
}

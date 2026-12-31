package org.maplos.share;

import android.app.Activity;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.net.wifi.p2p.WifiP2pGroup;
import android.net.wifi.p2p.WifiP2pManager;
import android.os.Bundle;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.View;
import android.view.Window;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import android.widget.Toast;

import org.maplos.mui.ui.MaplStyle;
import org.maplos.mui.ui.MaplThemeManager;
import org.maplos.mui.ui.MaplUiKit;

import java.lang.reflect.Method;

/**
 * mapl share — Wi-Fi Direct internet sharing & local repeater with integrated
 * SSID and passphrase configuration tool. Zero third-party branding.
 */
public class MaplShareActivity extends Activity {
    private static final String PREFS = "mapl_share_prefs";
    private static final String KEY_SSID = "ssid";
    private static final String KEY_PASS = "passphrase";
    private static final String KEY_PORT = "proxy_port";

    private MaplStyle style;
    private BroadcastReceiver themeReceiver;
    private WifiP2pManager p2pManager;
    private WifiP2pManager.Channel p2pChannel;

    private TextView statusLabel;
    private TextView detailsLabel;
    private EditText ssidField;
    private EditText passField;
    private EditText portField;
    private Button toggleBtn;
    private boolean sharingActive = false;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        requestWindowFeature(Window.FEATURE_NO_TITLE);
        style = MaplStyle.of(this);
        themeReceiver = MaplThemeManager.registerAutoRecreate(this);

        p2pManager = (WifiP2pManager) getSystemService(Context.WIFI_P2P_SERVICE);
        if (p2pManager != null) {
            p2pChannel = p2pManager.initialize(this, getMainLooper(), null);
        }

        buildUi();
        refreshGroupInfo();
    }

    @Override
    protected void onDestroy() {
        if (themeReceiver != null) unregisterReceiver(themeReceiver);
        super.onDestroy();
    }

    private void buildUi() {
        SharedPreferences prefs = getSharedPreferences(PREFS, MODE_PRIVATE);
        String savedSsid = prefs.getString(KEY_SSID, "mapl-share");
        String savedPass = prefs.getString(KEY_PASS, "mapl2026");
        int savedPort = prefs.getInt(KEY_PORT, 8282);

        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setBackgroundColor(style.canvas);

        LinearLayout bar = MaplUiKit.createToolbar(this, style, "share");
        root.addView(bar);

        View rule = new View(this);
        rule.setBackgroundColor(style.rule);
        root.addView(rule, new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, MaplUiKit.dp(this, 1)));

        ScrollView scroll = new ScrollView(this);
        LinearLayout body = new LinearLayout(this);
        body.setOrientation(LinearLayout.VERTICAL);
        int pad = MaplUiKit.dp(this, 20);
        body.setPadding(pad, pad, pad, pad);

        // Status & primary hotspot card
        LinearLayout statusCard = new LinearLayout(this);
        statusCard.setOrientation(LinearLayout.VERTICAL);
        statusCard.setBackground(MaplUiKit.cardDrawable(this, style.surface, style.rule, 18));
        statusCard.setPadding(pad, pad, pad, pad);

        statusLabel = new TextView(this);
        statusLabel.setText("mapl share is ready");
        statusLabel.setTypeface(MaplStyle.dmSemiBold());
        statusLabel.setTextSize(TypedValue.COMPLEX_UNIT_SP, 20);
        statusLabel.setTextColor(style.ink);
        statusCard.addView(statusLabel);

        detailsLabel = new TextView(this);
        detailsLabel.setText("Share Wi-Fi over Wi-Fi Direct without carrier tethering. Proxy listens on 192.168.49.1:" + savedPort);
        detailsLabel.setTypeface(MaplStyle.dmRegular());
        detailsLabel.setTextSize(TypedValue.COMPLEX_UNIT_SP, 14);
        detailsLabel.setTextColor(style.muted);
        detailsLabel.setPadding(0, MaplUiKit.dp(this, 6), 0, MaplUiKit.dp(this, 16));
        statusCard.addView(detailsLabel);

        toggleBtn = MaplUiKit.createPillButton(this, style, "Start mapl share", true);
        toggleBtn.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                if (sharingActive) stopSharing();
                else startSharing();
            }
        });
        statusCard.addView(toggleBtn);
        body.addView(statusCard);

        // Bundled SSID & Password changing tool
        LinearLayout credsCard = new LinearLayout(this);
        credsCard.setOrientation(LinearLayout.VERTICAL);
        credsCard.setBackground(MaplUiKit.cardDrawable(this, style.surface, style.rule, 18));
        credsCard.setPadding(pad, pad, pad, pad);
        LinearLayout.LayoutParams cardLp = new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, LinearLayout.LayoutParams.WRAP_CONTENT);
        cardLp.topMargin = MaplUiKit.dp(this, 16);
        credsCard.setLayoutParams(cardLp);

        TextView credsTitle = new TextView(this);
        credsTitle.setText("Network name & password");
        credsTitle.setTypeface(MaplStyle.dmSemiBold());
        credsTitle.setTextSize(TypedValue.COMPLEX_UNIT_SP, 17);
        credsTitle.setTextColor(style.ink);
        credsTitle.setPadding(0, 0, 0, MaplUiKit.dp(this, 10));
        credsCard.addView(credsTitle);

        TextView ssidHint = makeFieldLabel("SSID (network name)");
        credsCard.addView(ssidHint);
        ssidField = MaplUiKit.createInputField(this, style, "mapl-share");
        ssidField.setText(savedSsid);
        credsCard.addView(ssidField);

        TextView passHint = makeFieldLabel("WPA2 passphrase (8–63 characters)");
        passHint.setPadding(0, MaplUiKit.dp(this, 12), 0, MaplUiKit.dp(this, 4));
        credsCard.addView(passHint);
        passField = MaplUiKit.createInputField(this, style, "Minimum 8 characters");
        passField.setText(savedPass);
        credsCard.addView(passField);

        TextView portHint = makeFieldLabel("HTTP/CONNECT proxy port");
        portHint.setPadding(0, MaplUiKit.dp(this, 12), 0, MaplUiKit.dp(this, 4));
        credsCard.addView(portHint);
        portField = MaplUiKit.createInputField(this, style, "8282");
        portField.setText(String.valueOf(savedPort));
        credsCard.addView(portField);

        Button applyBtn = MaplUiKit.createPillButton(this, style, "Save & apply SSID / password", false);
        LinearLayout.LayoutParams btnLp = new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.WRAP_CONTENT, LinearLayout.LayoutParams.WRAP_CONTENT);
        btnLp.topMargin = MaplUiKit.dp(this, 14);
        btnLp.gravity = Gravity.END;
        applyBtn.setLayoutParams(btnLp);
        applyBtn.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                applyCredentials();
            }
        });
        credsCard.addView(applyBtn);

        body.addView(credsCard);
        scroll.addView(body);
        root.addView(scroll, new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, LinearLayout.LayoutParams.MATCH_PARENT));
        setContentView(root);
    }

    private TextView makeFieldLabel(String text) {
        TextView tv = new TextView(this);
        tv.setText(text);
        tv.setTypeface(MaplStyle.dmMedium());
        tv.setTextSize(TypedValue.COMPLEX_UNIT_SP, 13);
        tv.setTextColor(style.muted);
        tv.setPadding(0, 0, 0, MaplUiKit.dp(this, 4));
        return tv;
    }

    private void applyCredentials() {
        String ssid = ssidField.getText().toString().trim();
        String pass = passField.getText().toString().trim();
        int port = 8282;
        try {
            port = Integer.parseInt(portField.getText().toString().trim());
        } catch (NumberFormatException ignored) {}

        if (ssid.isEmpty()) {
            Toast.makeText(this, "Enter an SSID for mapl share", Toast.LENGTH_SHORT).show();
            return;
        }
        if (pass.length() < 8 || pass.length() > 63) {
            Toast.makeText(this, "Passphrase must be 8 to 63 characters", Toast.LENGTH_SHORT).show();
            return;
        }

        getSharedPreferences(PREFS, MODE_PRIVATE).edit()
                .putString(KEY_SSID, ssid)
                .putString(KEY_PASS, pass)
                .putInt(KEY_PORT, port)
                .apply();

        // Update Wi-Fi Direct device name via hidden API 17 WifiP2pManager.setDeviceName
        if (p2pManager != null && p2pChannel != null) {
            try {
                Method setName = WifiP2pManager.class.getMethod(
                        "setDeviceName", WifiP2pManager.Channel.class, String.class,
                        WifiP2pManager.ActionListener.class);
                setName.invoke(p2pManager, p2pChannel, ssid, null);
            } catch (Exception ignored) {}
        }

        // Persist system properties & write p2p_supplicant override if system/root privileged
        MaplShareConfigTool.writeP2pCredentials(ssid, pass);

        Toast.makeText(this, "Saved mapl share credentials (" + ssid + ")", Toast.LENGTH_SHORT).show();
        if (sharingActive) {
            stopSharing();
            startSharing();
        }
    }

    private void startSharing() {
        if (p2pManager == null || p2pChannel == null) {
            statusLabel.setText("Wi-Fi Direct unavailable on this board");
            return;
        }
        final int port = getSharedPreferences(PREFS, MODE_PRIVATE).getInt(KEY_PORT, 8282);
        applyCredentialsSilent();

        p2pManager.createGroup(p2pChannel, new WifiP2pManager.ActionListener() {
            @Override
            public void onSuccess() {
                sharingActive = true;
                Intent svc = new Intent(MaplShareActivity.this, MaplShareService.class);
                svc.putExtra("port", port);
                startService(svc);
                toggleBtn.setText("Stop mapl share");
                statusLabel.setText("mapl share active");
                refreshGroupInfo();
            }

            @Override
            public void onFailure(int reason) {
                statusLabel.setText("Could not start Wi-Fi Direct group (code " + reason + ")");
            }
        });
    }

    private void applyCredentialsSilent() {
        String ssid = ssidField.getText().toString().trim();
        String pass = passField.getText().toString().trim();
        if (!ssid.isEmpty() && pass.length() >= 8) {
            MaplShareConfigTool.writeP2pCredentials(ssid, pass);
        }
    }

    private void stopSharing() {
        stopService(new Intent(this, MaplShareService.class));
        if (p2pManager != null && p2pChannel != null) {
            p2pManager.removeGroup(p2pChannel, null);
        }
        sharingActive = false;
        toggleBtn.setText("Start mapl share");
        statusLabel.setText("mapl share stopped");
    }

    private void refreshGroupInfo() {
        if (p2pManager == null || p2pChannel == null) return;
        p2pManager.requestGroupInfo(p2pChannel, new WifiP2pManager.GroupInfoListener() {
            @Override
            public void onGroupInfoAvailable(WifiP2pGroup group) {
                if (group != null && group.isGroupOwner()) {
                    sharingActive = true;
                    toggleBtn.setText("Stop mapl share");
                    int port = getSharedPreferences(PREFS, MODE_PRIVATE).getInt(KEY_PORT, 8282);
                    statusLabel.setText("Broadcasting: " + group.getNetworkName());
                    detailsLabel.setText("Password: " + group.getPassphrase()
                            + "\nProxy host: 192.168.49.1   ·   Port: " + port
                            + "\nConnected peers: " + group.getClientList().size());
                }
            }
        });
    }
}

package org.maplos.share;

import java.io.DataOutputStream;

/**
 * Bundled SSID & passphrase configuration tool for mapl share.
 * Updates persist.sys.mapl.share.* properties and patches wpa_supplicant
 * p2p_supplicant.conf persistent group SSID/PSK when running as system/root.
 */
public final class MaplShareConfigTool {
    private MaplShareConfigTool() {}

    public static boolean writeP2pCredentials(String ssid, String passphrase) {
        String safeSsid = ssid.replace("\"", "").replace("'", "");
        String safePass = passphrase.replace("\"", "").replace("'", "");
        try {
            Class<?> sp = Class.forName("android.os.SystemProperties");
            sp.getMethod("set", String.class, String.class).invoke(null, "persist.sys.mapl.share.ssid", safeSsid);
            sp.getMethod("set", String.class, String.class).invoke(null, "persist.sys.mapl.share.pass", safePass);
        } catch (Exception ignored) {}

        // Apply custom SSID & WPA2 passphrase to p2p_supplicant persistent network block
        String conf = "/data/misc/wifi/p2p_supplicant.conf";
        String cmd = "if [ -f " + conf + " ]; then "
                + "sed -i 's/^device_name=.*/device_name=" + safeSsid + "/' " + conf + "; "
                + "sed -i 's/^\\([[:space:]]*ssid=\\).*/\\1\"DIRECT-mp-" + safeSsid + "\"/' " + conf + "; "
                + "sed -i 's/^\\([[:space:]]*psk=\\).*/\\1\"" + safePass + "\"/' " + conf + "; "
                + "fi\n";
        try {
            Process p = Runtime.getRuntime().exec("su");
            DataOutputStream os = new DataOutputStream(p.getOutputStream());
            os.writeBytes(cmd);
            os.writeBytes("exit\n");
            os.flush();
            return p.waitFor() == 0;
        } catch (Exception e) {
            return false;
        }
    }
}

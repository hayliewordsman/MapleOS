package org.maplos.vnc;

import android.graphics.Bitmap;

import java.io.DataInputStream;
import java.io.DataOutputStream;
import java.io.IOException;
import java.net.Socket;
import javax.crypto.Cipher;
import javax.crypto.spec.SecretKeySpec;

/**
 * Minimal pure-Java RFB 3.3 / 3.8 client for mUI legacy (Android 4.2.2 / API 17).
 * Handles protocol negotiation, None/VNC-DES authentication, 32-bit RGBX pixel
 * format, Raw & CopyRect framebuffer updates, and pointer/key event injection.
 */
public class RfBClient extends Thread {
    public interface Listener {
        void onConnected(String desktopName, int w, int h);
        void onFrame(Bitmap fb);
        void onError(String message);
    }

    private final String host;
    private final int port;
    private final String password;
    private final Listener listener;

    private Socket socket;
    private DataInputStream in;
    private DataOutputStream out;
    private volatile boolean running;
    private int fbWidth = 1024;
    private int fbHeight = 768;
    private Bitmap framebuffer;

    public RfBClient(String host, int port, String password, Listener listener) {
        this.host = host;
        this.port = port;
        this.password = password;
        this.listener = listener;
    }

    public boolean isConnected() { return running && socket != null && !socket.isClosed(); }
    public int getFbWidth() { return fbWidth; }
    public int getFbHeight() { return fbHeight; }

    @Override
    public void run() {
        running = true;
        try {
            socket = new Socket(host, port);
            in = new DataInputStream(socket.getInputStream());
            out = new DataOutputStream(socket.getOutputStream());

            // 1. ProtocolVersion handshake
            byte[] ver = new byte[12];
            in.readFully(ver);
            String serverVer = new String(ver, "ASCII");
            boolean rfb38 = serverVer.contains("003.008");
            out.write((rfb38 ? "RFB 003.008\n" : "RFB 003.003\n").getBytes("ASCII"));
            out.flush();

            // 2. Security negotiation (1=None, 2=VNC Auth)
            int secType;
            if (rfb38) {
                int count = in.readUnsignedByte();
                if (count == 0) throw new IOException("Server refused connection");
                byte[] types = new byte[count];
                in.readFully(types);
                secType = 0;
                for (byte t : types) {
                    if (t == 1 || t == 2) { secType = t; break; }
                }
                if (secType == 0) throw new IOException("Unsupported VNC auth type");
                out.writeByte(secType);
                out.flush();
            } else {
                secType = in.readInt();
            }

            if (secType == 2) {
                byte[] challenge = new byte[16];
                in.readFully(challenge);
                out.write(vncDesEncrypt(challenge, password));
                out.flush();
            }
            if (rfb38 || secType == 2) {
                int result = in.readInt();
                if (result != 0) throw new IOException("VNC authentication failed");
            }

            // 3. ClientInit (shared=1) & ServerInit
            out.writeByte(1);
            out.flush();
            fbWidth = in.readUnsignedShort();
            fbHeight = in.readUnsignedShort();
            in.skipBytes(16); // Server pixel format
            int nameLen = in.readInt();
            byte[] nameBytes = new byte[Math.max(0, Math.min(nameLen, 256))];
            in.readFully(nameBytes);
            String desktopName = new String(nameBytes, "UTF-8");

            // Request 32-bit BGRA/RGBX little-endian pixel format
            out.writeByte(0); // SetPixelFormat
            out.writeByte(0); out.writeByte(0); out.writeByte(0);
            out.writeByte(32); out.writeByte(24); out.writeByte(0); out.writeByte(1);
            out.writeShort(255); out.writeShort(255); out.writeShort(255);
            out.writeByte(16); out.writeByte(8); out.writeByte(0);
            out.writeByte(0); out.writeByte(0); out.writeByte(0);

            // SetEncodings: Raw (0) and CopyRect (1)
            out.writeByte(2); out.writeByte(0);
            out.writeShort(2);
            out.writeInt(0);
            out.writeInt(1);
            out.flush();

            framebuffer = Bitmap.createBitmap(fbWidth, fbHeight, Bitmap.Config.ARGB_8888);
            listener.onConnected(desktopName, fbWidth, fbHeight);

            requestUpdate(false);
            while (running) {
                int msgType = in.readUnsignedByte();
                if (msgType == 0) {
                    in.readUnsignedByte(); // padding
                    int rects = in.readUnsignedShort();
                    for (int i = 0; i < rects; i++) {
                        int rx = in.readUnsignedShort();
                        int ry = in.readUnsignedShort();
                        int rw = in.readUnsignedShort();
                        int rh = in.readUnsignedShort();
                        int enc = in.readInt();
                        if (enc == 0) { // Raw
                            int[] pixels = new int[rw * rh];
                            byte[] raw = new byte[rw * rh * 4];
                            in.readFully(raw);
                            for (int p = 0; p < pixels.length; p++) {
                                int b = raw[p * 4] & 0xFF;
                                int g = raw[p * 4 + 1] & 0xFF;
                                int r = raw[p * 4 + 2] & 0xFF;
                                pixels[p] = 0xFF000000 | (r << 16) | (g << 8) | b;
                            }
                            framebuffer.setPixels(pixels, 0, rw, rx, ry, rw, rh);
                        } else if (enc == 1) { // CopyRect
                            int sx = in.readUnsignedShort();
                            int sy = in.readUnsignedShort();
                            int[] copy = new int[rw * rh];
                            framebuffer.getPixels(copy, 0, rw, sx, sy, rw, rh);
                            framebuffer.setPixels(copy, 0, rw, rx, ry, rw, rh);
                        }
                    }
                    listener.onFrame(framebuffer);
                    requestUpdate(true);
                } else if (msgType == 1) {
                    in.skipBytes(1);
                    int n = in.readUnsignedShort();
                    in.skipBytes(n * 6);
                } else if (msgType == 3) {
                    in.skipBytes(3);
                    int len = in.readInt();
                    in.skipBytes(len);
                }
            }
        } catch (Exception e) {
            if (running) listener.onError("VNC error: " + e.getMessage());
        } finally {
            close();
        }
    }

    private synchronized void requestUpdate(boolean incremental) throws IOException {
        if (out == null) return;
        out.writeByte(3);
        out.writeByte(incremental ? 1 : 0);
        out.writeShort(0);
        out.writeShort(0);
        out.writeShort(fbWidth);
        out.writeShort(fbHeight);
        out.flush();
    }

    public synchronized void sendPointerEvent(int buttonMask, int x, int y) {
        if (!running || out == null) return;
        try {
            out.writeByte(5);
            out.writeByte(buttonMask);
            out.writeShort(Math.max(0, Math.min(fbWidth - 1, x)));
            out.writeShort(Math.max(0, Math.min(fbHeight - 1, y)));
            out.flush();
        } catch (IOException ignored) {}
    }

    private static byte[] vncDesEncrypt(byte[] challenge, String pwd) throws Exception {
        byte[] key = new byte[8];
        byte[] raw = pwd.getBytes("ASCII");
        for (int i = 0; i < Math.min(8, raw.length); i++) {
            // RFB reverses the bit order of each byte in the DES key
            int b = raw[i] & 0xFF;
            int rev = 0;
            for (int bit = 0; bit < 8; bit++) {
                rev = (rev << 1) | ((b >> bit) & 1);
            }
            key[i] = (byte) rev;
        }
        Cipher cipher = Cipher.getInstance("DES/ECB/NoPadding");
        cipher.init(Cipher.ENCRYPT_MODE, new SecretKeySpec(key, "DES"));
        return cipher.doFinal(challenge);
    }

    public void close() {
        running = false;
        if (socket != null) {
            try { socket.close(); } catch (IOException ignored) {}
        }
    }
}

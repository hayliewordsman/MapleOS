package org.maplos.share;

import android.app.Service;
import android.content.Intent;
import android.os.IBinder;

import java.io.BufferedReader;
import java.io.IOException;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.io.OutputStream;
import java.net.ServerSocket;
import java.net.Socket;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/**
 * Lightweight HTTP / HTTPS-CONNECT relay proxy for mapl share (Android 4.2.2).
 * Allows client devices joined to the mapl share Wi-Fi Direct group to browse
 * and tunnel TCP connections through 192.168.49.1:8282 without requiring iptables.
 */
public class MaplShareService extends Service {
    private volatile boolean running;
    private ServerSocket serverSocket;
    private ExecutorService pool;

    @Override
    public int onStartCommand(Intent intent, int flags, int startId) {
        final int port = intent != null ? intent.getIntExtra("port", 8282) : 8282;
        if (!running) {
            running = true;
            pool = Executors.newCachedThreadPool();
            pool.execute(new Runnable() {
                @Override
                public void run() {
                    serve(port);
                }
            });
        }
        return START_STICKY;
    }

    private void serve(int port) {
        try {
            serverSocket = new ServerSocket(port);
            while (running) {
                final Socket client = serverSocket.accept();
                pool.execute(new Runnable() {
                    @Override
                    public void run() {
                        handleClient(client);
                    }
                });
            }
        } catch (IOException ignored) {
        }
    }

    private void handleClient(Socket client) {
        try {
            BufferedReader reader = new BufferedReader(new InputStreamReader(client.getInputStream()));
            String requestLine = reader.readLine();
            if (requestLine == null || requestLine.isEmpty()) {
                client.close();
                return;
            }
            String[] parts = requestLine.split(" ");
            if (parts.length < 3) {
                client.close();
                return;
            }
            String method = parts[0];
            String target = parts[1];

            if ("CONNECT".equalsIgnoreCase(method)) {
                String[] hp = target.split(":");
                String host = hp[0];
                int port = hp.length > 1 ? Integer.parseInt(hp[1]) : 443;
                // Consume remaining request headers
                String line;
                while ((line = reader.readLine()) != null && !line.isEmpty()) {}

                Socket upstream = new Socket(host, port);
                OutputStream out = client.getOutputStream();
                out.write("HTTP/1.1 200 Connection Established\r\n\r\n".getBytes());
                out.flush();
                tunnel(client, upstream);
            } else {
                // Plain HTTP forward
                String host = null;
                int port = 80;
                StringBuilder headers = new StringBuilder(requestLine).append("\r\n");
                String line;
                while ((line = reader.readLine()) != null && !line.isEmpty()) {
                    headers.append(line).append("\r\n");
                    if (line.toLowerCase().startsWith("host:")) {
                        String hv = line.substring(5).trim();
                        if (hv.contains(":")) {
                            String[] hp = hv.split(":");
                            host = hp[0];
                            port = Integer.parseInt(hp[1]);
                        } else {
                            host = hv;
                        }
                    }
                }
                headers.append("\r\n");
                if (host != null) {
                    Socket upstream = new Socket(host, port);
                    upstream.getOutputStream().write(headers.toString().getBytes());
                    upstream.getOutputStream().flush();
                    tunnel(client, upstream);
                } else {
                    client.close();
                }
            }
        } catch (Exception ignored) {
            try { client.close(); } catch (IOException ignored2) {}
        }
    }

    private void tunnel(final Socket a, final Socket b) {
        Runnable aToB = new Runnable() {
            @Override public void run() { pipe(a, b); }
        };
        pool.execute(aToB);
        pipe(b, a);
    }

    private void pipe(Socket src, Socket dst) {
        byte[] buf = new byte[8192];
        try {
            InputStream in = src.getInputStream();
            OutputStream out = dst.getOutputStream();
            int n;
            while ((n = in.read(buf)) != -1) {
                out.write(buf, 0, n);
                out.flush();
            }
        } catch (IOException ignored) {
        } finally {
            try { src.close(); } catch (IOException ignored) {}
            try { dst.close(); } catch (IOException ignored) {}
        }
    }

    @Override
    public void onDestroy() {
        running = false;
        if (serverSocket != null) {
            try { serverSocket.close(); } catch (IOException ignored) {}
        }
        if (pool != null) pool.shutdownNow();
        super.onDestroy();
    }

    @Override
    public IBinder onBind(Intent intent) {
        return null;
    }
}

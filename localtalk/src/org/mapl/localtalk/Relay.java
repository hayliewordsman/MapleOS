package org.mapl.localtalk;

import java.io.*;
import java.net.*;
import java.util.*;
import java.util.concurrent.*;

/** Host keeps one inbound channel per tablet. Uploads are streamed, never spooled. */
final class Relay implements Closeable {
    static final int PORT = 41752, MAX = 32 * 1024 * 1024;
    static final int REGISTER = 1, LIST = 2, SEND = 3, READ = 4, PRESENCE = 5;
    static final String VERSION = "localtalk/1";
    final ServerSocket server;
    final ConcurrentMap<String,Link> users = new ConcurrentHashMap<String,Link>();
    final Set<Link> open = Collections.newSetFromMap(new ConcurrentHashMap<Link,Boolean>());
    // Reserve workers for registration and roster polls even during large uploads.
    final Semaphore uploads = new Semaphore(2);
    final ExecutorService pool = Executors.newFixedThreadPool(4);

    static void check(boolean ok) throws IOException {
        if (!ok) throw new IOException("invalid localtalk frame");
    }

    static String id(String value) throws IOException {
        check(value.matches("[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}"));
        return value;
    }

    static void copy(InputStream in, OutputStream out, int size) throws IOException {
        copy(in,out,size,null,null);
    }

    private static void copy(InputStream in, OutputStream out, int size, Link from, Link to) throws IOException {
        check(size >= 0 && size <= MAX);
        byte[] block = new byte[8192];
        while (size > 0) {
            int n = in.read(block, 0, Math.min(size, block.length));
            if (n < 0) throw new EOFException();
            if (out != null) out.write(block, 0, n);
            if (from != null) from.touched = to.touched = System.nanoTime();
            size -= n;
        }
    }

    static class Link implements Closeable {
        final Socket socket;
        final DataInputStream in;
        final DataOutputStream out;
        String name, token;
        volatile String typingTo = "";
        volatile long typingAt;
        boolean typingFor(String id) {
            return id.equals(typingTo) && System.nanoTime()-typingAt < 5000000000L;
        }
        volatile long touched = System.nanoTime();
        Link(Socket s) throws IOException {
            socket = s;
            s.setKeepAlive(true);
            s.setSoTimeout(30000);
            in = new DataInputStream(new BufferedInputStream(s.getInputStream(), 4096));
            out = new DataOutputStream(new BufferedOutputStream(s.getOutputStream(), 4096));
        }
        public void close() {
            try { socket.close(); } catch (IOException ignored) {}
        }
        static Link connect(String ip, int op, String who, String secret) throws IOException {
            Socket s = new Socket();
            try {
                s.connect(new InetSocketAddress(ip, PORT), 3500);
                Link link = new Link(s);
                link.out.writeUTF(VERSION);
                link.out.writeByte(op);
                link.out.writeUTF(who);
                link.out.writeUTF(secret);
                return link;
            } catch (IOException e) { s.close(); throw e; }
        }
    }

    Relay() throws IOException {
        server = new ServerSocket();
        server.setReuseAddress(true);
        server.bind(new InetSocketAddress(PORT));
        server.setSoTimeout(3000);
    }

    void serve() {
        try {
            while (!server.isClosed()) {
                for (Map.Entry<String,Link> entry : users.entrySet()) {
                    Link link = entry.getValue();
                    if (System.nanoTime() - link.touched > 45000000000L)
                        drop(entry.getKey(), link);
                }
                try {
                    Socket socket = server.accept();
                    InetAddress address = socket.getInetAddress();
                    if ((!address.isLoopbackAddress() && !address.isSiteLocalAddress()) || open.size() >= 32) { socket.close(); continue; }
                    final Link link = new Link(socket);
                    open.add(link);
                    if (server.isClosed()) { link.close(); break; }
                    pool.execute(new Runnable() {
                        public void run() { handle(link); }
                    });
                } catch (SocketTimeoutException ignored) {}
            }
        } catch (IOException | RejectedExecutionException ignored) {
        } finally { close(); }
    }

    void drop(String who, Link link) {
        users.remove(who, link);
        open.remove(link);
        link.close();
    }

    void handle(Link link) {
        boolean keep = false, uploading = false;
        try {
            DataInputStream in = link.in;
            DataOutputStream out = link.out;
            check(VERSION.equals(in.readUTF()));
            int op = in.readUnsignedByte();
            String who = id(in.readUTF()), token = id(in.readUTF());
            if (op == REGISTER) {
                link.token = token;
                link.name = in.readUTF().trim();
                check(link.name.length() > 0 && link.name.length() <= 32);
                synchronized (link) {
                    Link old = users.get(who);
                    if (old != null) {
                        check(old.token.equals(token) && users.replace(who,old,link));
                        drop(who,old);
                    } else check(users.size() < 24 && users.putIfAbsent(who, link) == null);
                    keep = true;
                    out.writeBoolean(true);
                    out.flush();
                }
                return;
            }
            Link sender = users.get(who);
            check(sender != null && sender.token.equals(token));
            sender.touched = System.nanoTime();
            if (op == LIST || op == PRESENCE) {
                if (op == PRESENCE) {
                    String target = in.readUTF();
                    sender.typingTo = target.isEmpty() ? "" : id(target);
                    sender.typingAt = System.nanoTime();
                }
                for (Map.Entry<String,Link> entry : users.entrySet()) {
                    if (who.equals(entry.getKey())) continue;
                    out.writeUTF(entry.getKey());
                    Link member = entry.getValue();
                    out.writeUTF(member.name);
                    if (op == PRESENCE) out.writeBoolean(member.typingFor(who));
                }
                out.writeUTF("");
            } else {
                check(op == SEND || op == READ);
                String peer = id(in.readUTF());
                Link dest = users.get(peer);
                check(dest != null && dest != sender);
                uploading = uploads.tryAcquire();
                check(uploading);
                synchronized (dest) {
                    out.writeBoolean(true);
                    out.flush();
                    String mid = id(in.readUTF());
                    int result;
                    try {
                        dest.out.writeByte(op);
                        dest.out.writeUTF(who);
                        dest.out.writeUTF(sender.name);
                        dest.out.writeUTF(mid);
                        if (op == SEND) {
                            dest.out.writeUTF(in.readUTF());
                            dest.out.writeUTF(in.readUTF());
                            dest.out.writeUTF(in.readUTF());
                            int size = in.readInt();
                            dest.out.writeInt(size);
                            copy(in, dest.out, size, sender, dest);
                        }
                        dest.out.flush();
                        result = dest.in.readUnsignedByte();
                        dest.touched = System.nanoTime();
                    } catch (IOException e) { drop(peer, dest); throw e; }
                    // The recipient acknowledged. A disconnected sender must not evict it.
                    out.writeByte(result);
                }
            }
            out.flush();
        } catch (IOException ignored) {
        } finally {
            if (uploading) uploads.release();
            if (!keep) { open.remove(link); link.close(); }
        }
    }

    public void close() {
        try { server.close(); } catch (IOException ignored) {}
        for (Link link : open) link.close();
        pool.shutdownNow();
    }
}

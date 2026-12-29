package org.mapl.localtalk;

import android.app.Service;
import android.content.*;
import android.os.IBinder;
import java.io.*;
import java.util.*;

public class Session extends Service {
    static volatile Map<String,String> online = Collections.emptyMap();
    static volatile String status = "offline";
    static volatile Runnable refresh;
    static volatile String visiblePeer;
    private Store store;
    private volatile int generation;
    private volatile Relay relay;
    private volatile Relay.Link receiver;
    private Thread worker;

    static void changed() {
        Runnable callback = refresh;
        if (callback != null) callback.run();
    }

    public IBinder onBind(Intent i) { return null; }
    public void onCreate() { store = Store.get(this); }

    public int onStartCommand(Intent i,int flags,int startId) {
        if (worker == null || (i != null && i.getBooleanExtra("restart",false))) {
            stopNetwork();
            final int gen = generation;
            worker = new Thread(new Runnable() {
                public void run() { runNetwork(gen); }
            });
            worker.start();
        }
        return START_STICKY;
    }

    private synchronized void stopNetwork() {
        generation++;
        if (worker != null) worker.interrupt();
        if (receiver != null) receiver.close();
        if (relay != null) relay.close();
        online = Collections.emptyMap();
        status = "offline";
        changed();
    }

    public void onDestroy() { stopNetwork(); super.onDestroy(); }

    private synchronized void publish(int gen,String message,Map<String,String> users) {
        if (gen != generation || (status.equals(message) && users.equals(online))) return;
        online = users;
        status = message;
        changed();
    }

    private void runNetwork(final int gen) {
        boolean host = store.prefs.getBoolean("host",false);
        String ip = host ? "127.0.0.1" : store.prefs.getString("ip","192.168.49.1");
        String name = store.prefs.getString("name","");
        String token = store.prefs.getString("sessionToken",null);
        if (token == null) {
            token = UUID.randomUUID().toString();
            store.prefs.edit().putString("sessionToken",token).commit();
        }
        while (gen == generation && name.length() > 0) {
            Relay.Link channel = null;
            try {
                synchronized (this) {
                    if (gen != generation) return;
                    if (host && (relay == null || relay.server.isClosed())) {
                        final Relay local = relay = new Relay();
                        new Thread(new Runnable() { public void run() { local.serve(); } }).start();
                    }
                }
                final Relay.Link link = channel = Relay.Link.connect(ip,Relay.REGISTER,store.self,token);
                synchronized (this) {
                    if (gen != generation) return;
                    receiver = link;
                }
                link.out.writeUTF(name);
                link.out.flush();
                Relay.check(link.in.readBoolean());
                link.socket.setSoTimeout(0);
                new Thread(new Runnable() {
                    public void run() {
                        try {
                            while (gen == generation) {
                                int result = store.receive(link.in);
                                changed();
                                link.out.writeByte(result);
                                link.out.flush();
                            }
                        } catch (Exception ignored) {
                        } finally { link.close(); }
                    }
                }).start();
                while (gen == generation && !link.socket.isClosed()) {
                    Map<String,String> people = new LinkedHashMap<String,String>();
                    Relay.Link list = Relay.Link.connect(ip,Relay.LIST,store.self,token);
                    try {
                        list.out.flush();
                        String key;
                        while (!(key=list.in.readUTF()).isEmpty()) {
                            String person = list.in.readUTF();
                            Relay.check(people.size() < 24 && person.length() <= 32);
                            people.put(Relay.id(key),person);
                        }
                    } finally { list.close(); }
                    for (String id : people.keySet()) {
                        if (!people.get(id).equals(online.get(id))) store.person(id,people.get(id));
                    }
                    publish(gen,(host ? "hosting" : "connected")+"  ·  "+people.size()+" active",people);
                    boolean busy = false;
                    for (String id : people.keySet()) {
                        if (gen != generation) return;
                        try {
                            if (store.transmit(ip,token,id,false)) { busy=true; changed(); }
                            if (store.transmit(ip,token,id,true)) busy=true;
                        } catch (IOException unavailable) { /* Leave queued for the next poll. */ }
                    }
                    Thread.sleep(busy ? 100 : 2500);
                }
            } catch (InterruptedException done) { return; }
            catch (Exception unavailable) {
                publish(gen,"offline  ·  retrying",Collections.<String,String>emptyMap());
                try { Thread.sleep(4000); } catch (InterruptedException done) { return; }
            } finally { if (channel != null) channel.close(); }
        }
    }
}

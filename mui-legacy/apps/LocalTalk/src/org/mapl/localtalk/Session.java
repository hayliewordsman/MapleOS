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
    static volatile Set<String> typing = Collections.emptySet();
    private static volatile String target = "";
    private static volatile long lastEdit;
    private static final Object wake = new Object();

    static void composing(String peer) {
        boolean immediate = !target.equals(peer) || System.nanoTime()-lastEdit>3500000000L;
        lastEdit=System.nanoTime();
        target=peer;
        if (immediate) synchronized (wake) { wake.notifyAll(); }
    }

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
        if (worker == null || !worker.isAlive() || (i != null && i.getBooleanExtra("restart",false))) {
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
        typing = Collections.emptySet();
        composing("");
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

    // Legacy relays close an unknown request without touching the registered inbox.
    private static final class Roster {
        int op=Relay.PROFILES;
        long revision;
        boolean first=true;
    }

    private Map<String,String> poll(String ip,String token,Roster roster,Set<String> writers) throws IOException {
        Map<String,String> people=new LinkedHashMap<String,String>();
        boolean extended=roster.op!=Relay.LIST;
        Relay.Link list=Relay.Link.connect(ip,roster.op,store.self,token);
        try {
            list.socket.setSoTimeout(5500);
            if (extended) list.out.writeUTF(System.nanoTime()-lastEdit < 3500000000L ? target : "");
            boolean photos=roster.op==Relay.PROFILES;
            if (photos) {
                Relay.writePhoto(list.out,roster.first ? store.photo(store.self) : null);
                list.out.writeLong(roster.revision);
            }
            list.out.flush();
            long version=photos ? list.in.readLong() : 0;
            String key;
            while (!(key=list.in.readUTF()).isEmpty()) {
                String person=list.in.readUTF();
                Relay.check(people.size()<24 && person.length()<=32);
                people.put(Relay.id(key),person);
                if (extended && list.in.readBoolean()) writers.add(key);
                if (photos) {
                    byte[] bytes=Relay.readPhoto(list.in);
                    if (bytes!=null && !key.equals(store.self) && store.setPhoto(key,bytes)) changed();
                }
            }
            roster.revision=version;
            return people;
        } finally { list.close(); }
    }

    private void sendLoop(int gen,String ip,String token) {
        while (gen==generation) {
            boolean busy=false;
            for (String id:online.keySet()) {
                if (gen!=generation) return;
                try {
                    if (store.transmit(ip,token,id,false)) { busy=true; changed(); }
                    if (store.transmit(ip,token,id,true)) busy=true;
                } catch (IOException | android.database.SQLException unavailable) {
                    // The queue is durable. Retry independently from roster checks.
                }
            }
            try { Thread.sleep(busy ? 120 : 1500); }
            catch (InterruptedException done) { return; }
        }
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
        final String secret=token;
        Thread sender=new Thread(()->sendLoop(gen,ip,secret),"localtalk-outbox");
        sender.start();
        long lastSuccess=0;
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
                Roster roster=new Roster();
                int failures=0;
                while (gen==generation && !link.socket.isClosed()) {
                    Set<String> writers=new HashSet<String>();
                    Map<String,String> people;
                    try {
                        people=poll(ip,token,roster,writers);
                    } catch (IOException failed) {
                        if (roster.first && roster.op!=Relay.LIST) {
                            roster.op=roster.op==Relay.PROFILES ? Relay.PRESENCE : Relay.LIST;
                            continue;
                        }
                        if (++failures>=3) throw failed;
                        Thread.sleep(600);
                        continue;
                    }
                    lastSuccess=System.nanoTime();
                    roster.first=false;
                    failures=0;
                    if (gen!=generation) return;
                    for (String id:people.keySet()) {
                        if (!people.get(id).equals(online.get(id))) store.person(id,people.get(id));
                    }
                    if (!typing.equals(writers)) { typing=writers; changed(); }
                    publish(gen,(host ? "hosting" : "connected")+"  ·  "+people.size()+" active",people);
                    synchronized (wake) { wake.wait(roster.op==Relay.LIST ? 2500 : 1250); }
                }
            } catch (InterruptedException done) { return; }
            catch (Exception unavailable) {
                if (gen!=generation) return;
                typing=Collections.emptySet();
                if (online.isEmpty() || System.nanoTime()-lastSuccess>12000000000L)
                    publish(gen,"offline  ·  retrying",Collections.<String,String>emptyMap());
                try { Thread.sleep(1800); } catch (InterruptedException done) { return; }
            } finally { if (channel != null) channel.close(); }
        }
    }
}

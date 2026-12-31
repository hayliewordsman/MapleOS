package org.mapl.localtalk;

import android.content.*;
import android.database.Cursor;
import android.database.sqlite.*;
import android.net.Uri;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.util.LruCache;
import android.provider.OpenableColumns;
import java.io.*;
import java.util.*;

final class Store extends SQLiteOpenHelper {
    final Context context;
    final SQLiteDatabase db;
    final SharedPreferences prefs;
    final String self;

    private static Store instance;
    static synchronized Store get(Context context) {
        if (instance == null) instance = new Store(context.getApplicationContext());
        return instance;
    }

    private Store(Context c) {
        super(c, "localtalk.db", null, 2);
        context = c;
        prefs = c.getSharedPreferences("profile", 0);
        self = prefs.getString("id", UUID.randomUUID().toString());
        prefs.edit().putString("id", self).commit();
        db = getWritableDatabase();
        db.execSQL("CREATE TABLE IF NOT EXISTS avatars(id TEXT PRIMARY KEY, photo BLOB)");
        db.execSQL("CREATE INDEX IF NOT EXISTS attachments ON msg(path)");
        db.execSQL("PRAGMA cache_size=96");
    }

    public void onCreate(SQLiteDatabase d) {
        d.execSQL("CREATE TABLE people (id TEXT PRIMARY KEY, name TEXT NOT NULL)");
        // Incoming state 1 = unread, 2 = read receipt queued, 3 = receipt confirmed.
        // Outgoing state 0 = pending, 1 = delivered, 2 = seen.
        d.execSQL("CREATE TABLE msg(mid TEXT, peer TEXT, mine INTEGER, state INTEGER," +
            "body TEXT, label TEXT, mime TEXT, path TEXT, stamp INTEGER, UNIQUE(peer,mine,mid))");
        d.execSQL("CREATE INDEX threads ON msg(peer)");
        d.execSQL("CREATE INDEX queue ON msg(mine,state,peer)");
        onUpgrade(d,1,2);
    }

    public void onUpgrade(SQLiteDatabase d, int oldVersion, int newVersion) {
        if (oldVersion < 2) {
            d.execSQL("ALTER TABLE msg ADD COLUMN pinned INTEGER NOT NULL DEFAULT 0");
            // Keep only IDs so an acknowledgement lost before a local delete cannot restore the message.
            d.execSQL("CREATE TABLE removed(peer TEXT, mid TEXT, PRIMARY KEY(peer,mid))");
        }
    }

    void remove(String peer, String mid, boolean mine, String path) {
        db.beginTransaction();
        try {
            if (!mine) db.execSQL("INSERT OR IGNORE INTO removed VALUES(?,?)",new Object[]{peer,mid});
            db.execSQL("DELETE FROM msg WHERE peer=? AND mid=? AND mine=?",new Object[]{peer,mid,mine?1:0});
            db.setTransactionSuccessful();
        } finally { db.endTransaction(); }
        if (!path.isEmpty()) Storage.delete(context,path);
        Alerts.update(this,false);
    }

    Cursor query(String sql, String... args) { return db.rawQuery(sql, args); }

    byte[] photo(String id) {
        Cursor c=query("SELECT photo FROM avatars WHERE id=?",id);
        try { return c.moveToFirst() ? c.getBlob(0) : new byte[0]; }
        finally { c.close(); }
    }

    private final LruCache<String,Bitmap> thumbnails=new LruCache<String,Bitmap>(8);

    static Bitmap decodePhoto(byte[] bytes) {
        if (bytes.length==0) return null;
        BitmapFactory.Options options=new BitmapFactory.Options();
        options.inPreferredConfig=Bitmap.Config.RGB_565;
        return BitmapFactory.decodeByteArray(bytes,0,bytes.length,options);
    }

    synchronized Bitmap thumbnail(String id) {
        Bitmap bitmap=thumbnails.get(id);
        if (bitmap==null) {
            bitmap=decodePhoto(photo(id));
            if (bitmap!=null) thumbnails.put(id,bitmap);
        }
        return bitmap;
    }

    synchronized boolean setPhoto(String id,byte[] bytes) {
        if (Arrays.equals(photo(id),bytes)) return false;
        if (bytes.length==0) db.delete("avatars","id=?",new String[]{id});
        else {
            BitmapFactory.Options bounds=new BitmapFactory.Options();
            bounds.inJustDecodeBounds=true;
            BitmapFactory.decodeByteArray(bytes,0,bytes.length,bounds);
            if (!"image/jpeg".equals(bounds.outMimeType) || bounds.outWidth!=96 || bounds.outHeight!=96) return false;
            db.execSQL("INSERT OR REPLACE INTO avatars VALUES(?,?)",new Object[]{id,bytes});
        }
        thumbnails.remove(id);
        return true;
    }

    void person(String id, String name) {
        db.execSQL("INSERT OR REPLACE INTO people VALUES(?,?)", new Object[]{id,name});
    }

    void add(String peer, String mid, boolean mine, String body, String label, String mime, String path) {
        db.execSQL("INSERT INTO msg(mid,peer,mine,state,body,label,mime,path,stamp) VALUES(?,?,?,?,?,?,?,?,?)", new Object[]{
            mid,peer,mine ? 1 : 0,mine ? 0 : 1,body,label,mime,path,System.currentTimeMillis()});
    }

    void send(String peer, String body, String replyId) {
        add(peer, UUID.randomUUID().toString(), true, body, "", replyId.isEmpty() ? "" : "reply/"+replyId, "");
    }

    File newFile() throws IOException { return Storage.create(context); }

    private final java.util.concurrent.Executor exports=java.util.concurrent.Executors.newSingleThreadExecutor();
    void exportIfRequested(final String path,final String name,final String type) {
        if (path.isEmpty() || !prefs.getBoolean("autoExport",false)) return;
        exports.execute(()->{
            try { Attachment.save(context,path,name,Attachment.type(name,type)); }
            catch (IOException | SecurityException e) {
                new android.os.Handler(context.getMainLooper()).post(()->Main.notice(context,
                    "saved in localtalk · could not copy to downloads",prefs.getBoolean("dark",false),
                    android.graphics.Typeface.createFromAsset(context.getAssets(),"500.ttf")));
            }
        });
    }

    void attach(String peer, Uri uri) throws IOException {
        ContentResolver r = context.getContentResolver();
        String label = uri.getLastPathSegment(), mime = r.getType(uri);
        if (mime == null) mime = android.webkit.MimeTypeMap.getSingleton().getMimeTypeFromExtension(
                android.webkit.MimeTypeMap.getFileExtensionFromUrl(uri.toString()).toLowerCase(Locale.ROOT));
        if ("content".equals(uri.getScheme())) {
            Cursor c = null;
            try { c = r.query(uri, new String[]{OpenableColumns.DISPLAY_NAME},null,null,null); }
            catch (RuntimeException unsupported) { /* Some file managers only support streams. */ }
            if (c != null) {
                try { if (c.moveToFirst()) label = c.getString(0); } finally { c.close(); }
            }
        }
        if (label == null || label.trim().length() == 0) label = "attachment";
        if (label.length() > 160) label = label.substring(0,160);
        mime=Attachment.type(label,mime);
        File file = newFile();
        boolean saved = false;
        try {
            InputStream in = r.openInputStream(uri);
            if (in == null) throw new IOException();
            try {
                FileOutputStream out = new FileOutputStream(file);
                try {
                    byte[] buf = new byte[8192];
                    int n, count = 0;
                    while ((n = in.read(buf)) != -1) {
                        count += n;
                        if (count > Relay.MAX) throw new IOException("32 MB limit");
                        out.write(buf,0,n);
                    }
                } finally { out.close(); }
            } finally { in.close(); }
            add(peer, UUID.randomUUID().toString(), true, "", label, mime, file.getName());
            saved = true;
            exportIfRequested(file.getName(),label,mime);
        } finally { Storage.finished(file); if (!saved) file.delete(); }
    }

    int receive(DataInputStream in) throws IOException {
        int op = in.readUnsignedByte();
        String peer = Relay.id(in.readUTF()), name = in.readUTF(), mid = Relay.id(in.readUTF());
        if (op == Relay.READ) {
            db.execSQL("UPDATE msg SET state=2 WHERE mine=1 AND peer=? AND mid=?",new Object[]{peer,mid});
            return 1;
        }
        Relay.check(op == Relay.SEND && name.length() <= 32);
        String body = in.readUTF(), label = in.readUTF(), mime = in.readUTF();
        int size = in.readInt();
        Relay.check(body.length() <= 4096 && label.length() <= 160 && mime.length() <= 120
                && (label.length() > 0 || (body.length() > 0 && size == 0)));
        Cursor c = query("SELECT state FROM msg WHERE mine=0 AND peer=? AND mid=? UNION ALL SELECT 1 FROM removed WHERE peer=? AND mid=?",peer,mid,peer,mid);
        try {
            if (c.moveToFirst()) {
                Relay.copy(in,null,size);
                return Math.min(2,c.getInt(0));
            }
        } finally { c.close(); }
        File file = label.length() == 0 ? null : newFile();
        boolean saved = false;
        try {
            if (file != null) {
                FileOutputStream out = new FileOutputStream(file);
                try { Relay.copy(in,out,size); } finally { out.close(); }
            }
            person(peer,name);
            add(peer,mid,false,body,label,mime,file == null ? "" : file.getName());
            saved = true;
            if (file!=null) exportIfRequested(file.getName(),label,mime);
            if (!peer.equals(Session.visiblePeer)) {
                try { Alerts.update(this,true); } catch (RuntimeException unavailable) { /* Delivery still succeeded. */ }
            }
            return 1;
        } finally { Storage.finished(file); if (!saved && file != null) file.delete(); }
    }

    boolean transmit(String ip, String token, String peer, boolean receipt) throws IOException {
        Cursor c = query("SELECT mid,body,label,mime,path FROM msg WHERE peer=? AND " +
                (receipt ? "mine=0 AND state=2" : "mine=1 AND state=0") + " ORDER BY rowid LIMIT 1",peer);
        String mid,body,label,mime,path;
        try {
            if (!c.moveToFirst()) return false;
            mid=c.getString(0); body=c.getString(1); label=c.getString(2);
            mime=c.getString(3); path=c.getString(4);
        } finally { c.close(); }
        File attachment=receipt || path.isEmpty() ? null : Storage.find(context,path);
        Relay.Link link = Relay.Link.connect(ip,receipt ? Relay.READ : Relay.SEND,self,token);
        try {
            DataOutputStream out = link.out;
            out.writeUTF(peer);
            out.flush();
            Relay.check(link.in.readBoolean());
            out.writeUTF(mid);
            if (!receipt) {
                out.writeUTF(body);
                out.writeUTF(label);
                out.writeUTF(mime);
                if (path.length() == 0) out.writeInt(0);
                else {
                    File file = attachment;
                    FileInputStream src = new FileInputStream(file);
                    try {
                        int size = (int)src.getChannel().size();
                        out.writeInt(size);
                        Relay.copy(src,out,size);
                    } finally { src.close(); }
                }
            }
            out.flush();
            int result = link.in.readUnsignedByte();
            Relay.check(result == 1 || result == 2);
            db.execSQL("UPDATE msg SET state=max(state,?) WHERE peer=? AND mid=? AND mine=?",
                    new Object[]{receipt ? 3 : result,peer,mid,receipt ? 0 : 1});
            return true;
        } finally { link.close(); }
    }
}

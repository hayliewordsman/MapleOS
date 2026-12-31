package org.mapl.localtalk;

import android.content.Context;
import android.database.Cursor;
import java.io.*;
import java.util.UUID;
import java.util.Arrays;
import java.util.HashSet;

/** Message rows hold a UUID, independent of the volume containing its bytes. */
final class Storage {
    private static File external(Context context) {
        try {
            File base=context.getExternalFilesDir(null);
            if (base==null) return null;
            File dir=new File(base,"attachments");
            if (!dir.isDirectory() && !dir.mkdir()) return null;
            if (!dir.getCanonicalFile().equals(new File(base.getCanonicalFile(),"attachments"))) return null;
            return dir;
        } catch (IOException | SecurityException unavailable) { return null; }
    }

    private static final HashSet<String> writing=new HashSet<String>();

    static synchronized File create(Context context) throws IOException {
        File file=allocate(context);
        writing.add(file.getName());
        return file;
    }

    static synchronized void finished(File file) {
        if (file!=null) writing.remove(file.getName());
    }

    static synchronized String clear(Store store) {
        File card=external(store.context);
        HashSet<String> keep=new HashSet<String>(writing);
        Cursor pending=store.query("SELECT path FROM msg WHERE mine=1 AND state=0 AND path<>''");
        try { while (pending.moveToNext()) keep.add(pending.getString(0)); }
        finally { pending.close(); }
        int removed=0,failed=0;
        long bytes=0;
        for (File dir:new File[]{store.context.getFilesDir(),card}) {
            if (dir==null) continue;
            File[] files=dir.listFiles();
            if (files==null) { failed++; continue; }
            for (File file:files) {
                String path=file.getName();
                if (keep.contains(path) || !file.isFile()) continue;
                if (dir!=card || !path.matches("move-[0-9]+[.]tmp")) {
                    try { Relay.id(path); } catch (IOException unrelated) { continue; }
                }
                long size=file.length();
                if (!file.delete()) { failed++; continue; }
                removed++;
                bytes+=size;
                store.db.execSQL("UPDATE msg SET body='attachment cleared · '||label,"+
                        "path='',label='',mime='' WHERE path=?",new Object[]{path});
            }
        }
        if (card!=null) card.delete(); // Only succeeds when empty.
        return removed+" files cleared · "+android.text.format.Formatter.formatFileSize(store.context,bytes)+
                (card==null ? " · SD card unavailable" : "")+(failed==0 ? "" : " · some files kept");
    }

    private static File allocate(Context context) throws IOException {
        String name=UUID.randomUUID().toString();
        File dir=external(context);
        if (dir!=null) {
            File file=new File(dir,name);
            try {
                if (file.createNewFile()) return file;
            } catch (IOException | SecurityException unavailable) { /* The card may be read-only. */ }
        }
        File file=new File(context.getFilesDir(),name);
        if (!file.createNewFile()) throw new IOException("cannot create attachment");
        return file;
    }

    static File find(Context context,String path) throws IOException {
        File original=new File(context.getFilesDir(),Relay.id(path));
        if (original.isFile()) return original;
        File dir=external(context);
        if (dir!=null) {
            File file=new File(dir,path);
            if (file.isFile() && file.getCanonicalFile().equals(new File(dir.getCanonicalFile(),path)))
                return file;
        }
        throw new FileNotFoundException("attachment storage unavailable");
    }

    static synchronized void delete(Context context,String path) {
        try { find(context,path).delete(); } catch (IOException ignored) {}
    }

    // Never delete a source on read errors, full media or failed verification.
    private static boolean sameBytes(File a,File b) throws IOException {
        if (a.length()!=b.length()) return false;
        DataInputStream left=new DataInputStream(new FileInputStream(a));
        try {
            DataInputStream right=new DataInputStream(new FileInputStream(b));
            try {
                byte[] x=new byte[8192],y=new byte[8192];
                for (long remaining=a.length();remaining>0;remaining-=x.length) {
                    int n=(int)Math.min(remaining,x.length);
                    left.readFully(x,0,n);
                    right.readFully(y,0,n);
                    if (!Arrays.equals(x,y)) return false;
                }
                return left.read()==-1 && right.read()==-1;
            } finally { right.close(); }
        } finally { left.close(); }
    }

    private static synchronized void move(File source,File dir) throws IOException {
        File dest=new File(dir,source.getName());
        if (!dest.exists()) {
            File temp=File.createTempFile("move-",".tmp",dir);
            try {
                FileInputStream in=new FileInputStream(source);
                try {
                    FileOutputStream out=new FileOutputStream(temp);
                    try {
                        Relay.copy(in,out,(int)source.length());
                        out.getFD().sync();
                    } finally { out.close(); }
                } finally { in.close(); }
                if (!temp.renameTo(dest)) throw new IOException("cannot move attachment");
            } finally { temp.delete(); }
        }
        if (!dest.getCanonicalFile().equals(new File(dir.getCanonicalFile(),source.getName())) ||
                !sameBytes(source,dest) || !source.delete()) throw new IOException("original retained");
    }

    static String clearInternal(Store store) {
        File dir=external(store.context);
        if (dir==null) return "SD card unavailable · originals kept";
        int moved=0,failed=0;
        long bytes=0;
        Cursor c=store.query("SELECT path FROM msg WHERE path<>''");
        try {
            while (c.moveToNext()) {
                try {
                    File source=new File(store.context.getFilesDir(),Relay.id(c.getString(0)));
                    if (!source.isFile()) continue;
                    long size=source.length();
                    move(source,dir);
                    moved++;
                    bytes+=size;
                } catch (IOException | SecurityException e) { failed++; }
            }
        } finally { c.close(); }
        return moved+" moved · "+android.text.format.Formatter.formatFileSize(store.context,bytes)+
                " removed from internal files"+(failed==0 ? "" : " · "+failed+" kept");
    }
}

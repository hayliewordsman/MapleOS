package org.mapl.localtalk;

import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.os.Environment;
import android.webkit.MimeTypeMap;
import java.io.*;
import java.util.Locale;
import java.util.concurrent.*;

final class Attachment {
    static final String APK="application/vnd.android.package-archive";
    static final String BINARY="application/octet-stream";
    // Keep decoded images and queued work small when the user flings through a chat.
    static final Executor previews = new ThreadPoolExecutor(0,1,10,TimeUnit.SECONDS,
            new ArrayBlockingQueue<Runnable>(16),new ThreadPoolExecutor.DiscardOldestPolicy());

    static String type(String label,String supplied) {
        String ext=label.substring(label.lastIndexOf('.')+1).toLowerCase(Locale.ROOT);
        if ("apk".equals(ext)) return APK;
        String known=MimeTypeMap.getSingleton().getMimeTypeFromExtension(ext);
        if (known!=null) return known;
        if (supplied==null || supplied.length()>120 || !supplied.matches("[a-zA-Z0-9.+_-]+/[a-zA-Z0-9.+_-]+"))
            return BINARY;
        return supplied;
    }

    static Bitmap preview(Context ctx,String path) throws IOException {
        String src=Storage.find(ctx,path).getPath();
        BitmapFactory.Options opt=new BitmapFactory.Options();
        opt.inJustDecodeBounds=true;
        BitmapFactory.decodeFile(src,opt);
        if (opt.outWidth<1 || opt.outHeight<1) return null;
        opt.inSampleSize=1;
        while (Math.max(opt.outWidth,opt.outHeight)/opt.inSampleSize>240) opt.inSampleSize*=2;
        opt.inJustDecodeBounds=false;
        opt.inPreferredConfig=Bitmap.Config.RGB_565;
        return BitmapFactory.decodeFile(src,opt);
    }

    private static void ensureDirectory(File parent,File dir) throws IOException {
        if (!dir.getCanonicalFile().equals(new File(parent.getCanonicalFile(),dir.getName())))
            throw new IOException("invalid downloads folder");
        if (dir.mkdir()) {
            // On emulated FAT Android supplies the permissions. POSIX volumes inherit umask 077.
            dir.setExecutable(true,false);
            dir.setReadable(true,false);
        } else if (!dir.isDirectory()) throw new IOException("downloads unavailable");
    }

    static File save(Context ctx,String path,String label,String mime) throws IOException {
        File downloads=Environment.getExternalStoragePublicDirectory(Environment.DIRECTORY_DOWNLOADS);
        File dir=new File(downloads,"localtalk");
        ensureDirectory(downloads.getParentFile(),downloads);
        ensureDirectory(downloads,dir);
        String name=label.replaceAll("[^\\p{L}\\p{N} ._()-]","_").trim().replaceFirst("^\\.+","");
        if (name.isEmpty()) name="attachment";
        if (APK.equals(mime)) {
            if (name.toLowerCase(Locale.ROOT).endsWith(".apk")) name=name.substring(0,name.length()-4);
            name+=".apk";
        }
        int dot=name.lastIndexOf('.');
        String suffix=dot>0 && name.length()-dot<=12 ? name.substring(dot) : "";
        String stem=name.substring(0,name.length()-suffix.length());
        if (stem.length()>56) stem=stem.substring(0,56);
        File dest;
        int n=0;
        do {
            if (n>=1000) throw new IOException("too many copies");
            dest=new File(dir,stem+(n==0 ? "" : " ("+n+")")+suffix);
            n++;
        } while (!dest.createNewFile());
        boolean complete=false;
        try {
            File source=Storage.find(ctx,path);
            FileInputStream in=new FileInputStream(source);
            try {
                FileOutputStream out=new FileOutputStream(dest);
                try { Relay.copy(in,out,(int)source.length()); }
                finally { out.close(); }
            } finally { in.close(); }
            dest.setReadable(true,false);
            complete=true;
            return dest;
        } finally { if (!complete) dest.delete(); }
    }
}

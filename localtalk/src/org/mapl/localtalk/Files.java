package org.mapl.localtalk;

import android.content.*;
import android.database.*;
import android.net.Uri;
import android.os.ParcelFileDescriptor;
import android.provider.OpenableColumns;
import java.io.*;

/** Read-only grants for individual private attachments. */
public class Files extends ContentProvider {
    public boolean onCreate() { return true; }
    private File file(Uri u) throws FileNotFoundException {
        try { return new File(getContext().getFilesDir(),Relay.id(u.getLastPathSegment())); }
        catch (Exception e) { throw new FileNotFoundException(); }
    }
    public ParcelFileDescriptor openFile(Uri u,String mode) throws FileNotFoundException {
        if (!"r".equals(mode)) throw new FileNotFoundException();
        return ParcelFileDescriptor.open(file(u),ParcelFileDescriptor.MODE_READ_ONLY);
    }
    public String getType(Uri u) { return u.getQueryParameter("mime"); }
    public Cursor query(Uri u,String[] p,String s,String[] a,String sort) {
        if (p == null) p = new String[]{OpenableColumns.DISPLAY_NAME,OpenableColumns.SIZE};
        MatrixCursor c = new MatrixCursor(p);
        Object[] row = new Object[p.length];
        try {
            for (int i=0;i<p.length;i++) {
                if (OpenableColumns.DISPLAY_NAME.equals(p[i])) row[i]=u.getQueryParameter("name");
                if (OpenableColumns.SIZE.equals(p[i])) row[i]=file(u).length();
            }
            c.addRow(row);
        } catch (FileNotFoundException ignored) {}
        return c;
    }
    public Uri insert(Uri u,ContentValues v) { throw new UnsupportedOperationException(); }
    public int delete(Uri u,String s,String[] a) { throw new UnsupportedOperationException(); }
    public int update(Uri u,ContentValues v,String s,String[] a) { throw new UnsupportedOperationException(); }
}

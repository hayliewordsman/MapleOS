package org.mapl.localtalk;

import android.content.ContentResolver;
import android.graphics.*;
import android.net.Uri;
import android.view.*;
import java.io.*;

/** Work from a sampled image and retain only the square JPEG. */
final class PhotoCrop extends View {
    private final Bitmap source;
    private final Paint paint=new Paint(Paint.FILTER_BITMAP_FLAG);
    private float x=.5f,y=.5f,zoom=1,lastX,lastY;

    static Bitmap load(ContentResolver resolver,Uri uri) throws IOException {
        BitmapFactory.Options opt=new BitmapFactory.Options();
        opt.inJustDecodeBounds=true;
        decode(resolver,uri,opt);
        if (opt.outWidth<=0 || opt.outHeight<=0) throw new IOException();
        opt.inSampleSize=1;
        while (Math.max(opt.outWidth,opt.outHeight)/opt.inSampleSize>768) opt.inSampleSize*=2;
        opt.inJustDecodeBounds=false;
        opt.inPreferredConfig=Bitmap.Config.RGB_565;
        Bitmap bitmap=decode(resolver,uri,opt);
        if (bitmap==null) throw new IOException();
        return bitmap;
    }

    private static Bitmap decode(ContentResolver resolver,Uri uri,BitmapFactory.Options opt) throws IOException {
        InputStream stream=resolver.openInputStream(uri);
        if (stream==null) throw new IOException();
        try { return BitmapFactory.decodeStream(stream,null,opt); }
        finally { stream.close(); }
    }

    PhotoCrop(Main app,Bitmap source) {
        super(app);
        this.source=source;
        setContentDescription("drag to position photo");
    }

    private float side() { return Math.min(source.getWidth(),source.getHeight())/zoom; }
    private float clamp(float value,float margin) {
        return Math.max(margin,Math.min(1-margin,value));
    }
    void zoom(float factor) {
        zoom=Math.max(1,Math.min(4,zoom*factor));
        x=clamp(x,side()/2/source.getWidth());
        y=clamp(y,side()/2/source.getHeight());
        invalidate();
    }
    public boolean onTouchEvent(MotionEvent event) {
        if (event.getAction()==MotionEvent.ACTION_DOWN) getParent().requestDisallowInterceptTouchEvent(true);
        if (event.getAction()==MotionEvent.ACTION_MOVE) {
            x+=(lastX-event.getX())*side()/getWidth()/source.getWidth();
            y+=(lastY-event.getY())*side()/getWidth()/source.getHeight();
            zoom(1);
        }
        lastX=event.getX();
        lastY=event.getY();
        return true;
    }
    private void drawSquare(Canvas canvas,int size) {
        int length=Math.max(1,Math.round(side()));
        int left=Math.round(x*source.getWidth()-side()/2);
        int top=Math.round(y*source.getHeight()-side()/2);
        canvas.drawBitmap(source,new Rect(left,top,left+length,top+length),new Rect(0,0,size,size),paint);
    }
    protected void onDraw(Canvas canvas) { drawSquare(canvas,getWidth()); }

    byte[] jpeg() {
        Bitmap small=Bitmap.createBitmap(96,96,Bitmap.Config.RGB_565);
        new Canvas(small).drawColor(0xfff5eae0);
        drawSquare(new Canvas(small),96);
        ByteArrayOutputStream bytes=new ByteArrayOutputStream();
        if (!small.compress(Bitmap.CompressFormat.JPEG,82,bytes) || bytes.size()>Relay.PHOTO_LIMIT) return null;
        return bytes.toByteArray();
    }
}

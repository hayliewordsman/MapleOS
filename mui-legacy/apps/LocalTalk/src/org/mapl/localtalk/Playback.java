package org.mapl.localtalk;

import android.graphics.*;
import android.media.*;
import android.text.TextUtils;
import android.view.*;
import android.widget.*;
import java.io.*;

/** One active player for the activity. List recycling never starts playback. */
final class Playback {
    final Main app;
    FrameLayout viewer;
    private VideoView video;
    private MediaPlayer player;
    private String track="";
    private boolean ready,playing;
    private final Paint paint=new Paint(Paint.ANTI_ALIAS_FLAG);

    // UUID paths are immutable. Keep art and both labels together across row recycling.
    final android.util.LruCache<String,Metadata> tracks=
            new android.util.LruCache<String,Metadata>(512*1024) {
        protected int sizeOf(String key,Metadata value) {
            return 512+(value.image==null ? 0 : value.image.getByteCount());
        }
    };

    Playback(Main activity) { app=activity; }

    static boolean handles(String mime) {
        return mime.startsWith("image/") || mime.startsWith("video/") || mime.startsWith("audio/");
    }

    private void updateControls() {
        if (app.list==null) return;
        for (int i=0;i<app.list.getChildCount();i++) {
            View view=app.list.getChildAt(i);
            if (view instanceof Main.Bubble) {
                Tile tile=((Main.Bubble)view).tile;
                if (tile!=null) tile.sync();
            }
        }
    }

    void stop() {
        if (player!=null) {
            player.release();
            player=null;
            track="";
            ready=playing=false;
            updateControls();
        }
        if (viewer!=null) {
            if (video!=null) video.stopPlayback();
            video=null;
            app.surface.removeView(viewer);
            viewer=null;
            app.root.setVisibility(View.VISIBLE);
            app.getWindow().clearFlags(WindowManager.LayoutParams.FLAG_FULLSCREEN);
            app.visible();
        }
    }

    void open(Main.Item item, File file) {
        if (item.mime.startsWith("audio/")) {
            audio(item,file);
            return;
        }
        stop();
        Session.visiblePeer=null;
        Session.composing("");
        ((android.view.inputmethod.InputMethodManager)app.getSystemService(Main.INPUT_METHOD_SERVICE))
                .hideSoftInputFromWindow(app.root.getWindowToken(),0);
        final FrameLayout screen=viewer=new FrameLayout(app);
        screen.setBackgroundColor(app.dark ? 0xff191617 : app.PAPER);
        screen.setClickable(true);
        screen.setFocusableInTouchMode(true);
        app.surface.addView(screen,-1,-1);
        app.root.setVisibility(View.INVISIBLE);
        screen.requestFocus();
        app.getWindow().addFlags(WindowManager.LayoutParams.FLAG_FULLSCREEN);
        if (item.mime.startsWith("video/")) playVideo(file);
        else {
            ImageView image=new ImageView(app);
            image.setScaleType(ImageView.ScaleType.FIT_CENTER);
            image.setContentDescription(item.label);
            screen.addView(image,-1,-1);
            Attachment.previews.execute(()->{
                Bitmap decoded=null;
                try { decoded=Attachment.image(file,960); }
                catch (RuntimeException | OutOfMemoryError unavailable) { /* show error below */ }
                final Bitmap result=decoded;
                app.handler.post(()->{
                    if (viewer!=screen) return;
                    if (result!=null) image.setImageBitmap(result);
                    else { stop(); app.toast("could not display photo"); }
                });
            });
        }
        for (boolean back:new boolean[]{true,false}) {
            Control control=new Control(back ? 2 : 3);
            control.setContentDescription(back ? "back" : "message actions");
            control.setOnClickListener(v->{
                if (back) stop();
                else {
                    if (video!=null && video.isPlaying()) video.pause();
                    app.actions(item);
                }
            });
            FrameLayout.LayoutParams lp=new FrameLayout.LayoutParams(app.dp(48),app.dp(48),
                    Gravity.TOP|(back ? Gravity.LEFT : Gravity.RIGHT));
            lp.setMargins(app.dp(8),app.dp(6),app.dp(8),0);
            screen.addView(control,lp);
        }
    }

    private void audio(Main.Item item,File file) {
        try {
            if (track.equals(item.path)) {
                if (!ready) { stop(); return; }
                if (playing) player.pause(); else player.start();
                playing=!playing;
                updateControls();
                return;
            }
            stop();
            player=new MediaPlayer();
            track=item.path;
            player.setAudioStreamType(AudioManager.STREAM_MUSIC);
            player.setOnCompletionListener(p->{ if (player==p) stop(); });
            player.setOnErrorListener((p,what,extra)->{
                if (player==p) fail();
                return true;
            });
            player.setOnPreparedListener(p->{
                if (p!=player) return;
                try {
                    p.start();
                    ready=playing=true;
                    updateControls();
                } catch (RuntimeException e) { fail(); }
            });
            player.setDataSource(file.getPath());
            player.prepareAsync();
            updateControls();
        } catch (IOException | RuntimeException e) { fail(); }
    }

    private void fail() {
        stop();
        app.toast("this media could not play on this device");
    }

    private void playVideo(File file) {
        final VideoView movie=video=new VideoView(app);
        viewer.addView(movie,new FrameLayout.LayoutParams(-1,-1,Gravity.CENTER));
        LinearLayout bar=app.box(false);
        bar.setBackgroundColor(app.dark ? 0xee211d1e : 0xeefffaf4);
        Control toggle=new Control(0);
        SeekBar progress=new SeekBar(app) {
            final Paint pen=new Paint(Paint.ANTI_ALIAS_FLAG);
            @Override protected synchronized void onDraw(Canvas canvas) {
                float y=getHeight()/2f;
                float l=getPaddingLeft(),r=getWidth()-getPaddingRight();
                float x=l+(r-l)*getProgress()/Math.max(1,getMax());
                pen.setStrokeCap(Paint.Cap.ROUND);
                pen.setStrokeWidth(app.dp(4));
                pen.setColor(app.dark ? 0xff5b3a34 : 0xfff3d6c8);
                canvas.drawLine(l,y,r,y,pen);
                pen.setColor(app.ACCENT);
                canvas.drawLine(l,y,x,y,pen);
                canvas.drawCircle(x,y,app.dp(isPressed() ? 9 : 7),pen);
            }
        };
        progress.setBackgroundColor(Color.TRANSPARENT);
        progress.setPadding(app.dp(12),0,app.dp(20),0);
        progress.setContentDescription("video position");
        bar.addView(toggle,app.dp(50),app.dp(50));
        bar.addView(progress,new LinearLayout.LayoutParams(0,app.dp(48),1));
        viewer.addView(bar,new FrameLayout.LayoutParams(-1,-2,Gravity.BOTTOM));
        toggle.setOnClickListener(v->{
            if (movie.isPlaying()) movie.pause(); else movie.start();
            toggle.pause(movie.isPlaying());
        });
        movie.setOnClickListener(v->toggle.performClick());
        progress.setOnSeekBarChangeListener(new SeekBar.OnSeekBarChangeListener(){
            public void onStartTrackingTouch(SeekBar v) {}
            public void onStopTrackingTouch(SeekBar v) {}
            public void onProgressChanged(SeekBar v,int pos,boolean user) {
                if (user && movie==video) movie.seekTo(pos);
            }
        });
        movie.setOnErrorListener((p,what,extra)->{
            if (movie==video) fail();
            return true;
        });
        movie.setOnPreparedListener(p->{
            if (movie!=video) return;
            progress.setMax(Math.max(1,p.getDuration()));
            if (app.overlay==null) movie.start();
            app.handler.post(new Runnable(){
                public void run() {
                    if (movie!=video) return;
                    toggle.pause(movie.isPlaying());
                    if (!progress.isPressed()) progress.setProgress(movie.getCurrentPosition());
                    app.handler.postDelayed(this,400);
                }
            });
        });
        movie.setVideoPath(file.getPath());
    }

    /** Custom glyphs keep controls legible on Jelly Bean fonts. */
    final class Control extends View {
        int type;
        Control(int type) { super(app); this.type=type; }
        void pause(boolean value) {
            int next=value ? 1 : 0;
            if (type!=next) { type=next; invalidate(); }
            setContentDescription(value ? "pause" : "play");
        }
        protected void onDraw(Canvas c) {
            float r=Math.min(getWidth(),getHeight())*.45f;
            c.save();
            c.translate(getWidth()/2f,getHeight()/2f);
            c.scale(r/20,r/20);
            paint.setColor(0xd930201c);
            c.drawCircle(0,0,20,paint);
            paint.setColor(0xfff5eae0);
            if (type==0) {
                Path triangle=new Path();
                triangle.moveTo(-5,-9); triangle.lineTo(10,0); triangle.lineTo(-5,9);
                triangle.close(); c.drawPath(triangle,paint);
            } else if (type==1) {
                c.drawRect(-7,-8,-2,8,paint); c.drawRect(2,-8,7,8,paint);
            } else if (type==2) {
                paint.setStrokeWidth(2);
                c.drawLine(-8,0,8,0,paint); c.drawLine(-8,0,0,-8,paint); c.drawLine(-8,0,0,8,paint);
            } else {
                for (int y=-7;y<=7;y+=7) c.drawCircle(0,y,2,paint);
            }
            c.restore();
        }
    }

    final class Tile extends LinearLayout {
        final ImageView cover;
        final Control button;
        final TextView title,artist;
        final LinearLayout details;
        final FrameLayout frame;
        volatile Main.Item item;
        Tile() {
            super(app);
            setGravity(Gravity.CENTER_VERTICAL);
            frame=new FrameLayout(app);
            cover=new ImageView(app);
            frame.addView(cover,-1,-1);
            button=new Control(0);
            button.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO);
            frame.addView(button,new FrameLayout.LayoutParams(app.dp(42),app.dp(42),Gravity.CENTER));
            addView(frame);
            details=app.box(true);
            app.pad(details,10,4);
            title=app.text("",5,16,app.INK);
            artist=app.text("",4,14,app.MUTED);
            for (TextView line:new TextView[]{title,artist}) {
                line.setSingleLine();
                line.setEllipsize(TextUtils.TruncateAt.END);
                details.addView(line,-1,-2);
            }
            addView(details,-2,-2);
            setOnClickListener(v->app.viewFile(item));
            setOnLongClickListener(v->{app.actions(item);return true;});
        }
        void sync() {
            if (item==null) return;
            boolean pause=track.equals(item.path) && playing;
            button.pause(pause);
            setContentDescription((button.getVisibility()==VISIBLE ? (pause ? "pause " : "play ") : "open ")+item.label);
        }
        void release() {
            item=null;
            cover.setImageDrawable(null);
        }
        void render(Metadata result,boolean photo) {
            if (result.image!=null) cover.setImageBitmap(result.image);
            else if (photo) cover.setImageResource(R.drawable.leaf);
            if (result.title!=null && !result.title.isEmpty()) title.setText(result.title);
            if (result.artist!=null && !result.artist.isEmpty()) artist.setText(result.artist);
        }
        void bind(Main.Item row) {
            boolean same=item!=null && item.path.equals(row.path);
            item=row;
            if (same) { sync(); return; }
            boolean audio=row.mime.startsWith("audio/");
            boolean photo=row.mime.startsWith("image/");
            setBackground(app.shape(app.PALE,12));
            cover.setImageDrawable(null);
            cover.setScaleType(audio ? ImageView.ScaleType.CENTER_CROP : ImageView.ScaleType.FIT_CENTER);
            if (audio) cover.setImageResource(R.drawable.leaf);
            frame.setLayoutParams(new LinearLayout.LayoutParams(app.dp(audio ? 62 : 196),
                    app.dp(audio ? 62 : photo ? 136 : 112)));
            button.setVisibility(photo ? GONE : VISIBLE);
            details.setVisibility(audio ? VISIBLE : GONE);
            details.getLayoutParams().width=Math.min(app.dp(210),app.getResources().getDisplayMetrics().widthPixels-app.dp(110));
            title.setText(row.label);
            artist.setText("unknown artist");
            sync();
            Metadata cached=audio ? tracks.get(row.path) : null;
            if (cached!=null) { render(cached,false); return; }
            Attachment.previews.execute(()->{
                // Recheck after waiting for the single preview worker.
                Main.Item current=item;
                if (current==null || !current.path.equals(row.path)) return;
                Metadata loaded=audio ? tracks.get(row.path) : null;
                if (loaded==null) {
                    loaded=new Metadata();
                    try {
                        File src=Storage.find(app,row.path);
                        if (photo) loaded.image=Attachment.image(src,240);
                        else loaded.read(src,audio);
                        if (audio) tracks.put(row.path,loaded);
                    } catch (IOException | RuntimeException | OutOfMemoryError unsupported) {
                        // Leave transient failures uncached.
                    }
                }
                final Metadata result=loaded;
                app.handler.post(()->{
                    if (app.isDestroyed() || item==null || !item.path.equals(row.path)) return;
                    render(result,photo);
                });
            });
        }
    }

    static final class Metadata {
        String title,artist;
        Bitmap image;
        void read(File src,boolean audio) {
            MediaMetadataRetriever reader=new MediaMetadataRetriever();
            try {
                reader.setDataSource(src.getPath());
                if (audio) {
                    title=AudioTags.clean(reader.extractMetadata(MediaMetadataRetriever.METADATA_KEY_TITLE));
                    artist=AudioTags.clean(reader.extractMetadata(MediaMetadataRetriever.METADATA_KEY_ARTIST));
                    byte[] art=reader.getEmbeddedPicture();
                    if (art==null) return;
                    BitmapFactory.Options opt=new BitmapFactory.Options();
                    opt.inJustDecodeBounds=true;
                    BitmapFactory.decodeByteArray(art,0,art.length,opt);
                    opt.inSampleSize=1;
                    while (Math.max(opt.outWidth,opt.outHeight)/opt.inSampleSize>128) opt.inSampleSize*=2;
                    opt.inJustDecodeBounds=false;
                    opt.inPreferredConfig=Bitmap.Config.RGB_565;
                    image=BitmapFactory.decodeByteArray(art,0,art.length,opt);
                } else {
                    Bitmap frame=reader.getFrameAtTime(0,MediaMetadataRetriever.OPTION_CLOSEST_SYNC);
                    if (frame==null) return;
                    double scale=Math.min(1.0,240.0/Math.max(frame.getWidth(),frame.getHeight()));
                    int w=Math.max(1,(int)(frame.getWidth()*scale));
                    int h=Math.max(1,(int)(frame.getHeight()*scale));
                    image=Bitmap.createBitmap(w,h,Bitmap.Config.RGB_565);
                    new Canvas(image).drawBitmap(frame,null,new Rect(0,0,w,h),new Paint(Paint.FILTER_BITMAP_FLAG));
                    frame.recycle();
                }
            } finally { reader.release(); }
        }
    }
}

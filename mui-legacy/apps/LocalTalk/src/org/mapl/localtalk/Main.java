package org.mapl.localtalk;

import android.app.*;
import android.content.*;
import android.database.Cursor;
import android.graphics.*;
import android.graphics.drawable.GradientDrawable;
import android.net.Uri;
import android.net.wifi.WifiManager;
import android.os.*;
import android.text.*;
import android.text.style.*;
import android.view.*;
import android.view.inputmethod.InputMethodManager;
import android.widget.*;
import java.net.*;
import java.util.*;
import java.util.regex.*;
import java.io.File;

public class Main extends Activity {
    int PAPER, INK, MUTED, ROSE, CLAY, CREAM, PALE, ACCENT, HIGHLIGHT;
    boolean dark;
    final Playback playback=new Playback(this);

    void palette(boolean night) {
        dark=night;
        PAPER=night ? 0xff211d1e : 0xfffffaf4;
        INK=night ? 0xfff5eae0 : 0xff30201c;
        MUTED=night ? 0xffcfbdb2 : 0xff644f48;
        PALE=night ? 0xff392e2d : 0xfff0e5db;
        ACCENT=night ? 0xffe49b82 : 0xff762e1e;
        ROSE=night ? 0xff5b3a34 : 0xffe49b82;
        CLAY=night ? 0xffe49b82 : 0xffa76756;
        CREAM=night ? 0xff30201c : 0xfff5eae0;
        HIGHLIGHT=night ? 0xff883c28 : 0xffe49b82;
        getWindow().setBackgroundDrawable(new android.graphics.drawable.ColorDrawable(PAPER));
    }
    static final int HOME=1, PEOPLE=2, CHAT=3, MEDIA=4, SETTINGS=5, OPTIONS=6, PINS=7;
    static final Pattern MARK=Pattern.compile("(\\*\\*\\*|\\*\\*|__|\\*)(.+?)\\1",Pattern.DOTALL);
    FrameLayout surface, overlay;
    Cursor data;
    TextView down;
    boolean locked, verifying;
    final ArrayList<Uri> shares=new ArrayList<Uri>();
    Uri picked,photoPick;
    ImageView profilePreview,chatPhoto;
    TextView removePhoto;
    byte[] profileDraft;
    String editName,editIp;
    boolean editHost;
    final Runnable launch=()->route(HOME);
    final Typeface[] fonts=new Typeface[7];
    Store store;
    LinearLayout root;
    ListView list;
    TextView connection;
    EditText draft;
    String replyId="", replyQuote="";
    LinearLayout replyBar;
    TextView replyText;
    int screen;
    String peer="", contact="", picking="";
    boolean resumed;
    final Handler handler=new Handler();
    final Runnable reload=new Runnable() { public void run() { refresh(); } };
    final Runnable update=new Runnable() {
        public void run() { handler.removeCallbacks(reload); handler.post(reload); }
    };

    int dp(int n) { return Math.round(n*getResources().getDisplayMetrics().density); }
    GradientDrawable shape(int color,int radius) {
        GradientDrawable d=new GradientDrawable();
        d.setColor(color);
        d.setCornerRadius(dp(radius));
        return d;
    }
    LinearLayout box(boolean vertical) {
        LinearLayout b=new LinearLayout(this);
        b.setOrientation(vertical ? LinearLayout.VERTICAL : LinearLayout.HORIZONTAL);
        b.setGravity(Gravity.CENTER_VERTICAL);
        return b;
    }
    void pad(View v,int x,int y) { v.setPadding(dp(x),dp(y),dp(x),dp(y)); }
    TextView text(CharSequence value,int weight,int size,int color) {
        TextView t=new TextView(this);
        t.setTypeface(fonts[weight]);
        t.setTextSize(size);
        t.setTextColor(color);
        t.setText(value);
        t.setGravity(Gravity.CENTER_VERTICAL);
        return t;
    }
    TextView button(String title,View.OnClickListener click) {
        TextView v=text(title,5,15,ACCENT);
        v.setGravity(Gravity.CENTER);
        v.setMinHeight(dp(44));
        v.setMinWidth(dp(44));
        v.setBackground(shape(PALE,22));
        pad(v,12,4);
        v.setOnClickListener(click);
        return v;
    }
    TextView primary(String title,View.OnClickListener click) {
        TextView v=button(title,click);
        v.setTextColor(CREAM);
        v.setBackground(shape(ACCENT,22));
        return v;
    }
    void stretch(LinearLayout row,View v) {
        row.addView(v,new LinearLayout.LayoutParams(0,-2,1));
    }
    void gap(LinearLayout row,int n) { row.addView(new Space(this),dp(n),dp(n)); }
    void line(LinearLayout parent) {
        View v=new View(this);
        v.setBackgroundColor(PALE);
        parent.addView(v,-1,dp(1));
    }
    void toast(String msg) { notice(this,msg,dark,fonts[5]); }

    static void notice(Context context,String msg,boolean dark,Typeface face) {
        int unit=Math.max(1,Math.round(context.getResources().getDisplayMetrics().density));
        GradientDrawable pill=new GradientDrawable();
        pill.setColor(dark ? 0xffe49b82 : 0xff30201c);
        pill.setCornerRadius(20*unit);
        TextView label=new TextView(context);
        label.setText(msg);
        label.setTextColor(dark ? 0xff30201c : 0xfff5eae0);
        label.setTextSize(15);
        label.setTypeface(face);
        label.setGravity(Gravity.CENTER);
        label.setBackground(pill);
        label.setPadding(18*unit,10*unit,18*unit,10*unit);
        Toast toast=new Toast(context);
        toast.setView(label);
        toast.setDuration(Toast.LENGTH_SHORT);
        toast.show();
    }

    protected void onCreate(Bundle state) {
        super.onCreate(state);
        // Keep software surface buffers small on low-memory Jelly Bean tablets.
        getWindow().setFormat(PixelFormat.RGB_565);
        store=Store.get(this);
        palette(store.prefs.getBoolean("dark",false));
        for (int i=3;i<=6;i++) fonts[i]=Typeface.createFromAsset(getAssets(),i+"00.ttf");
        if (state!=null) {
            peer=state.getString("peer","");
            contact=state.getString("contact","");
            picking=state.getString("picking","");
            screen=state.getInt("screen",HOME);
            ArrayList<Uri> saved=state.getParcelableArrayList("shares");
            if (saved!=null) shares.addAll(saved);
        } else readIntent(getIntent());
        if (Pin.enabled(store.prefs)) { lock(); return; }
        if (screen!=0 || !shares.isEmpty()) { route(screen==0 ? HOME : screen); return; }
        FrameLayout splash=new FrameLayout(this);
        splash.setBackgroundColor(PAPER);
        LinearLayout title=box(true);
        title.setGravity(Gravity.CENTER);
        ImageView icon=new ImageView(this);
        icon.setImageResource(R.drawable.localtalk);
        title.addView(icon,dp(78),dp(78));
        gap(title,6);
        title.addView(text("localtalk",5,28,INK),-2,-2);
        splash.addView(title,new FrameLayout.LayoutParams(-2,-2,Gravity.CENTER));
        LinearLayout brand=brand(false);
        pad(brand,0,18);
        splash.addView(brand,new FrameLayout.LayoutParams(-2,-2,Gravity.BOTTOM|Gravity.CENTER_HORIZONTAL));
        splash.addOnLayoutChangeListener((v,l,t,r,b,ol,ot,orr,ob)->{
            boolean compact=b-t<dp(310);
            int size=dp(compact ? 48 : 78);
            if (icon.getLayoutParams().width!=size) {
                icon.setLayoutParams(new LinearLayout.LayoutParams(size,size));
                pad(brand,0,compact ? 4 : 18);
            }
            title.setTranslationY(compact ? -dp(22) : 0);
        });
        setContentView(splash);
        handler.postDelayed(launch,1050);
    }
    protected void onSaveInstanceState(Bundle b) {
        saveDraft();
        b.putInt("screen",screen==0 ? HOME : screen);
        b.putString("peer",peer);
        b.putString("contact",contact);
        b.putString("picking",picking);
        b.putParcelableArrayList("shares",shares);
        super.onSaveInstanceState(b);
    }
    protected void onResume() {
        super.onResume();
        resumed=true;
        Session.refresh=update;
        if (configured() && !store.prefs.getBoolean("paused",false)) startService(new Intent(this,Session.class));
        if (!locked) { refresh(); finishPick(); }
    }
    protected void onPause() {
        resumed=false;
        playback.stop();
        epoch++;
        Session.refresh=null;
        Session.composing("");
        Session.visiblePeer=null;
        saveDraft();
        if (Pin.enabled(store.prefs)) lock();
        super.onPause();
    }
    protected void onDestroy() {
        closeList();
        handler.removeCallbacksAndMessages(null);
        super.onDestroy();
    }
    boolean configured() { return store.prefs.contains("name"); }
    void saveDraft() {
        if (draft!=null) store.prefs.edit().putString("draft."+peer,draft.getText().toString())
                .putString("reply."+peer,replyId).putString("quote."+peer,replyQuote).apply();
    }
    public void onBackPressed() {
        if (locked) { moveTaskToBack(true); return; }
        if (overlay!=null) { dismiss(); return; }
        if (playback.viewer!=null) { playback.stop(); return; }
        if (screen==MEDIA || screen==PINS) open(CHAT);
        else if (screen==HOME || !configured() || screen==0) super.onBackPressed();
        else { shares.clear(); open(HOME); }
    }

    void closeList() {
        playback.stop();
        Session.composing("");
        Session.visiblePeer=null;
        if (list!=null) { list.setOnScrollListener(null); list.setAdapter(null); }
        if (data!=null) data.close();
        data=null;
        list=null;
        connection=null;
        down=null;
    }

    void route(int next) {
        handler.removeCallbacks(launch);
        if (locked) return;
        open(shares.isEmpty() ? next : PEOPLE);
        finishPick();
    }

    void open(int next) {
        if (locked) return;
        dismiss();
        saveDraft();
        draft=null;
        closeList();
        screen=configured() ? next : SETTINGS;
        if (screen!=SETTINGS) {
            profileDraft=null;
            profilePreview=null;
            removePhoto=null;
            editName=null;
        }
        chatPhoto=null;
        root=box(true);
        root.setBackgroundColor(PAPER);
        root.setFocusableInTouchMode(true);
        surface=new FrameLayout(this);
        surface.addView(root,-1,-1);
        setContentView(surface);
        root.requestFocus();
        ((InputMethodManager)getSystemService(INPUT_METHOD_SERVICE)).hideSoftInputFromWindow(root.getWindowToken(),0);
        if (screen==OPTIONS) { options(); return; }
        if (screen==SETTINGS) { setup(); return; }
        LinearLayout bar=box(false);
        pad(bar,12,9);
        View nav=new View(this) {
            final Paint paint=new Paint(Paint.ANTI_ALIAS_FLAG);
            protected void onDraw(Canvas canvas) {
                paint.setColor(ACCENT);
                paint.setStrokeWidth(dp(2));
                paint.setStrokeCap(Paint.Cap.ROUND);
                canvas.translate(getWidth()/2f,getHeight()/2f);
                canvas.drawLine(-dp(8),0,dp(8),0,paint);
                if (screen==HOME) {
                    canvas.drawLine(-dp(8),-dp(6),dp(8),-dp(6),paint);
                    canvas.drawLine(-dp(8),dp(6),dp(8),dp(6),paint);
                } else {
                    canvas.drawLine(-dp(8),0,-dp(1),-dp(7),paint);
                    canvas.drawLine(-dp(8),0,-dp(1),dp(7),paint);
                }
            }
        };
        nav.setBackground(shape(PALE,22));
        nav.setOnClickListener(v->{
            if (screen==HOME) menu(); else onBackPressed();
        });
        nav.setContentDescription(screen==HOME ? "menu" : "back");
        bar.addView(nav,dp(44),dp(44));
        gap(bar,10);
        if (screen==CHAT) {
            chatPhoto=new ImageView(this);
            chatPhoto.setOnClickListener(v->open(MEDIA));
            bar.addView(chatPhoto,dp(40),dp(40));
            gap(bar,6);
        }
        LinearLayout heading=box(true);
        TextView title=text(screen==HOME ? "conversations" : screen==PEOPLE ? (shares.isEmpty() ? "new chat" : "send to") :
                screen==PINS ? "pinned messages" :
                screen==MEDIA ? "attachments" : contact.toLowerCase(Locale.ROOT),6,getResources().getConfiguration().screenWidthDp < 370 ? 19 : 23,INK);
        title.setSingleLine();
        title.setEllipsize(TextUtils.TruncateAt.END);
        heading.addView(title);
        connection=text("",4,13,MUTED);
        heading.addView(connection);
        if (screen==CHAT) heading.setOnClickListener(v->open(MEDIA));
        stretch(bar,heading);
        if (screen==HOME) bar.addView(primary("new chat",v->open(PEOPLE)));
        if (screen==CHAT) bar.addView(button("pins",v->open(PINS)));
        root.addView(bar);
        line(root);
        list=new ListView(this) {
            final Paint edge=new Paint();
            float glow;
            boolean atTop;
            float lastY;
            @Override public boolean dispatchTouchEvent(MotionEvent event) {
                float y=event.getY();
                if (event.getActionMasked()==MotionEvent.ACTION_MOVE && Math.abs(y-lastY)>1 &&
                        !canScrollVertically(y>lastY ? -1 : 1)) {
                    atTop=y>lastY;
                    glow=1f;
                    invalidate();
                }
                lastY=y;
                return super.dispatchTouchEvent(event);
            }
            @Override protected boolean overScrollBy(int x,int y,int sx,int sy,int rx,int ry,
                                                     int mx,int my,boolean touch) {
                if (y!=0) {
                    atTop=y<0;
                    glow=1f;
                    invalidate();
                }
                return super.overScrollBy(x,y,sx,sy,rx,ry,mx,my,touch);
            }
            @Override protected void dispatchDraw(Canvas canvas) {
                super.dispatchDraw(canvas);
                if (glow<.03f) return;
                edge.setColor(dark ? ACCENT : ROSE);
                edge.setAlpha((int)(190*glow));
                float height=dp(5)*glow;
                float y=atTop ? 0 : getHeight()-height;
                canvas.drawRect(0,y,getWidth(),y+height,edge);
                glow*=.87f;
                postInvalidateDelayed(24);
            }
        };
        list.setVerticalScrollBarEnabled(false);
        list.setOverScrollMode(View.OVER_SCROLL_NEVER);
        list.setRecyclerListener(v->{
            if (v instanceof Bubble && ((Bubble)v).tile!=null) ((Bubble)v).tile.release();
        });
        list.setScrollingCacheEnabled(false);
        list.setDivider(null);
        list.setCacheColorHint(Color.TRANSPARENT);
        list.setSelector(android.R.color.transparent);
        list.setStackFromBottom(screen==CHAT);
        FrameLayout content=new FrameLayout(this);
        content.addView(list,-1,-1);
        root.addView(content,new LinearLayout.LayoutParams(-1,0,1));
        if (screen==CHAT) {
            down=primary("↓",v->latest());
            down.setTypeface(Typeface.DEFAULT);
            down.setTextSize(24);
            down.setContentDescription("most recent message");
            down.setVisibility(View.GONE);
            FrameLayout.LayoutParams lp=new FrameLayout.LayoutParams(dp(44),dp(44),Gravity.BOTTOM|Gravity.RIGHT);
            lp.setMargins(0,0,dp(10),dp(10));
            content.addView(down,lp);
            composer();
        }
        refresh();
    }

    void dismiss() {
        if (overlay!=null) {
            surface.removeView(overlay);
            overlay=null;
            visible();
        }
    }

    LinearLayout panel(String title,boolean drawer) {
        dismiss();
        ((InputMethodManager)getSystemService(INPUT_METHOD_SERVICE)).hideSoftInputFromWindow(root.getWindowToken(),0);
        Session.composing("");
        Session.visiblePeer=null;
        overlay=new FrameLayout(this);
        overlay.setBackgroundColor(0x84191617);
        overlay.setOnClickListener(v->dismiss());
        ScrollView scroll=new ScrollView(this);
        scroll.setVerticalScrollBarEnabled(false);
        scroll.setOverScrollMode(View.OVER_SCROLL_NEVER);
        scroll.setBackgroundColor(PAPER);
        scroll.setClickable(true);
        LinearLayout body=box(true);
        pad(body,20,18);
        if (drawer) {
            LinearLayout heading=box(false);
            stretch(heading,text(title,5,28,INK));
            heading.addView(brand(true));
            body.addView(heading,-1,-2);
        } else body.addView(text(title,6,22,INK));
        gap(body,12);
        scroll.addView(body,new FrameLayout.LayoutParams(-1,-2));
        int width=drawer ? Math.min(dp(310),getResources().getDisplayMetrics().widthPixels-dp(34)) : -1;
        overlay.addView(scroll,new FrameLayout.LayoutParams(width,drawer ? -1 : -2,drawer ? Gravity.LEFT : Gravity.BOTTOM));
        surface.addView(overlay,-1,-1);
        if (drawer) scroll.setTranslationX(-width); else scroll.setTranslationY(dp(100));
        scroll.animate().translationX(0).translationY(0).setDuration(180).start();
        return body;
    }

    void option(LinearLayout body,String title,Runnable action) {
        body.addView(button(title,v->{ dismiss(); action.run(); }),-1,-2);
        gap(body,7);
    }

    LinearLayout brand(boolean compact) {
        LinearLayout brand=box(true);
        brand.setGravity(Gravity.CENTER);
        brand.addView(text("from",3,compact ? 12 : 13,MUTED),-2,-2);
        LinearLayout row=box(false);
        ImageView leaf=new ImageView(this);
        leaf.setImageResource(R.drawable.leaf);
        int size=dp(compact ? 21 : 29);
        row.addView(leaf,size,size);
        gap(row,4);
        row.addView(text("mapl",6,compact ? 21 : 28,INK));
        brand.addView(row,-2,-2);
        return brand;
    }

    void menu() {
        LinearLayout body=panel("localtalk",true);
        option(body,"profile & network",()->open(SETTINGS));
        option(body,"app settings",()->open(OPTIONS));
        boolean paused=store.prefs.getBoolean("paused",false);
        option(body,paused ? "connect" : "go offline",()->{
            store.prefs.edit().putBoolean("paused",!paused).commit();
            Intent i=new Intent(this,Session.class);
            if (paused) startService(i); else stopService(i);
        });
    }

    CheckBox checkBox() {
        CheckBox box=new CheckBox(this) {
            final Paint pen=new Paint(Paint.ANTI_ALIAS_FLAG);
            @Override protected void onDraw(Canvas canvas) {
                super.onDraw(canvas);
                canvas.save();
                canvas.translate(dp(14),getHeight()/2f);
                pen.setStrokeWidth(dp(2));
                pen.setColor(isChecked() ? ACCENT : MUTED);
                pen.setStyle(isChecked() ? Paint.Style.FILL : Paint.Style.STROKE);
                canvas.drawRoundRect(new RectF(-dp(9),-dp(9),dp(9),dp(9)),dp(4),dp(4),pen);
                if (isChecked()) {
                    pen.setColor(CREAM);
                    pen.setStrokeCap(Paint.Cap.ROUND);
                    canvas.drawLine(-dp(5),0,-dp(1),dp(4),pen);
                    canvas.drawLine(-dp(1),dp(4),dp(5),-dp(4),pen);
                }
                canvas.restore();
            }
        };
        box.setBackgroundColor(Color.TRANSPARENT);
        box.setButtonDrawable(new android.graphics.drawable.ColorDrawable(Color.TRANSPARENT));
        box.setPadding(dp(32),0,0,0);
        box.setMinHeight(dp(40));
        return box;
    }

    void options() {
        ScrollView scroll=new ScrollView(this);
        scroll.setVerticalScrollBarEnabled(false);
        scroll.setOverScrollMode(View.OVER_SCROLL_NEVER);
        root.addView(scroll,-1,-1);
        LinearLayout form=box(true);
        scroll.addView(form);
        pad(form,20,16);
        form.addView(button("back",v->open(HOME)),-2,-2);
        gap(form,14);
        form.addView(text("app settings",6,26,INK));
        CheckBox theme=checkBox();
        theme.setTypeface(fonts[5]);
        theme.setTextColor(INK);
        theme.setText("dark mapl");
        theme.setChecked(dark);
        theme.setOnCheckedChangeListener((v,on)->{
            store.prefs.edit().putBoolean("dark",on).apply();
            palette(on);
            open(OPTIONS);
        });
        form.addView(theme);
        CheckBox alerts=checkBox();
        alerts.setTypeface(fonts[5]);
        alerts.setTextColor(INK);
        alerts.setText("message notifications");
        alerts.setChecked(store.prefs.getBoolean("alerts",true));
        alerts.setOnCheckedChangeListener((b,on)->{
            store.prefs.edit().putBoolean("alerts",on).apply();
            Alerts.update(store,false);
        });
        form.addView(alerts);
        gap(form,10);
        form.addView(text("attachment storage",6,22,INK));
        form.addView(text("originals use Android/data/org.mapl.localtalk/files/attachments on the SD card. other apps may read them. if the card is unavailable, new files use internal storage.",4,14,MUTED));
        gap(form,8);
        form.addView(button("clear cache",v->{
            LinearLayout info=panel("clear attachment cache?",false);
            info.addView(text("permanently delete sent and received files from this tablet’s localtalk folder on the SD card and internal storage. they won’t download again. chats, pending sends and copies in downloads stay.",4,15,MUTED));
            gap(info,10);
            option(info,"delete local files",()->cleanFiles((TextView)v,true));
            option(info,"cancel",()->{});
        }));
        gap(form,8);
        form.addView(button("move internal files to SD card",v->cleanFiles((TextView)v,false)));
        CheckBox save=checkBox();
        save.setText("save new files to downloads");
        save.setTypeface(fonts[5]);
        save.setTextColor(INK);
        save.setChecked(store.prefs.getBoolean("autoExport",false));
        save.setOnCheckedChangeListener((b,on)->store.prefs.edit().putBoolean("autoExport",on).apply());
        form.addView(save);
        form.addView(text("saves sent and received files in Download/localtalk. other apps can read these copies, even with app lock on. deleting a message leaves the copy in downloads.",4,14,MUTED));
        gap(form,12);
        form.addView(text("app lock",6,22,INK));
        form.addView(text("lock every time you leave localtalk, including when picking a file. use 4 to 6 digits.",4,15,MUTED));
        gap(form,12);
        EditText pin=digits("new pin"), repeat=digits("confirm pin");
        form.addView(pin);
        gap(form,8);
        form.addView(repeat);
        gap(form,10);
        boolean enabled=Pin.enabled(store.prefs);
        form.addView(primary(enabled ? "change pin" : "enable pin",v->{
            String value=pin.getText().toString();
            if (!value.matches("[0-9]{4,6}") || !value.equals(repeat.getText().toString())) {
                toast("enter the same 4 to 6 digits twice"); return;
            }
            checkPin(value,true);
        }));
        if (enabled) {
            gap(form,10);
            form.addView(button("disable pin",v->{
                if (verifying) return;
                store.prefs.edit().remove("pinHash").remove("pinSalt").commit();
                getWindow().clearFlags(WindowManager.LayoutParams.FLAG_SECURE);
                open(OPTIONS);
            }));
        }
    }

    EditText digits(String hint) {
        EditText input=field(hint,"",6);
        input.setInputType(InputType.TYPE_CLASS_NUMBER | InputType.TYPE_NUMBER_VARIATION_PASSWORD);
        input.setSaveEnabled(false);
        return input;
    }

    void lock() {
        handler.removeCallbacks(launch);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_SECURE);
        if (locked) { if (lockField!=null) lockField.setText(""); return; }
        locked=true;
        dismiss();
        closeList();
        draft=null;
        surface=null;
        root=box(true);
        root.setBackgroundColor(PAPER);
        pad(root,24,14);
        root.addView(text("unlock localtalk",6,25,INK));
        gap(root,12);
        EditText pin=lockField=digits("pin");
        root.addView(pin);
        gap(root,10);
        root.addView(primary("unlock",v->{
            String code=pin.getText().toString();
            pin.setText("");
            checkPin(code,false);
        }));
        ScrollView scroll=new ScrollView(this);
        scroll.setBackgroundColor(PAPER);
        scroll.setVerticalScrollBarEnabled(false);
        scroll.setOverScrollMode(View.OVER_SCROLL_NEVER);
        scroll.addView(root);
        setContentView(scroll);
    }

    void checkPin(String code,boolean save) {
        if (verifying) return;
        if (store.prefs.getLong("again",0)>System.currentTimeMillis()) {
            toast("try again in 30 seconds"); return;
        }
        if (!code.matches("[0-9]{4,6}")) { toast("enter 4 to 6 digits"); return; }
        verifying=true;
        final int attempt=epoch;
        new Thread(()->{
            boolean result=false;
            try { result=save ? Pin.save(store.prefs,code) : Pin.verify(store.prefs,code); }
            catch (Exception unavailable) { /* Stay locked if the provider is unavailable. */ }
            final boolean ok=result;
            runOnUiThread(()->{
                verifying=false;
                if (isFinishing() || isDestroyed()) return;
                if (save && ok) {
                    getWindow().addFlags(WindowManager.LayoutParams.FLAG_SECURE);
                    if (!resumed || attempt!=epoch) { lock(); return; }
                    toast("pin saved");
                    open(HOME);
                } else if (!ok) toast(save ? "could not save pin" : "incorrect pin");
                else if (resumed && attempt==epoch) {
                    lockField=null;
                    locked=false;
                    route(screen==0 ? HOME : screen);
                }
            });
        }).start();
    }

    int epoch;
    EditText lockField;
    // Avoid the JP5S framework selection popup, including double-tap and long-press.
    EditText field(String hint,String value,int limit) {
        EditText e=new EditText(this) {
            public boolean onTextContextMenuItem(int id) { return false; }
            public boolean performLongClick() { return true; }
            int anchor,handle;
            long lastTap;
            float x,y,prevX,prevY,dragX,dragY;
            final PointF left=new PointF(),right=new PointF();
            final Paint grip=new Paint(Paint.ANTI_ALIAS_FLAG);
            void locate(PointF point,int pos) {
                Layout layout=getLayout();
                int line=layout.getLineForOffset(pos);
                point.set(getTotalPaddingLeft()+layout.getPrimaryHorizontal(pos),
                    getTotalPaddingTop()+layout.getLineBottom(line));
            }
            @Override protected void onSelectionChanged(int start,int end) {
                super.onSelectionChanged(start,end);
                // Invalidate outside the text line too, including both handle tips.
                invalidate();
            }
            public void draw(Canvas canvas) {
                canvas.save();
                super.draw(canvas);
                canvas.restore();
                if (this!=draft || !hasFocus() || !hasSelection() || getLayout()==null) return;
                locate(left,getSelectionStart());
                locate(right,getSelectionEnd());
                grip.setColor(ACCENT);
                grip.setStrokeWidth(dp(2));
                for (PointF point:new PointF[]{left,right}) {
                    canvas.drawLine(point.x,point.y-dp(12),point.x,point.y+dp(4),grip);
                    canvas.drawCircle(point.x,point.y+dp(4),dp(6),grip);
                }
            }
            float distance(PointF point,float tx,float ty) {
                return (float)Math.hypot(tx+getScrollX()-point.x,ty+getScrollY()-point.y-dp(4));
            }
            boolean wordChar(char c) { return Character.isLetterOrDigit(c) || c=='\'' || c=='’' || c=='_'; }
            boolean dragging;
            final Runnable word=()->{
                if (this!=draft || !isFocused()) return;
                String value=getText().toString();
                int start=Math.min(anchor,value.length()),end=start;
                while (start>0 && wordChar(value.charAt(start-1))) start--;
                while (end<value.length() && wordChar(value.charAt(end))) end++;
                if (start==end) return;
                setSelection(start,end);
                dragging=true;
                anchor=start;
            };
            public boolean onTouchEvent(MotionEvent event) {
                int offset=Math.max(0,getOffsetForPosition(event.getX(),event.getY()));
                switch (event.getActionMasked()) {
                case MotionEvent.ACTION_DOWN:
                    requestFocus();
                    x=event.getX(); y=event.getY();
                    handle=0;
                    if (this==draft && hasSelection()) {
                        float dl=distance(left,x,y),dr=distance(right,x,y);
                        if (Math.min(dl,dr)<dp(15)) {
                            handle=dl<dr ? 1 : 2;
                            PointF pt=handle==1 ? left : right;
                            dragX=pt.x-getScrollX()-x;
                            dragY=pt.y-getScrollY()-y-getLineHeight()/2f;
                            anchor=handle==1 ? getSelectionEnd() : getSelectionStart();
                            dragging=true;
                            lastTap=0;
                            return true;
                        }
                    }
                    anchor=offset;
                    dragging=false;
                    if (this==draft && lastTap>0 && event.getEventTime()-lastTap<ViewConfiguration.getDoubleTapTimeout()
                            && Math.hypot(x-prevX,y-prevY)<dp(24)) {
                        lastTap=0;
                        word.run();
                        return true;
                    }
                    setSelection(anchor);
                    if (this==draft) postDelayed(word,ViewConfiguration.getLongPressTimeout());
                    break;
                case MotionEvent.ACTION_MOVE:
                    if (handle!=0 && anchor>=0 && anchor<=length() && (handle==1 ? anchor>0 : anchor<length())) {
                        int pos=Math.max(0,getOffsetForPosition(event.getX()+dragX,event.getY()+dragY));
                        if (handle==1) setSelection(Math.min(pos,anchor-1),anchor);
                        else setSelection(anchor,Math.max(anchor+1,pos));
                        return true;
                    }
                    if (this==draft && Math.hypot(event.getX()-x,event.getY()-y)>dp(6)) {
                        removeCallbacks(word);
                        dragging=true;
                        setSelection(Math.min(anchor,offset),Math.max(anchor,offset));
                    }
                    break;
                case MotionEvent.ACTION_UP:
                    removeCallbacks(word);
                    if (!dragging) {
                        setSelection(offset);
                        lastTap=event.getEventTime();
                        prevX=x; prevY=y;
                    } else lastTap=0;
                    handle=0;
                    ((InputMethodManager)getSystemService(INPUT_METHOD_SERVICE)).showSoftInput(this,0);
                    break;
                case MotionEvent.ACTION_CANCEL:
                    removeCallbacks(word);
                }
                return true;
            }
        };
        e.setVerticalScrollBarEnabled(false);
        e.setHorizontalScrollBarEnabled(false);
        e.setOverScrollMode(View.OVER_SCROLL_NEVER);
        e.setLongClickable(false);
        e.setHighlightColor(HIGHLIGHT);
        e.setCustomSelectionActionModeCallback(new ActionMode.Callback() {
            public boolean onCreateActionMode(ActionMode m,Menu menu) { return false; }
            public boolean onPrepareActionMode(ActionMode m,Menu menu) { return false; }
            public boolean onActionItemClicked(ActionMode m,MenuItem item) { return false; }
            public void onDestroyActionMode(ActionMode m) {}
        });
        e.setInputType(InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_FLAG_NO_SUGGESTIONS);
        e.setTypeface(fonts[4]);
        e.setTextSize(16);
        e.setTextColor(INK);
        e.setHintTextColor(MUTED);
        e.setBackground(shape(PALE,16));
        e.setMinHeight(dp(44));
        pad(e,12,6);
        e.setFilters(new InputFilter[]{new InputFilter.LengthFilter(limit)});
        e.setHint(hint);
        e.setText(value);
        e.setSelection(e.length());
        return e;
    }

    String gateway() {
        try {
            WifiManager wifi=(WifiManager)getApplicationContext().getSystemService(WIFI_SERVICE);
            int g=wifi.getDhcpInfo().gateway;
            if (g!=0) return (g&255)+"."+((g>>>8)&255)+"."+((g>>>16)&255)+"."+(g>>>24);
        } catch (Exception ignored) {}
        return "192.168.49.1";
    }
    String addresses() {
        String result="";
        try {
            for (NetworkInterface n : Collections.list(NetworkInterface.getNetworkInterfaces()))
                for (InetAddress a : Collections.list(n.getInetAddresses()))
                    if (a instanceof Inet4Address && a.isSiteLocalAddress()) result+="  "+a.getHostAddress();
        } catch (SocketException ignored) {}
        return result;
    }
    void cleanFiles(TextView button,boolean clear) {
        CharSequence label=button.getText();
        button.setEnabled(false);
        button.setText(clear ? "clearing…" : "moving…");
        new Thread(()->{
            String report=clear ? Storage.clear(store) : Storage.clearInternal(store);
            if (clear) playback.tracks.evictAll();
            Session.changed();
            runOnUiThread(()->{
                button.setEnabled(true);
                button.setText(label);
                toast(report);
            });
        }).start();
    }

    boolean displayPhoto(ImageView view,Bitmap bitmap) {
        view.setImageBitmap(bitmap);
        view.setVisibility(bitmap==null ? View.GONE : View.VISIBLE);
        return bitmap!=null;
    }

    void previewPhoto(byte[] bytes) {
        profileDraft=bytes;
        removePhoto.setVisibility(displayPhoto(profilePreview,Store.decodePhoto(bytes)) ? View.VISIBLE : View.GONE);
    }

    void cropPhoto(Uri uri) {
        int attempt=epoch;
        new Thread(()->{
            try {
                validate(uri);
                Bitmap source=PhotoCrop.load(getContentResolver(),uri);
                runOnUiThread(()->{
                    if (attempt!=epoch || screen!=SETTINGS || locked || isDestroyed()) return;
                    LinearLayout body=panel("crop photo",false);
                    PhotoCrop crop=new PhotoCrop(this,source);
                    int size=Math.min(dp(256),Math.min(getResources().getDisplayMetrics().widthPixels-dp(44),
                            Math.max(dp(124),getResources().getDisplayMetrics().heightPixels-dp(234))));
                    body.setGravity(Gravity.CENTER_HORIZONTAL);
                    body.addView(crop,size,size);
                    LinearLayout controls=box(false);
                    controls.setGravity(Gravity.CENTER);
                    controls.addView(button("−",v->crop.zoom(.8f)));
                    controls.addView(text("  drag to position  ",4,14,MUTED));
                    controls.addView(button("+",v->crop.zoom(1.25f)));
                    body.addView(controls);
                    option(body,"use photo",()->{
                        byte[] photo=crop.jpeg();
                        if (photo!=null) previewPhoto(photo);
                        else toast("could not save photo");
                    });
                    option(body,"cancel",()->{});
                });
            } catch (Exception | OutOfMemoryError failed) {
                runOnUiThread(()->toast("could not read photo"));
            }
        }).start();
    }

    void setup() {
        ScrollView scroll=new ScrollView(this);
        scroll.setVerticalScrollBarEnabled(false);
        scroll.setOverScrollMode(View.OVER_SCROLL_NEVER);
        root.addView(scroll,-1,-1);
        LinearLayout form=box(true);
        scroll.addView(form);
        pad(form,24,22);
        form.addView(text(configured() ? "profile & network" : "welcome to localtalk",6,27,INK));
        gap(form,18);
        form.addView(text("display name",5,15,MUTED));
        EditText name=field("your name",store.prefs.getString("name",""),32);
        form.addView(name,-1,-2);
        gap(form,12);
        CheckBox host=checkBox();
        host.setText("this tablet hosts mapl share");
        host.setTypeface(fonts[5]);
        host.setTextColor(INK);
        host.setChecked(store.prefs.getBoolean("host",false));
        form.addView(host);
        TextView info=text("host address  ·  use the mapl share gateway",4,14,MUTED);
        form.addView(info);
        EditText ip=field("192.168.49.1",store.prefs.getString("ip",gateway()),15);
        form.addView(ip,-1,-2);
        Runnable toggle=()->{
            ip.setVisibility(host.isChecked() ? View.GONE : View.VISIBLE);
            info.setText(host.isChecked() ? "this tablet’s local addresses"+addresses() : "host address  ·  use the mapl share gateway");
        };
        if (editName!=null) {
            name.setText(editName);
            ip.setText(editIp);
            host.setChecked(editHost);
            editName=null;
        }
        LinearLayout photos=box(false);
        profilePreview=new ImageView(this);
        photos.addView(profilePreview,dp(56),dp(56));
        gap(photos,6);
        photos.addView(button("choose photo",v->{
            try {
                editName=name.getText().toString();
                editIp=ip.getText().toString();
                editHost=host.isChecked();
                startActivityForResult(new Intent(Intent.ACTION_GET_CONTENT).setType("image/*")
                        .addCategory(Intent.CATEGORY_OPENABLE),2);
            } catch (ActivityNotFoundException unavailable) { toast("no file picker installed"); }
        }));
        gap(photos,6);
        removePhoto=button("remove",v->previewPhoto(new byte[0]));
        photos.addView(removePhoto);
        previewPhoto(profileDraft==null ? store.photo(store.self) : profileDraft);
        form.addView(photos,2);
        form.addView(text("everyone on the network can see your photo with a 0.5 or newer app and host.",4,13,MUTED),3);
        form.addView(new View(this),4,new LinearLayout.LayoutParams(1,dp(12)));
        toggle.run();
        host.setOnCheckedChangeListener((v,checked)->toggle.run());
        gap(form,16);
        form.addView(text("Use a trusted network. Messages and files are unencrypted. The host can read them and names are unverified.",4,14,MUTED));
        gap(form,18);
        form.addView(primary(configured() ? "save & connect" : "get started",v->{
            String who=name.getText().toString().trim(), address=ip.getText().toString().trim();
            if (who.isEmpty()) { toast("enter your name"); return; }
            if (!host.isChecked() && !privateAddress(address)) { toast("enter a private IPv4 address"); return; }
            boolean first=!configured();
            store.setPhoto(store.self,profileDraft);
            store.prefs.edit().putString("name",who).putString("ip",address)
                    .putBoolean("host",host.isChecked()).putBoolean("paused",false).commit();
            startService(new Intent(this,Session.class).putExtra("restart",true));
            open(first ? PEOPLE : HOME);
        }),-1,-2);
    }
    static boolean privateAddress(String ip) {
        if (!ip.matches("[0-9]{1,3}(\\.[0-9]{1,3}){3}")) return false;
        String[] parts=ip.split("\\.");
        for (String p:parts) if (Integer.parseInt(p)>255) return false;
        return ip.startsWith("10.") || ip.startsWith("192.168.") ||
            (ip.startsWith("172.") && Integer.parseInt(parts[1])>=16 && Integer.parseInt(parts[1])<=31);
    }
    void copy(String value) {
        try {
            ((android.content.ClipboardManager)getSystemService(CLIPBOARD_SERVICE))
                    .setPrimaryClip(ClipData.newPlainText("localtalk",value));
            toast("copied");
        } catch (RuntimeException e) { toast("clipboard unavailable"); }
    }

    void setReply(String id,String quote) {
        replyId=id;
        replyQuote=quote;
        replyText.setText(quote);
        replyBar.setVisibility(id.isEmpty() ? View.GONE : View.VISIBLE);
        saveDraft();
    }

    void reply(Item item) {
        playback.stop();
        if (screen!=CHAT) open(CHAT);
        String source=item.path.isEmpty() ? item.content() : item.label;
        source=source.replaceAll("\\s+"," ").trim();
        if (source.length()>100) source=source.substring(0,source.offsetByCodePoints(0,Math.min(96,source.codePointCount(0,source.length()))))+"…";
        String name=item.mine ? store.prefs.getString("name","me") : item.name;
        setReply(item.mid,name.replaceAll("\\s+"," ")+": "+source);
        draft.requestFocus();
        ((InputMethodManager)getSystemService(INPUT_METHOD_SERVICE)).showSoftInput(draft,0);
    }

    void jumpTo(String mid) {
        if (screen!=CHAT) open(CHAT);
        Cursor c=store.query("SELECT (SELECT count(*) FROM msg AS earlier WHERE earlier.peer=m.peer AND earlier.rowid<m.rowid) FROM msg AS m WHERE peer=? AND mid=?",peer,mid);
        try {
            if (c.moveToFirst()) list.setSelectionFromTop(c.getInt(0),dp(12));
            else toast("original message unavailable");
        } finally { c.close(); }
    }

    void composer() {
        replyBar=box(false);
        replyBar.setBackgroundColor(PALE);
        pad(replyBar,12,2);
        replyText=text("",5,14,ACCENT);
        replyText.setMaxLines(2);
        replyText.setEllipsize(TextUtils.TruncateAt.END);
        replyText.setOnClickListener(v->jumpTo(replyId));
        stretch(replyBar,replyText);
        replyBar.addView(button("cancel",v->setReply("","")));
        root.addView(replyBar,-1,-2);
        setReply(store.prefs.getString("reply."+peer,""),store.prefs.getString("quote."+peer,""));
        line(root);
        LinearLayout tools=box(false);
        pad(tools,8,2);
        tools.addView(button("copy",v->{
            int a=draft.getSelectionStart(),b=draft.getSelectionEnd();
            String body=draft.getText().toString();
            copy(a==b ? body : body.substring(Math.min(a,b),Math.max(a,b)));
        }));
        gap(tools,5);
        tools.addView(button("paste",v->{
            try {
                ClipData clip=((android.content.ClipboardManager)getSystemService(CLIPBOARD_SERVICE)).getPrimaryClip();
                CharSequence value=clip==null ? null : clip.getItemAt(0).getText();
                if (value==null) { toast("no text to paste"); return; }
                int a=draft.getSelectionStart(),b=draft.getSelectionEnd();
                draft.getText().replace(Math.min(a,b),Math.max(a,b),value.toString());
            } catch (RuntimeException unavailable) { toast("clipboard unavailable"); }
        }));
        for (String marker:new String[]{"**","*","__"}) {
            gap(tools,5);
            TextView b=button(marker.equals("**") ? "b" : marker.equals("*") ? "i" : "u",v->{
                int a=draft.getSelectionStart(),last=draft.getSelectionEnd();
                int start=Math.min(a,last), end=Math.max(a,last);
                if (draft.length()+2*marker.length()>4096) return;
                draft.getText().insert(end,marker);
                draft.getText().insert(start,marker);
                draft.requestFocus();
                draft.setSelection(start+marker.length(),end+marker.length());
                ((InputMethodManager)getSystemService(INPUT_METHOD_SERVICE)).showSoftInput(draft,0);
            });
            b.setText(format(marker+b.getText()+marker));
            tools.addView(b);
        }
        root.addView(tools);
        LinearLayout row=box(false);
        pad(row,8,6);
        TextView attach=button("+",v->choose());
        attach.setTextSize(23);
        attach.setContentDescription("attach");
        row.addView(attach);
        gap(row,6);
        draft=field("message",store.prefs.getString("draft."+peer,""),4096);
        draft.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_FLAG_MULTI_LINE |
                InputType.TYPE_TEXT_FLAG_AUTO_CORRECT);
        draft.setTypeface(fonts[4]);
        draft.addTextChangedListener(new TextWatcher() {
            public void beforeTextChanged(CharSequence s,int start,int count,int after) {}
            public void onTextChanged(CharSequence s,int start,int before,int count) {}
            public void afterTextChanged(Editable s) {
                if (draft!=null && s==draft.getText() && resumed && !locked && screen==CHAT)
                    Session.composing(s.length()==0 ? "" : peer);
            }
        });
        draft.setMaxLines(3);
        stretch(row,draft);
        gap(row,6);
        row.addView(primary("send",v->{
            String body=draft.getText().toString();
            if (body.trim().isEmpty()) return;
            try {
                String wire=replyId.isEmpty() ? body : "> "+replyQuote+"\n\n"+body;
                if (wire.length()>4096) { toast("shorten your reply by "+(wire.length()-4096)+" characters"); return; }
                store.send(peer,wire,replyId);
                draft.setText("");
                setReply("","");
                saveDraft();
                refresh();
                latest();
                // A reply collapses the quote bar while the keyboard may also resize the list.
                final ListView sentList=list;
                sentList.post(()->{ if (list==sentList) latest(); });
            } catch (RuntimeException e) { toast("could not save message"); }
        }));
        root.addView(row);
    }
    static CharSequence format(String body) {
        if (body.indexOf('*')<0 && body.indexOf("__")<0) return body;
        Matcher m=MARK.matcher(body);
        SpannableStringBuilder result=new SpannableStringBuilder();
        int offset=0;
        while (m.find()) {
            result.append(body.substring(offset,m.start()));
            int start=result.length();
            result.append(m.group(2));
            Object span=m.group(1).equals("__") ? new UnderlineSpan() :
                new StyleSpan(m.group(1).length()==3 ? Typeface.BOLD_ITALIC :
                        m.group(1).length()==2 ? Typeface.BOLD : Typeface.ITALIC);
            result.setSpan(span,start,result.length(),Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
            offset=m.end();
        }
        return result.append(body.substring(offset));
    }

    void choose() {
        LinearLayout body=panel("attach up to 32 MB",false);
        for (String type:new String[]{"image/*","video/*","*/*"}) {
            option(body,type.startsWith("image") ? "picture" : type.startsWith("video") ? "video" : "document",()->{
                picking=peer;
                try {
                    startActivityForResult(new Intent(Intent.ACTION_GET_CONTENT).setType(type)
                            .addCategory(Intent.CATEGORY_OPENABLE),1);
                } catch (ActivityNotFoundException e) { toast("no file picker installed"); }
            });
        }
    }

    @Override protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        setIntent(intent);
        String action=intent.getAction();
        if (Intent.ACTION_MAIN.equals(action)) return;
        readIntent(intent);
        screen=shares.isEmpty() ? HOME : PEOPLE;
        if (!locked) route(screen);
    }

    void readIntent(Intent intent) {
        shares.clear();
        try {
            if (Intent.ACTION_SEND.equals(intent.getAction())) {
                Uri one=intent.getParcelableExtra(Intent.EXTRA_STREAM);
                if (one!=null) shares.add(one);
            } else if (Intent.ACTION_SEND_MULTIPLE.equals(intent.getAction())) {
                ArrayList<Uri> many=intent.getParcelableArrayListExtra(Intent.EXTRA_STREAM);
                if (many!=null) shares.addAll(many);
            } else return;
            if (shares.isEmpty() && intent.getClipData()!=null) {
                ClipData clip=intent.getClipData();
                for (int i=0;i<clip.getItemCount();i++) shares.add(clip.getItemAt(i).getUri());
            }
            if (shares.isEmpty() || shares.size()>32) throw new IllegalArgumentException();
            for (Uri uri:shares) validate(uri);
        } catch (Exception bad) { shares.clear(); toast("select up to 32 accessible files"); }
    }

    void validate(Uri uri) throws java.io.IOException {
        if ("content".equals(uri.getScheme()) && !"org.mapl.localtalk.files".equals(uri.getAuthority())) return;
        if ("file".equals(uri.getScheme())) {
            String path=new java.io.File(uri.getPath()).getCanonicalPath();
            String storage=Environment.getExternalStorageDirectory().getCanonicalPath()+"/";
            if (path.startsWith(storage) || path.startsWith("/storage/") ||
                    path.startsWith("/mnt/sdcard/") || path.startsWith("/mnt/extsd/")) return;
        }
        throw new java.io.IOException("unsupported file source");
    }

    void confirm(Item person) {
        LinearLayout body=panel("send to "+person.name.toLowerCase(Locale.ROOT),false);
        for (Uri uri:shares) body.addView(text(uri.getLastPathSegment(),4,15,MUTED));
        gap(body,10);
        option(body,"send",()->{
            ArrayList<Uri> files=new ArrayList<Uri>(shares);
            shares.clear();
            peer=person.id;
            contact=person.name;
            open(CHAT);
            transfer(peer,files);
        });
        option(body,"cancel",()->{});
    }

    protected void onActivityResult(int request,int result,Intent data) {
        super.onActivityResult(request,result,data);
        if (request==2 && result==RESULT_OK && data!=null) {
            photoPick=data.getData();
            finishPick();
        }
        if (request==1 && result==RESULT_OK && data!=null) {
            picked=data.getData();
            finishPick();
        }
    }

    void finishPick() {
        if (resumed && !locked && photoPick!=null && screen==SETTINGS) {
            cropPhoto(photoPick);
            photoPick=null;
        }
        if (!resumed || locked || picked==null || picking.isEmpty()) return;
        transfer(picking,Collections.singletonList(picked));
        picked=null;
        picking="";
    }

    void transfer(String target,List<Uri> files) {
        toast("saving attachments");
        new Thread(()->{
            int failed=0;
            for (Uri uri:files) {
                try { validate(uri); store.attach(target,uri); }
                catch (Exception e) { failed++; }
            }
            final int errors=failed;
            Session.changed();
            runOnUiThread(()->{
                if (screen==CHAT && target.equals(peer)) latest();
                if (errors>0) toast("could not save "+errors+" · check storage and 32 MB limit");
            });
        }).start();
    }

    void saveFile(Item item,boolean install) {
        final int requestEpoch=epoch;
        new Thread(()->{
            try {
                File copy=Attachment.save(this,item.path,item.label,item.mime);
                runOnUiThread(()->{
                    if (!resumed || locked || requestEpoch!=epoch || isFinishing()) return;
                    toast("saved to Download/localtalk/"+copy.getName());
                    if (!install) return;
                    // Jelly Bean's package installer requires a readable file URI.
                    try {
                        startActivity(new Intent(Intent.ACTION_VIEW).setDataAndType(Uri.fromFile(copy),Attachment.APK));
                    } catch (RuntimeException unavailable) {
                        toast("package installer unavailable · file saved in downloads");
                    }
                });
            } catch (Exception failed) {
                runOnUiThread(()->toast("could not save · check storage space and permissions"));
            }
        }).start();
    }

    void viewFile(Item item) {
        File source;
        try { source=Storage.find(this,item.path); }
        catch (java.io.IOException missing) { toast("file unavailable · check the SD card"); return; }
        if (Playback.handles(item.mime)) {
            playback.open(item,source);
            return;
        }
        if (Attachment.APK.equals(item.mime)) {
            LinearLayout body=panel("open app package?",false);
            body.addView(text(item.label,5,16,INK));
            body.addView(text("only open apps from a trusted source. a copy will be saved to Download/localtalk.",4,15,MUTED));
            gap(body,12);
            option(body,"open with package installer",()->saveFile(item,true));
            option(body,"save only",()->saveFile(item,false));
            option(body,"cancel",()->{});
            return;
        }
        Uri uri=new Uri.Builder().scheme("content").authority("org.mapl.localtalk.files")
            .appendPath(item.path).appendQueryParameter("mime",item.mime)
            .appendQueryParameter("name",item.label.replace('/','_').replace('\\','_')).build();
        try {
            startActivity(new Intent(Intent.ACTION_VIEW).setDataAndType(uri,item.mime)
                    .addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION));
        } catch (RuntimeException e) { toast("no compatible viewer installed"); }
    }

    static class Item {
        String id,name,body,label,mime,path,mid;
        String ref="", quote="";
        String content() { return quote.isEmpty() ? body : body.substring(quote.length()+4); }
        boolean mine,latest,pinned;
        int state;
        long stamp;
        Item(Cursor c) {
            id=c.getString(0); name=c.getString(1);
            if (c.getColumnCount()==2) return;
            body=c.getString(2); label=c.getString(3); mime=label.isEmpty() ? "" : Attachment.type(label,c.getString(4));
            // The quote is plain text for older versions. Only text messages use this optional field.
            String tag=c.getString(4);
            int end=body.indexOf("\n\n");
            if (label.isEmpty() && tag.startsWith("reply/") && tag.length()==42 && body.startsWith("> ") && end>2) {
                ref=tag.substring(6);
                quote=body.substring(2,end);
            }
            path=c.getString(5); mid=c.getString(6); mine=c.getInt(7)!=0;
            state=c.getInt(8); stamp=c.getLong(9); latest=c.getInt(10)!=0; pinned=c.getInt(11)!=0;
        }
    }

    Cursor rows() {
        String fields="SELECT p.id,p.name,m.body,m.label,m.mime,m.path,m.mid,m.mine,m.state,m.stamp,";
        String join=",m.pinned FROM msg m JOIN people p ON p.id=m.peer ";
        if (screen==PEOPLE) {
            List<String> ids=new ArrayList<String>(Session.online.keySet());
            StringBuilder order=new StringBuilder("NULL");
            for (int i=0;i<ids.size();i++) order.append(",?");
            return store.query("SELECT id,name FROM people ORDER BY id IN ("+order+") DESC,name COLLATE NOCASE",
                    ids.toArray(new String[ids.size()]));
        }
        if (screen==HOME) {
            return store.query(fields+"EXISTS(SELECT 1 FROM msg u WHERE u.peer=m.peer AND u.mine=0 AND u.state=1)"+
                join+"WHERE m.rowid IN (SELECT max(rowid) FROM msg GROUP BY peer) ORDER BY m.rowid DESC");
        }
        String filter=screen==MEDIA ? " AND m.path<>''" : screen==PINS ? " AND m.pinned=1" : "";
        return store.query(fields+"m.rowid=(SELECT max(rowid) FROM msg WHERE peer=? AND mine=1)"+
                join+"WHERE m.peer=?"+filter+" ORDER BY m.rowid "+(screen==CHAT ? "ASC" : "DESC"),peer,peer);
    }

    boolean atBottom() {
        if (list==null || list.getChildCount()==0) return true;
        return list.getLastVisiblePosition()==list.getCount()-1 &&
            list.getChildAt(list.getChildCount()-1).getBottom()<=list.getHeight()+1;
    }

    void latest() {
        if (down==null) return;
        list.setSelection(list.getCount()-1);
        down.setVisibility(View.GONE);
    }

    void visible() {
        if (down==null || data==null) return;
        boolean bottom=atBottom();
        down.setVisibility(bottom ? View.GONE : View.VISIBLE);
        boolean focused=resumed && hasWindowFocus() && overlay==null && playback.viewer==null;
        Session.visiblePeer=focused && bottom ? peer : null;
        if (!focused || data.getCount()==0) return;
        boolean changed=false;
        for (int i=0;i<list.getChildCount();i++) {
            Object tag=list.getChildAt(i).getTag();
            if (!(tag instanceof Item)) continue;
            Item item=(Item)tag;
            if (!item.mine && item.state==1) {
                store.db.execSQL("UPDATE msg SET state=2 WHERE peer=? AND mid=? AND mine=0 AND state=1",
                        new Object[]{item.id,item.mid});
                item.state=2;
                changed=true;
            }
        }
        if (changed) Alerts.update(store,false);
    }

    void refresh() {
        if (!resumed || locked || list==null) return;
        if (chatPhoto!=null) displayPhoto(chatPhoto,store.thumbnail(peer));
        connection.setText(screen==CHAT ? (Session.typing.contains(peer) ? "typing…" : Session.online.containsKey(peer) ? "active" : "offline")+"  ·  view attachments" :
            (screen==MEDIA || screen==PINS) ? contact : Session.status);
        int first=list.getFirstVisiblePosition(), top=list.getChildCount()>0 ? list.getChildAt(0).getTop() : 0;
        boolean bottom=screen==CHAT && atBottom();
        list.setOnScrollListener(null);
        Cursor old=data;
        data=rows();
        if (old!=null) old.close();
        // CursorWindow bounds history storage independently of conversation length.
        if (list.getAdapter()!=null) {
            ((BaseAdapter)list.getAdapter()).notifyDataSetChanged();
        } else list.setAdapter(new BaseAdapter() {
            public int getCount() { return Math.max(1,data.getCount()); }
            public Object getItem(int i) {
                if (data.moveToPosition(i)) return new Item(data);
                return null;
            }
            public long getItemId(int i) { return i; }
            public View getView(int i,View recycled,ViewGroup parent) {
                Item item=(Item)getItem(i);
                if (item==null) return empty();
                View view;
                if (screen==CHAT || screen==PINS) {
                    Bubble bubble=recycled instanceof Bubble ? (Bubble)recycled : new Bubble();
                    bubble.bind(item);
                    view=bubble;
                } else view=entry(item);
                view.setTag(item);
                return view;
            }
        });
        if (bottom) latest();
        else if (first<data.getCount()) list.setSelectionFromTop(first,top);
        if (screen==CHAT) {
            list.setOnScrollListener(new AbsListView.OnScrollListener() {
                public void onScrollStateChanged(AbsListView v,int state) { visible(); }
                public void onScroll(AbsListView v,int start,int count,int total) { visible(); }
            });
        }
    }

    public void onWindowFocusChanged(boolean focus) {
        super.onWindowFocusChanged(focus);
        visible();
    }

    View empty() {
        LinearLayout wrap=box(true);
        wrap.setGravity(Gravity.CENTER);
        pad(wrap,16,22);
        String label=screen==HOME ? "start your first chat" : screen==PEOPLE ? "waiting for people" :
                screen==PINS ? "no pinned messages" : screen==MEDIA ? "no attachments yet" : "say hello";
        wrap.addView(text(label,6,22,INK),-2,-2);
        gap(wrap,10);
        if (screen==HOME) wrap.addView(text("tap new chat to find people nearby",4,15,MUTED),-2,-2);
        if (screen==PEOPLE) wrap.addView(button("profile & network",v->open(SETTINGS)));
        return wrap;
    }

    void actions(Item item) {
        LinearLayout body=panel("message",false);
        TextView preview=text(item.path.isEmpty() ? item.body : item.label,4,15,MUTED);
        preview.setMaxLines(2);
        body.addView(preview);
        gap(body,10);
        option(body,"reply",()->reply(item));
        if (!item.path.isEmpty()) option(body,"save to downloads",()->saveFile(item,false));
        option(body,"copy",()->copy(item.path.isEmpty() ? item.body : item.label));
        option(body,item.pinned ? "unpin" : "pin",()->{
            item.pinned=!item.pinned;
            store.db.execSQL("UPDATE msg SET pinned=? WHERE peer=? AND mid=? AND mine=?",
                    new Object[]{item.pinned?1:0,item.id,item.mid,item.mine?1:0});
            refresh();
        });
        option(body,"delete",()->{
            LinearLayout confirm=panel("delete on this tablet?",false);
            confirm.addView(text(item.mine && item.state==0 ?
                    "this will also remove the pending send from your queue." :
                    "the other person’s copy will stay on their tablet.",4,16,MUTED));
            gap(confirm,12);
            option(confirm,"delete for me",()->{
                playback.stop();
                store.remove(item.id,item.mid,item.mine,item.path);
                refresh();
            });
            option(confirm,"cancel",()->{});
        });
    }

    String time(Item item) {
        return android.text.format.DateUtils.formatDateTime(this,item.stamp,
            android.text.format.DateUtils.FORMAT_SHOW_TIME|android.text.format.DateUtils.FORMAT_SHOW_DATE);
    }

    View entry(Item item) {
        LinearLayout row=box(false);
        pad(row,16,13);
        boolean active=Session.online.containsKey(item.id);
        String title=screen==MEDIA ? item.label : item.name;
        String initial=title.isEmpty() ? "?" : title.substring(0,title.offsetByCodePoints(0,1));
        TextView icon=text(screen==MEDIA ? kind(item) : initial,6,screen==MEDIA ? 13 : 21,INK);
        icon.setGravity(Gravity.CENTER);
        icon.setBackground(shape(active ? ROSE : PALE,22));
        ImageView avatar=new ImageView(this);
        boolean hasPhoto=screen!=MEDIA && displayPhoto(avatar,store.thumbnail(item.id));
        row.addView(hasPhoto ? avatar : icon,dp(44),dp(44));
        gap(row,12);
        LinearLayout details=box(true);
        TextView name=text(title,5,18,INK);
        name.setSingleLine();
        name.setEllipsize(TextUtils.TruncateAt.END);
        details.addView(name);
        String sub=screen==MEDIA ? (item.mine ? "you" : contact)+"  ·  "+time(item) :
                screen==PEOPLE ? (active ? "active" : "offline")+"  ·  "+item.id.substring(0,6) :
                (item.mine ? "you · " : "")+(item.label.isEmpty() ? item.body : item.label);
        TextView preview=text(sub,4,14,MUTED);
        preview.setSingleLine();
        preview.setEllipsize(TextUtils.TruncateAt.END);
        details.addView(preview);
        stretch(row,details);
        if (screen==HOME && item.latest) row.addView(text("new",5,14,ACCENT));
        row.setOnClickListener(v->{
            if (screen==MEDIA) viewFile(item);
            else if (!shares.isEmpty()) confirm(item);
            else { peer=item.id; contact=item.name; open(CHAT); }
        });
        if (screen==MEDIA) row.setOnLongClickListener(v->{ actions(item); return true; });
        return row;
    }
    String kind(Item item) {
        return item.mime.startsWith("image/") ? "photo" : item.mime.startsWith("video/") ? "video" : "file";
    }
    final class Bubble extends LinearLayout {
        final TextView message, pinned, state;
        final GradientDrawable background=shape(ROSE,18);
        Item item;
        Playback.Tile tile;
        TextView quote;

        Bubble() {
            super(Main.this);
            setOrientation(VERTICAL);
            pad(this,14,4);
            pinned=text("pinned",5,12,ACCENT);
            message=text("",4,17,INK);
            message.setBackground(background);
            pad(message,14,9);
            message.setOnClickListener(v->{
                if (item.path.isEmpty()) copy(item.body); else viewFile(item);
            });
            message.setOnLongClickListener(v->{ actions(item); return true; });
            state=text("",3,13,MUTED);
            pad(state,6,2);
            addView(pinned,-2,-2);
            addView(message,-2,-2);
            addView(state,-2,-2);
        }

        void preview(Item row) {
            if (Playback.handles(row.mime)) {
                if (tile==null) {
                    tile=playback.new Tile();
                    addView(tile,indexOfChild(message),new LinearLayout.LayoutParams(-2,-2));
                }
                tile.setVisibility(VISIBLE);
                tile.bind(row);
                message.setVisibility(GONE);
            } else {
                if (tile!=null) { tile.release(); tile.setVisibility(GONE); }
                message.setVisibility(VISIBLE);
            }
        }

        void bind(Item row) {
            item=row;
            preview(row);
            if (!row.quote.isEmpty()) {
                if (quote==null) {
                    quote=text("",5,14,ACCENT);
                    quote.setBackground(shape(PALE,10));
                    pad(quote,12,7);
                    quote.setMaxLines(2);
                    quote.setEllipsize(TextUtils.TruncateAt.END);
                    quote.setOnClickListener(v->jumpTo(item.ref));
                    quote.setOnLongClickListener(v->{actions(item);return true;});
                    addView(quote,1,new LinearLayout.LayoutParams(-2,-2));
                }
                quote.setMaxWidth(Math.max(dp(180),list.getWidth()*4/5));
                quote.setText(row.quote);
                quote.setVisibility(VISIBLE);
            } else if (quote!=null) quote.setVisibility(GONE);
            setGravity(row.mine ? Gravity.RIGHT : Gravity.LEFT);
            boolean file=!row.path.isEmpty();
            message.setMaxWidth(Math.max(dp(180),list.getWidth()*4/5));
            message.setText(file ? kind(row)+"  ·  "+row.label : format(row.content()));
            message.setTextColor(row.mine ? CREAM : INK);
            background.setColor(row.mine ? CLAY : ROSE);
            message.setContentDescription(file ? "open "+row.label : null);
            pinned.setVisibility(row.pinned ? VISIBLE : GONE);
            boolean show=screen==CHAT && row.mine && row.latest;
            state.setVisibility(show ? VISIBLE : GONE);
            if (show) state.setText(row.state==0 ? "pending" : row.state==1 ? "delivered" : "seen");
        }
    }
}

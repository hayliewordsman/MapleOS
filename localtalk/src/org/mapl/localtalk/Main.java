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
    static final int PAPER=0xfffffaf4, INK=0xff30201c, MUTED=0xff644f48,
        ROSE=0xffe49b82, CLAY=0xffa76756, CREAM=0xfff5eae0, PALE=0xfff0e5db, ACCENT=0xff762e1e;
    static final int HOME=1, PEOPLE=2, CHAT=3, MEDIA=4, SETTINGS=5, OPTIONS=6, PINS=7;
    static final Pattern MARK=Pattern.compile("(\\*\\*\\*|\\*\\*|__|\\*)(.+?)\\1",Pattern.DOTALL);
    FrameLayout surface, overlay;
    Cursor data;
    TextView down;
    boolean locked, verifying;
    final ArrayList<Uri> shares=new ArrayList<Uri>();
    Uri picked;
    final Runnable launch=()->route(HOME);
    final Typeface[] fonts=new Typeface[7];
    Store store;
    LinearLayout root;
    ListView list;
    TextView connection;
    EditText draft;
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
    void toast(String msg) { Toast.makeText(this,msg,Toast.LENGTH_SHORT).show(); }

    protected void onCreate(Bundle state) {
        super.onCreate(state);
        // Keep software surface buffers small on low-memory Jelly Bean tablets.
        getWindow().setFormat(PixelFormat.RGB_565);
        store=Store.get(this);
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
        LinearLayout brand=box(true);
        brand.setGravity(Gravity.CENTER);
        brand.addView(text("from",4,13,MUTED));
        LinearLayout row=box(false);
        ImageView leaf=new ImageView(this);
        leaf.setImageResource(R.drawable.leaf);
        row.addView(leaf,dp(29),dp(29));
        gap(row,5);
        row.addView(text("mapl",6,28,INK));
        brand.addView(row);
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
        epoch++;
        resumed=false;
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
        if (draft!=null) store.prefs.edit().putString("draft."+peer,draft.getText().toString()).apply();
    }
    public void onBackPressed() {
        if (locked) { moveTaskToBack(true); return; }
        if (overlay!=null) { dismiss(); return; }
        if (screen==MEDIA || screen==PINS) open(CHAT);
        else if (screen==HOME || !configured() || screen==0) super.onBackPressed();
        else { shares.clear(); open(HOME); }
    }

    void closeList() {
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
                edge.setColor(ROSE);
                edge.setAlpha((int)(190*glow));
                float height=dp(5)*glow;
                float y=atTop ? 0 : getHeight()-height;
                canvas.drawRect(0,y,getWidth(),y+height,edge);
                glow*=.87f;
                postInvalidateDelayed(24);
            }
        };
        list.setOverScrollMode(View.OVER_SCROLL_NEVER);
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
        overlay.setBackgroundColor(0x74000000);
        overlay.setOnClickListener(v->dismiss());
        ScrollView scroll=new ScrollView(this);
        scroll.setOverScrollMode(View.OVER_SCROLL_NEVER);
        scroll.setBackgroundColor(PAPER);
        scroll.setClickable(true);
        LinearLayout body=box(true);
        pad(body,20,18);
        body.addView(text(title,6,22,INK));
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

    void options() {
        ScrollView scroll=new ScrollView(this);
        scroll.setOverScrollMode(View.OVER_SCROLL_NEVER);
        root.addView(scroll,-1,-1);
        LinearLayout form=box(true);
        scroll.addView(form);
        pad(form,20,16);
        form.addView(button("back",v->open(HOME)),-2,-2);
        gap(form,14);
        form.addView(text("app settings",6,26,INK));
        CheckBox alerts=new CheckBox(this);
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
            LinearLayout info=panel("clear internal cache?",false);
            info.addView(text("move internal attachments to the SD card. each file is verified before the internal copy is removed. chats and downloads are kept. files on the card are outside the app lock.",4,15,MUTED));
            gap(info,10);
            option(info,"move files & clear cache",()->{
                v.setEnabled(false);
                ((TextView)v).setText("moving files…");
                new Thread(()->{
                    String report=Storage.clearInternal(store);
                    runOnUiThread(()->{
                        v.setEnabled(true);
                        ((TextView)v).setText("clear cache");
                        toast(report);
                    });
                }).start();
            });
            option(info,"cancel",()->{});
        }));
        CheckBox save=new CheckBox(this);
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
            int anchor;
            float x,y;
            boolean dragging;
            final Runnable word=()->{
                if (this!=draft || !isFocused()) return;
                String value=getText().toString();
                int start=Math.min(anchor,value.length()),end=start;
                while (start>0 && !Character.isWhitespace(value.charAt(start-1))) start--;
                while (end<value.length() && !Character.isWhitespace(value.charAt(end))) end++;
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
                    anchor=offset;
                    dragging=false;
                    setSelection(anchor);
                    if (this==draft) postDelayed(word,ViewConfiguration.getLongPressTimeout());
                    break;
                case MotionEvent.ACTION_MOVE:
                    if (this==draft && Math.hypot(event.getX()-x,event.getY()-y)>dp(6)) {
                        removeCallbacks(word);
                        dragging=true;
                        setSelection(Math.min(anchor,offset),Math.max(anchor,offset));
                    }
                    break;
                case MotionEvent.ACTION_UP:
                    removeCallbacks(word);
                    if (!dragging) setSelection(offset);
                    ((InputMethodManager)getSystemService(INPUT_METHOD_SERVICE)).showSoftInput(this,0);
                    break;
                case MotionEvent.ACTION_CANCEL:
                    removeCallbacks(word);
                }
                return true;
            }
        };
        e.setOverScrollMode(View.OVER_SCROLL_NEVER);
        e.setLongClickable(false);
        e.setHighlightColor(ROSE);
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
    void setup() {
        ScrollView scroll=new ScrollView(this);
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
        CheckBox host=new CheckBox(this);
        host.setText("this tablet hosts NetShare+");
        host.setTypeface(fonts[5]);
        host.setTextColor(INK);
        host.setChecked(store.prefs.getBoolean("host",false));
        form.addView(host);
        TextView info=text("host address  ·  use the NetShare+ gateway",4,14,MUTED);
        form.addView(info);
        EditText ip=field("192.168.49.1",store.prefs.getString("ip",gateway()),15);
        form.addView(ip,-1,-2);
        Runnable toggle=()->{
            ip.setVisibility(host.isChecked() ? View.GONE : View.VISIBLE);
            info.setText(host.isChecked() ? "this tablet’s local addresses"+addresses() : "host address  ·  use the NetShare+ gateway");
        };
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

    void composer() {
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
                store.send(peer,body);
                draft.setText("");
                saveDraft();
                refresh();
                latest();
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
        if (request==1 && result==RESULT_OK && data!=null) {
            picked=data.getData();
            finishPick();
        }
    }

    void finishPick() {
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
        try { Storage.find(this,item.path); }
        catch (java.io.IOException missing) { toast("file unavailable · check the SD card"); return; }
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
        boolean mine,latest,pinned;
        int state;
        long stamp;
        Item(Cursor c) {
            id=c.getString(0); name=c.getString(1);
            if (c.getColumnCount()==2) return;
            body=c.getString(2); label=c.getString(3); mime=label.isEmpty() ? "" : Attachment.type(label,c.getString(4));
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
        boolean focused=resumed && hasWindowFocus() && overlay==null;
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
        if (!item.path.isEmpty()) option(body,"save to downloads",()->saveFile(item,false));
        option(body,"copy",()->copy(item.path.isEmpty() ? item.body : item.label));
        option(body,item.pinned ? "unpin" : "pin",()->{
            store.db.execSQL("UPDATE msg SET pinned=? WHERE peer=? AND mid=? AND mine=?",
                    new Object[]{item.pinned?0:1,item.id,item.mid,item.mine?1:0});
            refresh();
        });
        option(body,"delete",()->{
            LinearLayout confirm=panel("delete on this tablet?",false);
            confirm.addView(text(item.mine && item.state==0 ?
                    "this will also remove the pending send from your queue." :
                    "the other person’s copy will stay on their tablet.",4,16,MUTED));
            gap(confirm,12);
            option(confirm,"delete for me",()->{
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
        row.addView(icon,dp(44),dp(44));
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
        ImageView photo;
        volatile String previewPath="";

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
            String next=row.mime.startsWith("image/") && !row.path.isEmpty() ? row.path : "";
            if (previewPath.equals(next)) return;
            previewPath=next;
            if (photo!=null) {
                photo.setImageDrawable(null);
                photo.setVisibility(GONE);
            }
            if (next.isEmpty()) return;
            if (photo==null) {
                photo=new ImageView(Main.this);
                photo.setBackground(shape(PALE,14));
                photo.setScaleType(ImageView.ScaleType.FIT_CENTER);
                photo.setOnClickListener(v->viewFile(item));
                photo.setOnLongClickListener(v->{ actions(item); return true; });
                addView(photo,1, new LinearLayout.LayoutParams(dp(184),dp(136)));
            }
            photo.setVisibility(VISIBLE);
            photo.setContentDescription(row.label);
            Attachment.previews.execute(()->{
                if (!next.equals(previewPath)) return;
                Bitmap bitmap=null;
                try { bitmap=Attachment.preview(getApplicationContext(),next); }
                catch (java.io.IOException | RuntimeException | OutOfMemoryError ignored) { /* Keep the file card. */ }
                final Bitmap result=bitmap;
                handler.post(()->{
                    if (!next.equals(previewPath) || isDestroyed()) return;
                    if (result==null) photo.setVisibility(GONE);
                    else photo.setImageBitmap(result);
                });
            });
        }

        void bind(Item row) {
            item=row;
            preview(row);
            setGravity(row.mine ? Gravity.RIGHT : Gravity.LEFT);
            boolean file=!row.path.isEmpty();
            message.setMaxWidth(Math.max(dp(180),list.getWidth()*4/5));
            message.setText(file ? kind(row)+"  ·  "+row.label : format(row.body));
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

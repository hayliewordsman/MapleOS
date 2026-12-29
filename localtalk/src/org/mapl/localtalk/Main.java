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

public class Main extends Activity {
    static final int PAPER=0xfffffaf4, INK=0xff30201c, MUTED=0xff644f48,
        ROSE=0xffe49b82, CLAY=0xffa76756, CREAM=0xfff5eae0, PALE=0xfff0e5db, ACCENT=0xff762e1e;
    static final int HOME=1, PEOPLE=2, CHAT=3, MEDIA=4, SETTINGS=5, PAGE=40;
    static final Pattern MARK=Pattern.compile("(\\*\\*|__|\\*)(.+?)\\1",Pattern.DOTALL);
    static String clipboard="";
    final Typeface[] fonts=new Typeface[7];
    Store store;
    LinearLayout root;
    ListView list;
    TextView connection;
    EditText draft;
    int screen, page;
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
        store=Store.get(this);
        for (int i=3;i<=6;i++) fonts[i]=Typeface.createFromAsset(getAssets(),i+"00.ttf");
        if (state!=null) {
            peer=state.getString("peer","");
            contact=state.getString("contact","");
            picking=state.getString("picking","");
            open(state.getInt("screen",HOME));
            return;
        }
        FrameLayout splash=new FrameLayout(this);
        splash.setBackgroundColor(PAPER);
        splash.addView(text("localtalk for inmates",5,27,INK),new FrameLayout.LayoutParams(-2,-2,Gravity.CENTER));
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
        setContentView(splash);
        handler.postDelayed(new Runnable(){ public void run(){ open(HOME); } },1050);
    }
    protected void onSaveInstanceState(Bundle b) {
        saveDraft();
        b.putInt("screen",screen==0 ? HOME : screen);
        b.putString("peer",peer);
        b.putString("contact",contact);
        b.putString("picking",picking);
        super.onSaveInstanceState(b);
    }
    protected void onResume() {
        super.onResume();
        resumed=true;
        Session.refresh=update;
        if (configured() && !store.prefs.getBoolean("paused",false)) startService(new Intent(this,Session.class));
        refresh();
    }
    protected void onPause() {
        resumed=false;
        Session.refresh=null;
        saveDraft();
        super.onPause();
    }
    protected void onDestroy() {
        handler.removeCallbacksAndMessages(null);
        super.onDestroy();
    }
    boolean configured() { return store.prefs.contains("name"); }
    void saveDraft() {
        if (draft!=null) store.prefs.edit().putString("draft."+peer,draft.getText().toString()).apply();
    }
    public void onBackPressed() {
        if (screen==MEDIA) open(CHAT);
        else if (screen==HOME || !configured() || screen==0) super.onBackPressed();
        else open(HOME);
    }

    void open(int next) {
        saveDraft();
        draft=null;
        page=0;
        list=null;
        connection=null;
        screen=configured() ? next : SETTINGS;
        root=box(true);
        root.setBackgroundColor(PAPER);
        root.setFocusableInTouchMode(true);
        setContentView(root);
        root.requestFocus();
        ((InputMethodManager)getSystemService(INPUT_METHOD_SERVICE)).hideSoftInputFromWindow(root.getWindowToken(),0);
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
        TextView title=text(screen==HOME ? "conversations" : screen==PEOPLE ? "new chat" :
                screen==MEDIA ? "attachments" : contact.toLowerCase(Locale.ROOT),6,getResources().getConfiguration().screenWidthDp < 370 ? 19 : 23,INK);
        title.setSingleLine();
        title.setEllipsize(TextUtils.TruncateAt.END);
        heading.addView(title);
        connection=text("",4,13,MUTED);
        heading.addView(connection);
        if (screen==CHAT) heading.setOnClickListener(v->open(MEDIA));
        stretch(bar,heading);
        if (screen==HOME) bar.addView(primary("new chat",v->open(PEOPLE)));
        root.addView(bar);
        line(root);
        list=new ListView(this);
        list.setDivider(null);
        list.setCacheColorHint(Color.TRANSPARENT);
        list.setSelector(android.R.color.transparent);
        list.setStackFromBottom(screen==CHAT);
        root.addView(list,new LinearLayout.LayoutParams(-1,0,1));
        if (screen==CHAT) composer();
        refresh();
    }

    void menu() {
        Dialog d=new Dialog(this);
        d.requestWindowFeature(Window.FEATURE_NO_TITLE);
        LinearLayout body=box(true);
        body.setBackgroundColor(PAPER);
        pad(body,20,20);
        body.addView(text("localtalk for inmates",6,23,INK));
        gap(body,14);
        body.addView(button("profile & network",v->{ d.dismiss(); open(SETTINGS); }),-1,-2);
        gap(body,8);
        boolean paused=store.prefs.getBoolean("paused",false);
        body.addView(button(paused ? "connect" : "go offline",v->{
            d.dismiss();
            store.prefs.edit().putBoolean("paused",!paused).commit();
            Intent i=new Intent(this,Session.class);
            if (paused) startService(i); else stopService(i);
        }),-1,-2);
        d.setContentView(body);
        d.show();
    }

    // Avoid the JP5S framework selection popup, including double-tap and long-press.
    EditText field(String hint,String value,int limit) {
        EditText e=new EditText(this) {
            public boolean onTextContextMenuItem(int id) { return false; }
            public boolean performLongClick() { return true; }
            public boolean onTouchEvent(MotionEvent event) {
                if (event.getAction()==MotionEvent.ACTION_UP) {
                    requestFocus();
                    int offset=getOffsetForPosition(event.getX(),event.getY());
                    if (offset>=0) setSelection(offset);
                    ((InputMethodManager)getSystemService(INPUT_METHOD_SERVICE)).showSoftInput(this,0);
                }
                return true;
            }
        };
        e.setLongClickable(false);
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
        clipboard=value;
        toast("copied in localtalk");
    }
    void composer() {
        line(root);
        LinearLayout tools=box(false);
        pad(tools,8,2);
        tools.addView(button("copy",v->copy(draft.getText().toString())));
        gap(tools,5);
        tools.addView(button("paste",v->{
            if (clipboard.isEmpty()) toast("copy a message or draft first");
            else draft.getText().insert(Math.max(0,draft.getSelectionStart()),clipboard);
        }));
        for (String marker:new String[]{"**","*","__"}) {
            gap(tools,5);
            TextView b=button(marker.equals("**") ? "b" : marker.equals("*") ? "i" : "u",v->{
                int pos=Math.max(0,draft.getSelectionStart());
                if (draft.length()+2*marker.length()>4096) return;
                draft.getText().insert(pos,marker+marker);
                draft.requestFocus();
                draft.setSelection(pos+marker.length());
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
        draft.setSingleLine(false);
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
                page=0;
                refresh();
                list.setSelection(list.getCount()-1);
            } catch (RuntimeException e) { toast("could not save message"); }
        }));
        root.addView(row);
    }
    static CharSequence format(String body) {
        Matcher m=MARK.matcher(body);
        SpannableStringBuilder result=new SpannableStringBuilder();
        int offset=0;
        while (m.find()) {
            result.append(body.substring(offset,m.start()));
            int start=result.length();
            result.append(m.group(2));
            Object span=m.group(1).equals("__") ? new UnderlineSpan() :
                new StyleSpan(m.group(1).length()==2 ? Typeface.BOLD : Typeface.ITALIC);
            result.setSpan(span,start,result.length(),Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
            offset=m.end();
        }
        return result.append(body.substring(offset));
    }

    void choose() {
        Dialog d=new Dialog(this);
        d.requestWindowFeature(Window.FEATURE_NO_TITLE);
        LinearLayout body=box(true);
        pad(body,18,18);
        body.setBackgroundColor(PAPER);
        body.addView(text("attach up to 32 MB",6,22,INK));
        for (String type:new String[]{"image/*","video/*","*/*"}) {
            gap(body,8);
            body.addView(button(type.startsWith("image") ? "picture" : type.startsWith("video") ? "video" : "document",v->{
                d.dismiss();
                picking=peer;
                try {
                    startActivityForResult(new Intent(Intent.ACTION_GET_CONTENT).setType(type)
                            .addCategory(Intent.CATEGORY_OPENABLE),1);
                } catch (ActivityNotFoundException e) { toast("no file picker installed"); }
            }),-1,-2);
        }
        d.setContentView(body);
        d.show();
    }
    protected void onActivityResult(int request,int result,Intent data) {
        super.onActivityResult(request,result,data);
        if (request!=1 || result!=RESULT_OK || data==null || data.getData()==null || picking.isEmpty()) return;
        final String target=picking;
        final Uri uri=data.getData();
        toast("saving attachment");
        new Thread(()->{
            try {
                store.attach(target,uri);
                Session.changed();
            } catch (Exception e) { runOnUiThread(()->toast("could not save file · check storage and 32 MB limit")); }
        }).start();
    }
    void viewFile(Item item) {
        Uri uri=new Uri.Builder().scheme("content").authority("org.mapl.localtalk.files")
            .appendPath(item.path).appendQueryParameter("mime",item.mime)
            .appendQueryParameter("name",item.label.replace('/','_').replace('\\','_')).build();
        try {
            startActivity(new Intent(Intent.ACTION_VIEW).setDataAndType(uri,item.mime)
                    .addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION));
        } catch (RuntimeException e) { toast("no compatible viewer installed"); }
    }

    static class Item {
        String id,name,body,label,mime,path,mid,action;
        boolean mine,latest;
        int state;
        long stamp;
        Item(String action) { this.action=action; }
        Item(Cursor c) {
            id=c.getString(0); name=c.getString(1);
            if (c.getColumnCount()==2) return;
            body=c.getString(2); label=c.getString(3); mime=c.getString(4);
            path=c.getString(5); mid=c.getString(6); mine=c.getInt(7)!=0;
            state=c.getInt(8); stamp=c.getLong(9); latest=c.getInt(10)!=0;
        }
    }

    ArrayList<Item> rows() {
        String fields="SELECT p.id,p.name,m.body,m.label,m.mime,m.path,m.mid,m.mine,m.state,m.stamp,";
        String join=" FROM msg m JOIN people p ON p.id=m.peer ";
        String limit=" LIMIT "+(PAGE+1)+" OFFSET "+page*PAGE;
        Cursor c;
        if (screen==PEOPLE) {
            StringBuilder order=new StringBuilder("NULL");
            for (String id:Session.online.keySet()) {
                order.append(",");
                order.append("'").append(id).append("'");
            }
            c=store.query("SELECT id,name FROM people ORDER BY id IN ("+order+") DESC,name COLLATE NOCASE"+limit);
        } else if (screen==HOME) {
            c=store.query(fields+"EXISTS(SELECT 1 FROM msg u WHERE u.peer=m.peer AND u.mine=0 AND u.state=1)"+
                join+"WHERE m.rowid IN (SELECT max(rowid) FROM msg GROUP BY peer) ORDER BY m.rowid DESC"+limit);
        } else {
            c=store.query(fields+"m.rowid=(SELECT max(rowid) FROM msg WHERE peer=? AND mine=1)"+
                join+"WHERE m.peer=?"+(screen==MEDIA ? " AND m.path<>''" : "")+" ORDER BY m.rowid DESC"+limit,peer,peer);
        }
        ArrayList<Item> data=new ArrayList<Item>();
        try { while (c.moveToNext()) data.add(new Item(c)); } finally { c.close(); }
        if (data.size()>PAGE) data.set(PAGE,new Item(screen==CHAT ? "older messages" : "more"));
        if (page>0) data.add(0,new Item("back"));
        if (screen==CHAT) Collections.reverse(data);
        if (data.isEmpty()) data.add(new Item(screen==HOME ? "start your first chat" :
                screen==PEOPLE ? "waiting for people" : screen==MEDIA ? "no attachments yet" : "say hello"));
        return data;
    }

    void refresh() {
        if (!resumed || list==null) return;
        connection.setText(screen==CHAT ? (Session.online.containsKey(peer) ? "active" : "offline")+"  ·  view attachments" :
            screen==MEDIA ? contact : Session.status);
        int first=list.getFirstVisiblePosition(), top=list.getChildCount()>0 ? list.getChildAt(0).getTop() : 0;
        boolean bottom=screen==CHAT && list.getLastVisiblePosition()>=list.getCount()-1;
        final ArrayList<Item> data=rows();
        list.setAdapter(new BaseAdapter() {
            public int getCount() { return data.size(); }
            public Object getItem(int i) { return data.get(i); }
            public long getItemId(int i) { return i; }
            public View getView(int i,View recycled,ViewGroup parent) {
                Item item=data.get(i);
                if (item.action!=null) return action(item.action);
                return screen==CHAT ? bubble(item) : entry(item);
            }
        });
        if (bottom) list.setSelection(data.size()-1);
        else if (first<data.size()) list.setSelectionFromTop(first,top);
        if (screen==CHAT) {
            list.setOnScrollListener(new AbsListView.OnScrollListener() {
                public void onScrollStateChanged(AbsListView v,int state) {}
                public void onScroll(AbsListView v,int start,int visible,int total) {
                    if (!resumed || v!=list || !hasWindowFocus()) return;
                    for (int i=start;i<Math.min(data.size(),start+visible);i++) {
                        Item item=data.get(i);
                        if (item.action==null && !item.mine && item.state==1) {
                            store.db.execSQL("UPDATE msg SET state=2 WHERE peer=? AND mid=? AND mine=0 AND state=1",
                                    new Object[]{item.id,item.mid});
                            item.state=2;
                        }
                    }
                }
            });
        }
    }
    public void onWindowFocusChanged(boolean focus) {
        super.onWindowFocusChanged(focus);
        if (focus && screen==CHAT) refresh();
    }
    View action(String label) {
        LinearLayout wrap=box(true);
        wrap.setGravity(Gravity.CENTER);
        pad(wrap,16,22);
        if (label.equals("more") || label.equals("older messages") || label.equals("back")) {
            wrap.addView(button(label,v->{
                page+=label.equals("back") ? -1 : 1;
                refresh();
                list.setSelection(screen==CHAT ? list.getCount()-1 : 0);
            }));
        } else {
            wrap.addView(text(label,6,22,INK),-2,-2);
            gap(wrap,10);
            if (screen==HOME) wrap.addView(text("tap new chat to find people nearby",4,15,MUTED),-2,-2);
            if (screen==PEOPLE) wrap.addView(button("profile & network",v->open(SETTINGS)));
        }
        return wrap;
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
            else { peer=item.id; contact=item.name; open(CHAT); }
        });
        return row;
    }
    String kind(Item item) {
        return item.mime.startsWith("image/") ? "photo" : item.mime.startsWith("video/") ? "video" : "file";
    }
    View bubble(Item item) {
        LinearLayout wrap=box(true);
        wrap.setGravity(item.mine ? Gravity.RIGHT : Gravity.LEFT);
        pad(wrap,14,4);
        boolean file=!item.path.isEmpty();
        TextView message=text(file ? kind(item)+"  ·  "+item.label : format(item.body),4,17,item.mine ? CREAM : INK);
        message.setMaxWidth(Math.max(dp(180),list.getWidth()*4/5));
        message.setBackground(shape(item.mine ? CLAY : ROSE,18));
        pad(message,14,9);
        message.setOnClickListener(v->{ if (file) viewFile(item); else copy(item.body); });
        message.setContentDescription(file ? "open "+item.label : item.body+" · tap to copy");
        wrap.addView(message,-2,-2);
        if (item.mine && item.latest) {
            TextView state=text(new String[]{"pending","delivered","seen"}[item.state],3,13,MUTED);
            pad(state,6,2);
            wrap.addView(state,-2,-2);
        }
        return wrap;
    }
}

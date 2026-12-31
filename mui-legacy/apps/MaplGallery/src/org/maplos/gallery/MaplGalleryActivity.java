package org.maplos.gallery;

import android.app.Activity;
import android.content.BroadcastReceiver;
import android.database.Cursor;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.os.Bundle;
import android.provider.MediaStore;
import android.view.View;
import android.view.ViewGroup;
import android.view.Window;
import android.widget.BaseAdapter;
import android.widget.GridView;
import android.widget.ImageView;
import android.widget.LinearLayout;

import org.maplos.mui.ui.MaplStyle;
import org.maplos.mui.ui.MaplThemeManager;
import org.maplos.mui.ui.MaplUiKit;

import java.util.ArrayList;
import java.util.List;

/** mapl gallery — Clean local photo browser replacing AOSP Gallery2. */
public class MaplGalleryActivity extends Activity {
    private MaplStyle style;
    private BroadcastReceiver themeReceiver;
    private final List<String> imagePaths = new ArrayList<String>();
    private ImageView preview;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        requestWindowFeature(Window.FEATURE_NO_TITLE);
        style = MaplStyle.of(this);
        themeReceiver = MaplThemeManager.registerAutoRecreate(this);
        scanImages();
        buildUi();
    }

    @Override
    protected void onDestroy() {
        if (themeReceiver != null) unregisterReceiver(themeReceiver);
        super.onDestroy();
    }

    private void scanImages() {
        imagePaths.clear();
        Cursor c = getContentResolver().query(
                MediaStore.Images.Media.EXTERNAL_CONTENT_URI,
                new String[]{MediaStore.Images.Media.DATA},
                null, null, MediaStore.Images.Media.DATE_MODIFIED + " DESC");
        if (c != null) {
            while (c.moveToNext()) imagePaths.add(c.getString(0));
            c.close();
        }
    }

    private void buildUi() {
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setBackgroundColor(style.canvas);
        root.addView(MaplUiKit.createToolbar(this, style, "gallery"));

        preview = new ImageView(this);
        preview.setVisibility(View.GONE);
        preview.setScaleType(ImageView.ScaleType.FIT_CENTER);
        preview.setBackgroundColor(style.paper);
        preview.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) { preview.setVisibility(View.GONE); }
        });
        root.addView(preview, new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, MaplUiKit.dp(this, 320)));

        GridView grid = new GridView(this);
        grid.setNumColumns(GridView.AUTO_FIT);
        grid.setColumnWidth(MaplUiKit.dp(this, 140));
        int p = MaplUiKit.dp(this, 12);
        grid.setPadding(p, p, p, p);
        grid.setHorizontalSpacing(MaplUiKit.dp(this, 8));
        grid.setVerticalSpacing(MaplUiKit.dp(this, 8));
        grid.setAdapter(new BaseAdapter() {
            @Override public int getCount() { return imagePaths.size(); }
            @Override public Object getItem(int pos) { return imagePaths.get(pos); }
            @Override public long getItemId(int pos) { return pos; }
            @Override public View getView(int pos, View cv, ViewGroup parent) {
                final String path = imagePaths.get(pos);
                ImageView iv = new ImageView(MaplGalleryActivity.this);
                iv.setScaleType(ImageView.ScaleType.CENTER_CROP);
                BitmapFactory.Options opts = new BitmapFactory.Options();
                opts.inSampleSize = 4;
                Bitmap bm = BitmapFactory.decodeFile(path, opts);
                if (bm != null) iv.setImageBitmap(bm);
                int s = MaplUiKit.dp(MaplGalleryActivity.this, 132);
                iv.setLayoutParams(new GridView.LayoutParams(s, s));
                iv.setOnClickListener(new View.OnClickListener() {
                    @Override public void onClick(View v) {
                        Bitmap full = BitmapFactory.decodeFile(path);
                        if (full != null) {
                            preview.setImageBitmap(full);
                            preview.setVisibility(View.VISIBLE);
                        }
                    }
                });
                return iv;
            }
        });
        root.addView(grid, new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, 0, 1f));
        setContentView(root);
    }
}

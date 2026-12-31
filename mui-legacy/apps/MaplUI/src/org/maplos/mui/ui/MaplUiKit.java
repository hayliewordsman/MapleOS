package org.maplos.mui.ui;

import android.content.Context;
import android.graphics.Paint;
import android.graphics.drawable.GradientDrawable;
import android.text.SpannableStringBuilder;
import android.text.Spanned;
import android.text.TextPaint;
import android.text.style.MetricAffectingSpan;
import android.util.TypedValue;
import android.view.Gravity;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.TextView;

/**
 * UI primitives & product wordmark builder for mUI legacy (API 17).
 * Enforces the mapl product logo guideline:
 *   - `mapl`        = Fraunces SemiBold
 *   - `productname` = DM Sans Medium (lowercase)
 * Zero Holo drawables or colours anywhere.
 */
public final class MaplUiKit {
    private MaplUiKit() {}

    public static int dp(Context ctx, int dp) {
        return Math.round(TypedValue.applyDimension(
                TypedValue.COMPLEX_UNIT_DIP, dp, ctx.getResources().getDisplayMetrics()));
    }

    public static GradientDrawable cardDrawable(Context ctx, int fillColor, int strokeColor, int radiusDp) {
        GradientDrawable d = new GradientDrawable();
        d.setColor(fillColor);
        d.setCornerRadius(dp(ctx, radiusDp));
        if (strokeColor != 0) {
            d.setStroke(dp(ctx, 1), strokeColor);
        }
        return d;
    }

    /**
     * Build a two-font wordmark span:
     *  - `mapl office <module> legacy` -> `mapl ` (Fraunces SemiBold) + `office <module> legacy` (DM Sans Medium)
     *  - standard apps                 -> `legacy ` (Fraunces SemiBold) + `<product>` (DM Sans Medium)
     */
    public static CharSequence productWordmark(String productLowercase) {
        String lower = productLowercase.toLowerCase();
        if (lower.startsWith("office ")) {
            return twoFontMark("mapl ", lower);
        }
        return twoFontMark("legacy ", lower);
    }

    /** Build the ROM wordmark: `m` (Fraunces SemiBold) + `UI legacy` (DM Sans Medium). */
    public static CharSequence romWordmark() {
        return twoFontMark("m", "UI legacy");
    }

    public static CharSequence twoFontMark(String serifStem, String sansSuffix) {
        SpannableStringBuilder ssb = new SpannableStringBuilder();
        ssb.append(serifStem);
        ssb.setSpan(new CustomTypefaceSpan(MaplStyle.frauncesSemiBold()),
                0, serifStem.length(), Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
        int start = ssb.length();
        ssb.append(sansSuffix);
        ssb.setSpan(new CustomTypefaceSpan(MaplStyle.dmMedium()),
                start, ssb.length(), Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
        return ssb;
    }

    public static TextView createHeaderWordmark(Context ctx, MaplStyle style, String productName, float sp) {
        TextView tv = new TextView(ctx);
        tv.setText(productName.equals("mUI legacy") ? romWordmark() : productWordmark(productName));
        tv.setTextColor(style.ink);
        tv.setTextSize(TypedValue.COMPLEX_UNIT_SP, sp);
        return tv;
    }

    public static Button createPillButton(Context ctx, MaplStyle style, String label, boolean primary) {
        Button b = new Button(ctx);
        b.setText(label);
        b.setAllCaps(false);
        b.setTypeface(MaplStyle.dmSemiBold());
        b.setTextSize(TypedValue.COMPLEX_UNIT_SP, 14);
        b.setTextColor(primary ? style.surface : style.ink);
        b.setBackground(cardDrawable(ctx, primary ? style.accent : style.raised,
                primary ? 0 : style.rule, 20));
        int hPad = dp(ctx, 18);
        int vPad = dp(ctx, 10);
        b.setPadding(hPad, vPad, hPad, vPad);
        b.setGravity(Gravity.CENTER);
        return b;
    }

    public static EditText createInputField(Context ctx, MaplStyle style, String hint) {
        EditText et = new EditText(ctx);
        et.setHint(hint);
        et.setHintTextColor(style.muted);
        et.setTextColor(style.ink);
        et.setTypeface(MaplStyle.dmRegular());
        et.setTextSize(TypedValue.COMPLEX_UNIT_SP, 15);
        et.setBackground(cardDrawable(ctx, style.field, style.rule, 12));
        int p = dp(ctx, 12);
        et.setPadding(p, p, p, p);
        return et;
    }

    public static LinearLayout createToolbar(Context ctx, MaplStyle style, String productName) {
        LinearLayout bar = new LinearLayout(ctx);
        bar.setOrientation(LinearLayout.HORIZONTAL);
        bar.setGravity(Gravity.CENTER_VERTICAL);
        bar.setBackgroundColor(style.panel);
        int p = dp(ctx, 14);
        bar.setPadding(p, dp(ctx, 10), p, dp(ctx, 10));
        bar.addView(createHeaderWordmark(ctx, style, productName, 22));
        return bar;
    }

    private static final class CustomTypefaceSpan extends MetricAffectingSpan {
        private final android.graphics.Typeface tf;
        CustomTypefaceSpan(android.graphics.Typeface tf) { this.tf = tf; }
        @Override public void updateDrawState(TextPaint tp) { apply(tp); }
        @Override public void updateMeasureState(TextPaint tp) { apply(tp); }
        private void apply(Paint p) {
            p.setTypeface(tf);
            p.setFlags(p.getFlags() | Paint.SUBPIXEL_TEXT_FLAG);
        }
    }
}

package org.maplos.mui.ui;

import android.content.Context;
import android.graphics.Color;
import android.graphics.Typeface;
import java.io.File;

/**
 * Shared colour, typography, and geometry tokens for mUI legacy (Android 4.2.2 / API 17).
 * Mirrors MapleOS shell/MapleUI/Style.qml with Light maple as systemwide default.
 */
public final class MaplStyle {
    public static final String VERSION = "0.1";
    public static final String ACTION_THEME_CHANGED = "org.maplos.mui.ACTION_THEME_CHANGED";
    public static final String PROP_THEME = "persist.sys.mapl.theme";
    public static final String SETTING_THEME = "mapl_theme_mode";

    // Light maple (default systemwide)
    public static final int LIGHT_SURFACE     = Color.parseColor("#fffaf4");
    public static final int LIGHT_CANVAS      = Color.parseColor("#f6efe7");
    public static final int LIGHT_PANEL       = Color.parseColor("#fff8f1");
    public static final int LIGHT_PAPER       = Color.parseColor("#fffaf4");
    public static final int LIGHT_RAISED      = Color.parseColor("#f0e5db");
    public static final int LIGHT_HOVER       = Color.parseColor("#eadace");
    public static final int LIGHT_FIELD       = Color.parseColor("#f5ece4");
    public static final int LIGHT_RULE        = Color.parseColor("#252b1814");
    public static final int LIGHT_SELECTED    = Color.parseColor("#f3d6c8");
    public static final int LIGHT_INK         = Color.parseColor("#30201c");
    public static final int LIGHT_MUTED       = Color.parseColor("#644f48");
    public static final int LIGHT_ACCENT      = Color.parseColor("#973f29");
    public static final int LIGHT_ACCENT_TEXT = Color.parseColor("#762e1e");
    public static final int LIGHT_AMBER       = Color.parseColor("#775019");
    public static final int LIGHT_SAGE        = Color.parseColor("#475f37");

    // Dark maple (systemwide toggle)
    public static final int DARK_SURFACE      = Color.parseColor("#211d1e");
    public static final int DARK_CANVAS       = Color.parseColor("#191617");
    public static final int DARK_PANEL        = Color.parseColor("#272122");
    public static final int DARK_PAPER        = Color.parseColor("#221e1f");
    public static final int DARK_RAISED       = Color.parseColor("#392e2d");
    public static final int DARK_HOVER        = Color.parseColor("#493a37");
    public static final int DARK_FIELD        = Color.parseColor("#302829");
    public static final int DARK_RULE         = Color.parseColor("#1cffffff");
    public static final int DARK_SELECTED     = Color.parseColor("#5b3a34");
    public static final int DARK_INK          = Color.parseColor("#f5eae0");
    public static final int DARK_MUTED        = Color.parseColor("#cfbdb2");
    public static final int DARK_ACCENT       = Color.parseColor("#e49b82");
    public static final int DARK_ACCENT_TEXT  = Color.parseColor("#ffd0bd");
    public static final int DARK_AMBER        = Color.parseColor("#dfb87d");
    public static final int DARK_SAGE         = Color.parseColor("#b2c3a1");

    public final boolean dark;
    public final int surface, canvas, panel, paper, raised, hover, field, rule;
    public final int selected, ink, muted, accent, accentText, amber, sage;

    private static Typeface sDmRegular;
    private static Typeface sDmMedium;
    private static Typeface sDmSemiBold;
    private static Typeface sFrauncesSemiBold;
    private static Typeface sFrauncesRegular;

    private MaplStyle(boolean dark) {
        this.dark = dark;
        surface    = dark ? DARK_SURFACE     : LIGHT_SURFACE;
        canvas     = dark ? DARK_CANVAS      : LIGHT_CANVAS;
        panel      = dark ? DARK_PANEL       : LIGHT_PANEL;
        paper      = dark ? DARK_PAPER       : LIGHT_PAPER;
        raised     = dark ? DARK_RAISED      : LIGHT_RAISED;
        hover      = dark ? DARK_HOVER       : LIGHT_HOVER;
        field      = dark ? DARK_FIELD       : LIGHT_FIELD;
        rule       = dark ? DARK_RULE        : LIGHT_RULE;
        selected   = dark ? DARK_SELECTED    : LIGHT_SELECTED;
        ink        = dark ? DARK_INK         : LIGHT_INK;
        muted      = dark ? DARK_MUTED       : LIGHT_MUTED;
        accent     = dark ? DARK_ACCENT      : LIGHT_ACCENT;
        accentText = dark ? DARK_ACCENT_TEXT : LIGHT_ACCENT_TEXT;
        amber      = dark ? DARK_AMBER       : LIGHT_AMBER;
        sage       = dark ? DARK_SAGE        : LIGHT_SAGE;
    }

    public static MaplStyle of(Context ctx) {
        initFonts(ctx);
        return new MaplStyle(MaplThemeManager.isDark(ctx));
    }

    public static void initFonts(Context ctx) {
        if (ctx == null) return;
        if (sDmRegular == null) sDmRegular = loadFont(ctx, "DMSans-Regular.ttf", Typeface.SANS_SERIF);
        if (sDmMedium == null) sDmMedium = loadFont(ctx, "DMSans-Medium.ttf", Typeface.SANS_SERIF);
        if (sDmSemiBold == null) sDmSemiBold = loadFont(ctx, "DMSans-SemiBold.ttf", Typeface.DEFAULT_BOLD);
        if (sFrauncesRegular == null) sFrauncesRegular = loadFont(ctx, "Fraunces-Regular.ttf", Typeface.SERIF);
        if (sFrauncesSemiBold == null) sFrauncesSemiBold = loadFont(ctx, "Fraunces-SemiBold.ttf", Typeface.SERIF);
    }

    private static Typeface loadFont(Context ctx, String fileName, Typeface fallback) {
        File f = new File("/system/fonts/" + fileName);
        if (f.exists() && f.canRead()) {
            try {
                return Typeface.createFromFile(f);
            } catch (RuntimeException ignored) {}
        }
        if (ctx != null) {
            try {
                return Typeface.createFromAsset(ctx.getAssets(), "fonts/" + fileName);
            } catch (RuntimeException ignored) {}
        }
        return fallback;
    }

    public static Typeface dmRegular() {
        if (sDmRegular == null) sDmRegular = loadFont(null, "DMSans-Regular.ttf", Typeface.SANS_SERIF);
        return sDmRegular;
    }

    public static Typeface dmMedium() {
        if (sDmMedium == null) sDmMedium = loadFont(null, "DMSans-Medium.ttf", Typeface.SANS_SERIF);
        return sDmMedium;
    }

    public static Typeface dmSemiBold() {
        if (sDmSemiBold == null) sDmSemiBold = loadFont(null, "DMSans-SemiBold.ttf", Typeface.DEFAULT_BOLD);
        return sDmSemiBold;
    }

    public static Typeface frauncesRegular() {
        if (sFrauncesRegular == null) sFrauncesRegular = loadFont(null, "Fraunces-Regular.ttf", Typeface.SERIF);
        return sFrauncesRegular;
    }

    /** Required for `mapl` product wordmark stem (Fraunces SemiBold). */
    public static Typeface frauncesSemiBold() {
        if (sFrauncesSemiBold == null) sFrauncesSemiBold = loadFont(null, "Fraunces-SemiBold.ttf", Typeface.SERIF);
        return sFrauncesSemiBold;
    }
}

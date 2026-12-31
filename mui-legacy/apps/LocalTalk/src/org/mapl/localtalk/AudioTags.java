package org.mapl.localtalk;

import java.util.regex.Pattern;

final class AudioTags {
    // Some Rockchip builds expose their encoding marker after each tag line.
    private static final Pattern SUFFIX=Pattern.compile(
        "(?im)(?:[\\t \\x00]*[\\[(]?rkutf8[\\])]?[\uFEFF\\t \\x00]*)+$");

    static String clean(String value) {
        return value==null ? null : SUFFIX.matcher(value).replaceAll("").trim();
    }
}

package org.mapl.localtalk;

public class AudioTagsTest {
    static void test(String input,String expected) {
        if (!expected.equals(AudioTags.clean(input))) throw new AssertionError(input);
    }
    public static void main(String[] args) {
        test("Été 你好rkutf8","Été 你好");
        test("title [RKUTF8]\nartistrkutf8\0","title\nartist");
        test("rock rkutf8 mix","rock rkutf8 mix");
        test("rkutf8","");
        test("ordinary","ordinary");
        if (AudioTags.clean(null)!=null) throw new AssertionError();
    }
}

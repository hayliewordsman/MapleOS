package org.mapl.localtalk;

import android.content.SharedPreferences;
import android.util.Base64;
import java.security.*;
import javax.crypto.SecretKeyFactory;
import javax.crypto.spec.PBEKeySpec;

final class Pin {
    private static byte[] derive(String digits, byte[] salt) throws GeneralSecurityException {
        PBEKeySpec spec = new PBEKeySpec(digits.toCharArray(),salt,20000,160);
        try {
            return SecretKeyFactory.getInstance("PBKDF2WithHmacSHA1").generateSecret(spec).getEncoded();
        } finally { spec.clearPassword(); }
    }

    static boolean enabled(SharedPreferences prefs) { return prefs.contains("pinHash"); }

    static boolean save(SharedPreferences prefs, String digits) throws GeneralSecurityException {
        byte[] salt = new byte[16];
        new SecureRandom().nextBytes(salt);
        return prefs.edit().putString("pinSalt", Base64.encodeToString(salt,Base64.NO_WRAP))
                .putString("pinHash",Base64.encodeToString(derive(digits,salt),Base64.NO_WRAP))
                .remove("again").remove("failures").commit();
    }

    static boolean verify(SharedPreferences prefs, String digits) throws GeneralSecurityException {
        byte[] salt = Base64.decode(prefs.getString("pinSalt",""),Base64.DEFAULT);
        byte[] expected = Base64.decode(prefs.getString("pinHash",""),Base64.DEFAULT);
        boolean match = MessageDigest.isEqual(expected,derive(digits,salt));
        int failures = match ? 0 : prefs.getInt("failures",0)+1;
        long again = failures>=5 ? System.currentTimeMillis()+30000 : 0;
        prefs.edit().putInt("failures",failures).putLong("again",again).commit();
        return match;
    }
}

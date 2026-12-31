# legacy browser (Firefox / Gecko 68 backend for Android 4.2.2)

`legacy browser` replaces the stock AOSP WebKit `Browser` and Chromium completely.

## Backend selection for Jelly Bean 4.2.2 (API 17)
- **Mozilla Firefox / Fennec F-Droid 68.11.0 ESR (`armeabi-v7a`)** is the final
  official Mozilla Firefox/Gecko release that supports Android 4.1–4.4 (`minSdkVersion=16`).
- Later Firefox releases (Fenix / GeckoView 79+) raised `minSdkVersion` to Android 5.0 (API 21).
- Shipping Gecko 68.11.0 ESR gives `mUI legacy` a self-contained **NSS TLS 1.2 / TLS 1.3**
  networking stack and modern root CA store completely independent of Android 4.2.2's
  outdated OpenSSL 1.0.1 system stack, plus full add-on support (e.g., uBlock Origin legacy).

## Building / bundling
1. Obtain a clean `armeabi-v7a` Fennec F-Droid 68.11.0 / 68.12.0 APK (or build `mozilla-esr68`
   from source for ARMv7).
2. Run `./repack_mapl_browser.sh /path/to/fennec-68.11.0-armeabi-v7a.apk` and sign with your
   ROM release/platform key.
3. `Android.mk` automatically installs `legacy browser` into `/system/app` and overrides stock `Browser`.

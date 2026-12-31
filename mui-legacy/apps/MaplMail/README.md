# legacy mail (Thunderbird lineage on Android 4.2.2)

## Thunderbird feasibility on Android 4.2.2 (API 17)
- **Mozilla Thunderbird for Android** (launched 2024 from the K-9 Mail 6.x/8.x codebase)
  requires **Android 5.0+ (API 21)** and newer releases require **Android 7.0+ (API 24)**
  because of Kotlin/Jetpack Compose/AndroidX and Material 3 dependencies. It cannot run
  natively on Android 4.2.2 (API 17).
- **Direct compatible ancestor:** **K-9 Mail 5.600** (published by Mozilla Thunderbird / K-9
  Mail) supports **Android 4.0.3+ (API 15+)**, `armeabi-v7a`, IMAP/POP3/SMTP, multi-account
  unified inbox, and OpenPGP via OpenKeychain.

## Packaging as `legacy mail`
1. Download or compile `K-9 Mail 5.600` (`com.fsck.k9`, `minSdkVersion=15`).
2. Run `./repack_mapl_mail.sh /path/to/k9-5.600.apk` to inject the `legacy mail` icon,
   lowercase `legacy mail` label, Light/Dark maple colour overrides, and remove stock Holo styling.
3. **TLS 1.2 note for modern IMAP/SMTP servers:** Android 4.2.2 enables TLS 1.0 by default
   in `SSLSocket`. For modern Gmail/Fastmail/Proton Bridge/self-hosted IMAP servers, pair
   `legacy mail` with the TLS 1.2 compatibility bridge documented in `mui-legacy/docs/roadmap.md`.

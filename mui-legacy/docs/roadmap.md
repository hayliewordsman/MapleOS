# mUI legacy roadmap (Android 4.2.2 / CM 10.1 for JPay JP5S)

**mUI legacy** brings the MapleOS mobile design language — warm Canadian autumn
colours, DM Sans & Fraunces typography, lowercase app naming, Canadian English
(`en-CA`), and calm tablet ergonomics — to legacy ARMv7 tablets starting with the
jailbroken **JPay JP5S** (Rockchip RK3188 + RK616, Android 4.2.2 / API 17).

- **Base OS:** LineageOS / CyanogenMod 10.1 (`cm-10.1`, Android 4.2.2_r1.2, API 17)
- **Default appearance:** Light maple (`#fffaf4` / `#f6efe7` / `#973f29`) with a
  systemwide Light/Dark toggle in Quick Settings and `mapl settings`
- **Target hardware (0.1):** Wipe-and-replace JP5S tablet (Wi-Fi only, no Phone/SMS)

---

## 0.1 · JP5S bring-up & mapl foundation (Current branch)

- **Design system & assets:** Static API-17 DM Sans & Fraunces fonts (variable font
  axes frozen for FreeType 2.4), zero-Holo `framework-res` and `SystemUI` overlays,
  Canadian English strings, and unique mapl icons for every built-in app.
- **Boot experience:** Portrait-primary (800×1280), landscape-safe (1024×600 / 1280×800)
  `bootanimation.zip` on dark-mapl `#30201c` with leaf, `mUI legacy`, light-mapl
  spinning wheel, and uncropped `from mapl` footer, plus `#30201c` clear-colour patch.
- **Multi-user & tablet-only trim:** Up to 4 tablet users with boot-time Keyguard
  user selector and Quick Settings user tile; Phone, SMS, and cellular RIL stripped.
- **Core app replacements:** `mUI legacy` launcher, redone `mapl settings`,
  `mapl notes`, `mapl office`, `mapl music`, `mapl files`, `mapl terminal`,
  `mapl vnc`, `mapl clock`, `mapl calculator`, `mapl gallery`.
- **Connectivity & messaging:** `mapl share` (Wi-Fi Direct sharing + HTTP/CONNECT
  proxy + built-in SSID/password tool, zero NetShare branding, leaf+Wi-Fi icon) and
  one-command bundling hook for Codex's updated `localtalk`.
- **Web & mail:** `mapl browser` repackaging kit on **Firefox/Fennec 68.11.0 ESR**
  (Gecko 68, the newest Firefox backend supporting Android 4.2.2) and `mapl mail`
  on **K-9 Mail 5.600** (Thunderbird Android's API-15+ ancestor).
- **Acceptance test for 0.1:** Extract blobs from working jailbroken JP5S, compile
  `mui_jp5s-userdebug`, wipe and flash the second JP5S board, verify boot animation
  in both orientations, touch, Wi-Fi, Mali-400 GPU rendering, audio, multi-user
  switch, Light/Dark toggle, `mapl share`, and `localtalk`.

## 0.2 · Polish, hardware stability & full offline suite

- Verify RK616 speaker/headphone jack routing, deep-sleep battery drain, hardware
  key mapping (Power / Vol+ / Vol− / Back), and brightness curve on physical JP5S.
- Expand `mapl notes` with multi-note folders, full-text search, and export to `.md`.
- Expand `mapl files` with background copy/move progress, ZIP archive inspect/extract,
  and USB OTG drive auto-mounting.
- Expand `mapl vnc` with Tight/ZRLE encoding support, pinch-to-zoom, right-click
  long-press, and saved multi-host bookmark cards.
- Integrate live Wi-Fi network scanning & WPA2 joining directly inside `mapl settings`.

## 0.3 · Modern browsing & app compatibility layer (Feasibility & Architecture)

Running 2026 web apps and modern Android APKs on **Android 4.2.2 (API 17, Dalvik VM,
32-bit ARMv7, Linux 3.0.36+, 1 GB RAM)** hits three distinct technical walls. Below
is our realistic, layered compatibility architecture separating what is feasible
on-device from what requires a companion host:

### Layer 1: Modern TLS 1.2 / 1.3 & Root CA Store (High Feasibility — On-Device)
- **The problem:** Android 4.2.2's stock OpenSSL 1.0.1 disables TLS 1.2 by default on
  `SSLSocket` and ships expired 2013 root CAs (no ISRG Root X1 / Let's Encrypt).
- **Solution:**
  1. Ship a fresh Mozilla NSS root CA bundle into `/system/etc/security/cacerts/`
     at ROM build time.
  2. Bundle a lightweight, statically compiled ARMv7 **local TLS-upgrade daemon**
     (`mapl-tls-bridge`, written in Go or C/BoringSSL, < 6 MB RAM) listening on
     `127.0.0.1` that upgrades outbound TLS 1.0/1.1 connections from legacy apps
     (such as `mapl mail` / K-9 5.600 or legacy RSS/API clients) to **TLS 1.3** with
     modern cipher suites and SNI.
  3. In `mapl browser`, Gecko 68.11.0 ESR already bundles its own **NSS TLS 1.2/1.3**
     stack independent of Android's OpenSSL — just keep its `cert9.db` CA store fresh.

### Layer 2: Modern Web Browsing (Two-Tier Approach — High Feasibility)
- **Tier A — Native on-device (`mapl browser`, Gecko 68 ESR):**
  - Handles HTML5, CSS Grid/Flexbox, ES2018, and TLS 1.3 natively with uBlock Origin
    legacy + optional JS toggle for fast reading on 1 GB RAM.
  - *Hard limit:* Sites requiring ES2020+ syntax (`?.`, `??`, `:has()`, modern React/Next
    hydration or WebAssembly SIMD) will break or OOM on Gecko 68 + 1 GB RAM.
- **Tier B — `mapl browser` Remote Render Mode (Companion / Cloud / LAN Host):**
  - Pair `mapl browser` (or `mapl vnc`) with a lightweight companion proxy running
    modern headless Chromium/Firefox (e.g., on a home PC, Raspberry Pi, or future
    **mapl compute** node), streaming either:
    - **Reader / Simplified HTML transcoding** (fast, tiny bandwidth — rewrites modern
      SPAs into clean server-rendered HTML/CSS for Gecko 68), OR
    - **Interactive VNC / MJPEG tile streaming** inside `mapl vnc` / `mapl browser` for
      full interactive web apps (banking, docs, video, modern portals) at near-zero CPU
      cost on the JP5S!

### Layer 3: Modern Android App Compatibility (Scoped Feasibility)
- **What is NOT feasible natively on API 17 / Linux 3.0.36+:**
  - Running modern **Android 8–15 APKs** natively in-place. Modern apps rely on ART
    bytecode/dex versions (`038`–`041`), Jetpack/AndroidX APIs (API 21–34), 64-bit
    `arm64-v8a` native libs, Vulkan/GLES 3.x (Mali-400 is GLES 2.0 only), and kernel
    syscalls absent in Linux 3.0.36+ (seccomp-bpf, modern binder, memfd).
- **What IS feasible and planned for 0.3–0.4:**
  1. **Curated mUI Legacy App Store (F-Droid Archive + Legacy Repo):** Pre-filtered
     catalogue of verified `minSdk <= 17` open-source apps (NewPipe Legacy, Kore,
     VLC 3.x legacy, Termux-compatible BusyBox/Dropbear SSH, RetroArch, KOReader).
  2. **Build-time / On-device API-Shim Rewriter (`mapl-compat-dex`):** A `dexlib2`
     pipeline that backports selected **Android 4.3–5.1 (API 18–22)** pure-Java APKs
     by rewriting missing API shims (e.g., `Drawable.setTint`, `TLSv1.2` socket
     injection, `VectorDrawable` rasterisation, multidex) to target API 17.
  3. **Remote Desktop & App Streaming via `mapl vnc`:** Stream full desktop Linux /
     maplOS / Waydroid apps from a LAN computer or **mapl compute** directly onto the
     JP5S screen with touch & keyboard input.

## 0.4 · Dual-boot & recovery tooling

- Build a mapl-themed **TWRP / CWM recovery** for JP5S.
- Add optional **dual-boot** mode preserving JPay OS on stock partitions while
  booting `mUI legacy` from `backup`/microSD once wipe-and-replace is battle-tested.

## 0.5 · Continuity bridge with maplOS

- Sync `mapl notes` drafts, clipboard, and `localtalk` messages over LAN / `mapl share`
  between `mUI legacy` tablets and desktop/phone **maplOS** devices.
- Direct one-tap discovery of nearby **mapl compute** / **maplOS** VNC & remote-browser
  hosts over mDNS inside `mapl vnc` and `mapl browser`.

## 1.0 · Stable mUI legacy release

- Reproducible flashable images (`RKBatchTool` / `rkflashtool` update image + recovery ZIP),
  verified hardware compatibility matrix across JP5S board revisions, documented
  offline recovery steps, and zero remaining stock Holo artefacts.

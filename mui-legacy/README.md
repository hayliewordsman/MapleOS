# mUI legacy (`0.1`)

**mUI legacy** brings the **maplOS** mobile design system — warm Canadian autumn
colours, DM Sans & Fraunces typography, lowercase product naming, and Canadian
English (`en-CA`) — to an **Android 4.2.2 (CyanogenMod 10.1 / LineageOS `cm-10.1`,
API 17)** ROM geared for the jailbroken **JPay JP5S** (Rockchip RK3188 + RK616).

## Visual Identity & Boot Animation

| Portrait Boot (800×1280) | Landscape Safe Crop (1024×600) |
| :---: | :---: |
| ![Portrait boot preview](branding/boot-preview-portrait.png) | ![Landscape boot preview](branding/boot-preview-landscape.png) |

![mUI legacy app icons & wordmarks](branding/icon-showcase.png)

## What Is Included in `mUI-legacy`

- **Base ROM (`manifests/mui-legacy-cm10.1.xml` & `patches/`):** LineageOS/CM 10.1
  (Android 4.2.2_r1.2) base stripping Phone, SMS, AOSP Browser/Chromium, and all
  stock Holo apps, with 4 minimal framework patches:
  1. `#30201c` dark-mapl clear colour in `BootAnimation.cpp`
  2. Systemwide Light maple (default) / Dark maple runtime toggle
  3. Boot-time Keyguard multi-user selector (up to 4 users)
  4. Quick Settings Light/Dark maple, multi-user switcher, and `mapl share` tiles
- **JP5S Device Tree (`device/jpay/jp5s/`):** RK3188 + RK616 `BoardConfig.mk`,
  `device.mk`, `mui_jp5s.mk`, `system.prop` (`en-CA`, `fw.max_users=4`, Wi-Fi only),
  `init.rk30board.rc`, `fstab.rk30board`, and `extract-files.sh`.
- **Static API-17 Fonts (`vendor/mapl/fonts/`):** Instantiated static TTF weights
  from MapleOS's variable `DMSans.ttf` & `Fraunces.ttf` (FreeType 2.4 compatible)
  plus `system_fonts.xml` replacing Roboto and DroidSerif systemwide.
- **Holo Eradication Overlays (`vendor/mapl/overlay/`):** Exact MapleOS `Style.qml`
  Light & Dark tokens replacing every Holo Blue / Holo Dark asset and Canadian
  English strings.
- **Built-in App Suite (`apps/`):**
  - `mUI legacy` launcher (`MaplLauncher`), redone `mapl settings` (`MaplSettings`)
  - `mapl browser` (Firefox/Fennec 68.11.0 ESR Gecko-68 repackaging kit)
  - `mapl mail` (Thunderbird-lineage K-9 Mail 5.600 repackaging kit)
  - `mapl notes`, `mapl office`, `mapl music`, `mapl files`, `mapl terminal`
  - `mapl share` (Wi-Fi Direct sharing + HTTP/CONNECT proxy + built-in SSID/password tool,
    leaf+Wi-Fi icon, zero NetShare branding)
  - `localtalk` v0.5 built directly from source (`apps/LocalTalk/`, imported from
    `feature/localtalk` with all NetShare+ strings replaced by `mapl share` and Holo removed)
  - `mapl vnc` (RFB 3.3/3.8 remote desktop viewer)
  - `mapl keyboard` (zero-Holo DM Sans software keyboard overriding `LatinIME`, with
    Canadian French accents and toggleable terminal/VNC arrow bar)
  - `mapl clock`, `mapl calculator`, `mapl gallery`

## Key Documentation & Verification

- **[JP5S Bring-Up & Dump Guide](docs/jp5s-bringup.md):** Exact partitions, blobs,
  and commands needed from a working jailbroken JP5S to boot `mUI legacy 0.1` on
  your second board.
- **[mUI legacy Roadmap](docs/roadmap.md):** Milestones 0.1 → 1.0 including the
  modern browsing & app compatibility layer architecture.
- **Automated Verification:**
  ```sh
  /usr/bin/python3 mui-legacy/tests/verify_mui_legacy.py
  ```

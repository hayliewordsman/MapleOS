# Booting mUI legacy 0.1 on a JPay JP5S (Wipe-and-Replace Bring-Up Guide)

This guide lists **everything required from a working jailbroken JP5S** to build
and boot **mUI legacy 0.1** on your second JP5S board, completely wiping the JPay
OS (no JPay services, no dual-boot yet).

---

## 1. Known JP5S Hardware Baseline

Community hardware teardowns and stock `build.prop` dumps identify the JP5S as:

| Component | JP5S Hardware |
| --- | --- |
| SoC | **Rockchip RK3188** (Quad-core ARM Cortex-A9, `armv7-a-neon`, `armeabi-v7a`) |
| GPU | **ARM Mali-400 MP4** (`libGLES_mali.so` + `mali.ko` + `ump.ko`) |
| Display / Audio Bridge | **Rockchip RK616** (LVDS/MIPI panel + TinyALSA audio codec) |
| Board PCB | `Designed by JPay` / `HTC-Q070` (7-inch panel, 1 GB RAM, physical Power / Vol+ / Vol− / Back) |
| Stock Kernel | **Linux `3.0.36+`** (Rockchip `RK31_ANDROID4.2.2-SDK`) |
| Flash / Boot Mode | Rockchip Loader / MaskROM mode (`RKBatchTool`, `rkflashtool`, `upgrade_tool`) |

> **Important:** Because JPay shipped multiple minor PCB revisions (different Wi-Fi
> modules, touchscreen ICs, and NAND vs eMMC flash chips), **you must extract the
> exact hardware blobs from your working JP5S** rather than guessing generic RK3188 files.

---

## 2. Exact Checklist: What to Pull From Your Working Jailbroken JP5S

### A. Partition Map & Bootloader Metadata (CRITICAL — pull first!)
1. **`parameter` file** (Rockchip MTD/eMMC partition table & kernel `CMDLINE`).
   - Tells us the exact byte offsets and sizes of `misc`, `kernel`, `boot`, `recovery`,
     `cache`, `userdata`, `system`, and `user`.
   - Needed to reconcile `device/jpay/jp5s/BoardConfig.mk` and `fstab.rk30board` so
     we never overwrite the bootloader or misalign `/system`.
2. **Board diagnostics snapshot**:
   - `/system/build.prop`
   - `/proc/mtd` and/or `/proc/partitions` and `mount` output
   - `lsmod` (exact loaded kernel modules & load order)
   - `dmesg` from a clean boot (identifies exact LCD panel, touchscreen IC, Wi-Fi/BT chip, PMIC)
   - `/proc/config.gz` (if enabled — exact kernel config)
   - `wm size` & `wm density` (or `dumpsys display`) for exact panel pixel resolution & DPI

### B. Raw Partition Images (Kernel, Ramdisk, Recovery)
3. **`kernel.img`** — Stock Linux `3.0.36+` kernel (`KRNL`-wrapped zImage).
   - We reuse this exact kernel for **0.1** so display, touch, battery/PMIC, RK616 audio,
     and NAND/eMMC drivers work on day one without reverse-engineering board files.
4. **`boot.img`** — Stock ramdisk containing:
   - `init.rk30board.rc`, `init.rc`, `ueventd.rk30board.rc`, `fstab.rk30board`
   - `rk30xxnand_ko.ko` (Rockchip FTL NAND driver — mandatory if your board uses raw NAND!)
   - `default.prop`
5. **`recovery.img` & `misc.img`** — Required as a safety net and to build a matching
   CWM/TWRP recovery for flashing `mUI legacy` zips cleanly.
6. **`resource.img`** (only if present in `parameter` on your board revision — holds
   panel timings and static splash logo).

### C. Proprietary `/system` Hardware Blobs (for `extract-files.sh`)
7. **Graphics (Mali-400 MP4)**:
   - `/system/lib/egl/libGLES_mali.so`, `/system/lib/egl/egl.cfg`
   - `/system/lib/libUMP.so`
   - `/system/lib/hw/gralloc.rk30board.so`, `/system/lib/hw/hwcomposer.rk30board.so`
8. **Kernel Modules** (must match the exact `3.0.36+` kernel `vermagic`):
   - Everything in `/system/lib/modules/` (`mali.ko`, `ump.ko`, `rk29-ipp.ko`, Wi-Fi `.ko` such as `wlan.ko` / `8188eu.ko` / `bcmdhd.ko` / `rkwifi.ko`)
9. **Wi-Fi & Bluetooth Firmware + HAL**:
   - `/system/etc/firmware/`, `/system/vendor/firmware/`, `/system/etc/wifi/`, `/system/etc/bluetooth/`
   - `/system/lib/hw/bluetooth.default.so` (if customised by Rockchip)
   - `/system/bin/wpa_supplicant` & `/system/bin/hostapd` (for reference on Wi-Fi Direct `p2p0` flags)
10. **Audio, Media VPU, Sensors & Input**:
    - `/system/lib/hw/audio.primary.rk30board.so`, `/system/lib/hw/audio_policy.rk30board.so`, `/system/etc/audio_policy.conf`
    - `/system/lib/hw/lights.rk30board.so`, `/system/lib/hw/sensors.rk30board.so`, `/system/lib/hw/power.rk30board.so`
    - `/system/lib/libvpu.so`, `/system/lib/librk_on2.so`, `/system/lib/libstagefrighthw.so`, `/system/lib/libOMX_Core.so`, `/system/etc/media_codecs.xml`
    - `/system/usr/idc/*` (touchscreen calibration!) and `/system/usr/keylayout/*` (physical Back / Vol+ / Vol− / Power mapping)

---

## 3. Step-by-Step Dump Commands

### Option 1: From Your Working Jailbroken JP5S via Rooted ADB (Recommended)

Connect the working JP5S over USB and run on a Linux host:

```bash
mkdir -p jp5s-dump/partitions jp5s-dump/info jp5s-dump/system

# 1. Capture hardware diagnostics
adb shell "su -c 'cat /proc/mtd'"        > jp5s-dump/info/proc_mtd.txt
adb shell "su -c 'cat /proc/partitions'" > jp5s-dump/info/proc_partitions.txt
adb shell "su -c 'mount'"                > jp5s-dump/info/mount.txt
adb shell "su -c 'lsmod'"                > jp5s-dump/info/lsmod.txt
adb shell "su -c 'dmesg'"                > jp5s-dump/info/dmesg.txt
adb shell "su -c 'getprop'"              > jp5s-dump/info/getprop.txt
adb shell "su -c 'dumpsys display'"      > jp5s-dump/info/display.txt
adb pull /system/build.prop              jp5s-dump/info/build.prop

# 2. Dump raw partitions (adjust /dev/block/mtd/by-name if your board uses emmc/by-name)
for part in misc kernel boot recovery backup; do
    adb shell "su -c 'dd if=/dev/block/mtd/by-name/$part of=/sdcard/$part.img'"
    adb pull "/sdcard/$part.img" "jp5s-dump/partitions/$part.img"
done

# 3. Pull entire /system tree (excluding JPay user APKs later during extraction)
adb pull /system jp5s-dump/system
```

### Option 2: Over USB Rockchip Loader Mode (`rkflashtool`)

Hold **Volume Up** while plugging USB into a Linux PC (same mode recognised by RKBatchTool):

```bash
# Dump the Rockchip parameter file (exact partition offsets + cmdline)
rkflashtool p > jp5s-dump/info/parameter.txt

# Read raw partitions using the offsets printed in parameter.txt:
# rkflashtool r <offset_sectors> <size_sectors> > jp5s-dump/partitions/<name>.img
```

> **NEVER erase or flash IDB / bootloader sector 0** unless you have a verified
> `RK3188Loader_miniall.bin` and MaskROM test-point access on your second board.

---

## 4. Feeding the Dump Into mUI legacy 0.1 & Flashing the Second Board

1. **Populate vendor blobs & prebuilt kernel**:
   ```bash
   ./mui-legacy/device/jpay/jp5s/extract-files.sh /path/to/jp5s-dump
   ```
2. **Reconcile `BoardConfig.mk` and `init.rk30board.rc`**:
   - Paste the exact `CMDLINE` / `mtdparts` from `parameter.txt` into `BoardConfig.mk`.
   - Match `WIFI_DRIVER_MODULE_NAME` and `init.rk30board.rc` `insmod` lines to `lsmod.txt`.
   - Check `jp5s-dump/info/display.txt` for native portrait resolution (`600×1024` vs `800×1280`) and adjust `ro.sf.lcd_density` if needed.
3. **Sync CM 10.1 (`cm-10.1`) & build**:
   ```bash
   ./mui-legacy/tools/link_into_cm101.sh /path/to/cm10.1
   cd /path/to/cm10.1
   # Apply the 4 patches in MapleOS/mui-legacy/patches/ to frameworks/base
   . build/envsetup.sh
   lunch mui_jp5s-userdebug
   make -j$(nproc) bootimage systemimage
   ```
4. **Wipe and flash the second JP5S board** (in Rockchip Loader mode with `rkflashtool` or `upgrade_tool`):
   - **Back up the second board's stock `parameter`, `kernel`, `boot`, `recovery`, and `misc` first!**
   - Flash `boot.img` (new ramdisk + `mUI legacy` init) and `system.img` (clean `mUI legacy 0.1`, zero JPay files).
   - Keep stock `kernel.img` (or flash the verified stock `kernel.img` from your dump).
   - Wipe `userdata` and `cache` (`erase` or flash blank ext4 images) so JPay's locked settings and user data are completely gone.
   - Reboot — you should see the dark-mapl **mUI legacy / from mapl** spinning-wheel boot animation, followed by the multi-user selector and Light maple desktop!

---

## 5. Notes for Future Dual-Boot (Post-0.1)

Once wipe-and-replace **0.1** boots reliably with Wi-Fi, Mali-400 acceleration, touch,
and audio confirmed, dual-booting later will be straightforward on RK3188:
- Keep JPay on the stock `boot` + `system` partitions, and place `mUI legacy` kernel/ramdisk
  on the unused `backup` or `recovery` partition with its `/system` and `/data` on a
  dedicated partition or external microSD/loopback image, toggling boot target via `misc.img`
  (`boot-recovery` flag).

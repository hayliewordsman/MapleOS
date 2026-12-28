maplOS 1.0 Beta 3 adds a [native font preview and installer](https://github.com/hayliewordsman/MapleOS/tree/v1.0.0-beta.3/docs/beta3). Double-click a TTF or OTF in Files, try your own text and choose **Install for me**.

**Already running Beta 2?** Use the [in-place upgrade instructions](https://github.com/hayliewordsman/MapleOS/blob/v1.0.0-beta.3/docs/beta3/upgrade.md) before restarting. Back up first. The ISO installer is for clean installations.

> [!WARNING]
> **Back up before installing.** Use a disposable test machine or VM with one blank disk. A clean install can erase the selected disk. Disconnect other drives and keep recovery access available.
>
> Remove old media first. **0.8 Alpha, 1.0 Alpha and 1.0 Beta 1** can erase disks automatically and leave you without a login. Do not boot those ISOs on systems with data you need.

## Choose your download

- **x86-64** — `maplOS_v1.0.0_beta3_x86_64.iso` for Intel and AMD PCs or x86-64 VMs, including a matching Contabo VPS.
- **ARM64** — `maplOS_v1.0.0_beta3_arm64.iso` for compatible ARM64 UEFI systems. Board-specific firmware and device support vary.

GitHub limits release files to less than 2 GiB. Download all numbered parts and the matching `.iso.sha256` for one architecture into an empty folder. On Linux with GNU coreutils, run the following in that folder. For ARM64, change the filename in the first line.

```sh
iso=maplOS_v1.0.0_beta3_x86_64.iso
(
  set -eu
  if [ -f "$iso.part00" ]; then
    tail -n +2 "$iso.sha256" | sha256sum -c -
    cat "$iso".part[0-9][0-9] > "$iso"
  fi
  head -1 "$iso.sha256" | sha256sum -c -
)
```

Continue only if the **whole ISO** checks out. The checksums are unsigned. For Contabo Custom Images, provide the complete verified ISO as a direct download. Individual parts and the GitHub release page cannot boot.

## Install and sign in

1. Boot the matching ISO in UEFI mode. Wait for **Installation Summary**.
2. Open **User Creation**, choose a username and strong password, and keep administrative privileges enabled.
3. Review **Installation Destination**. Confirm the correct test disk before choosing **Begin Installation**.
4. When installation finishes, detach the ISO and boot from disk. At the text prompt, enter the username you created, then your password. Password characters stay hidden.

The x86-64 check covers an offline installation, reboot and desktop sign-in in QEMU. ARM64 testing covers the checksum and UEFI menu. Full ARM64 installation, Contabo networking and recovery still need testing. Public OTA delivery remains disabled.

[Contabo testing guide](https://github.com/hayliewordsman/MapleOS/blob/v1.0.0-beta.3/docs/contabo.md) · [Android components and licences](https://github.com/hayliewordsman/MapleOS/blob/v1.0.0-beta.3/docs/android.md)

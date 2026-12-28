maplOS 1.0 Beta 4 adds graphical sign-in, centred desktop menus and a protected work area for applications and dialogs. Notes now starts empty. Open a note and choose Delete to remove it after confirmation. Existing notes stay in place.

App Market now focuses search when it opens. Press Ctrl+F to select the field. Press Super+Enter for Terminal. Android setup reports which stage failed. Waydroid still requires kernel and display support.

**Upgrading an existing beta** — Back up your files, take a VM snapshot and keep a recovery console available. Choose **Settings → System Update → Stable and beta → Check GitHub for updates**. Check the offer says Beta 4 and matches your architecture. Select **Download and install**, approve the change, save your work and restart. If the offer cannot be verified, keep your current installation. Do not reinstall over a working VPS. [Update and recovery guide](https://github.com/hayliewordsman/MapleOS/blob/v1.0.0-beta.4/docs/updates.md)

> [!WARNING]
> **Back up before installing.** Use a disposable test machine or VM with one blank disk. A clean install can erase the selected disk. Disconnect other drives and keep recovery access available.
>
> Remove old media first. **0.8 Alpha, 1.0 Alpha and 1.0 Beta 1** can erase disks automatically and leave you without a login. Do not boot those ISOs on systems with data you need.

## Choose your download

- **x86-64** — `maplOS_v1.0.0_beta4_x86_64.iso` for Intel and AMD PCs or x86-64 VMs, including a matching Contabo VPS.
- **ARM64** — `maplOS_v1.0.0_beta4_arm64.iso` for compatible ARM64 UEFI systems. Board-specific firmware and device support vary.

GitHub limits release files to less than 2 GiB. Download all numbered parts and the matching `.iso.sha256` for one architecture into an empty folder. On Linux with GNU coreutils, run the following in that folder. For ARM64, change the filename in the first line.

```sh
iso=maplOS_v1.0.0_beta4_x86_64.iso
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
4. When installation finishes, detach the ISO and boot from disk. At the graphical sign-in screen, enter your local username, choose Continue, then type your password.

The x86-64 check covers an offline installation, reboot and desktop sign-in in QEMU. ARM64 testing covers the checksum and UEFI menu. Full ARM64 installation, Contabo networking and recovery still need testing. A signed OTA offer does not guarantee that every earlier installation can stage the update.

[Contabo testing guide](https://github.com/hayliewordsman/MapleOS/blob/v1.0.0-beta.4/docs/contabo.md) · [Android components and licences](https://github.com/hayliewordsman/MapleOS/blob/v1.0.0-beta.4/docs/android.md)

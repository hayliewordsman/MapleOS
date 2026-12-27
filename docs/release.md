The first public maplOS alpha targets testing on a spare machine or VM. Use the x86-64 ISO for a compatible Contabo VPS. The ARM64 image requires compatible UEFI firmware. Board-specific boot support is still experimental.

**Back up first.** This is an interactive installer. Selecting a disk for installation can erase its contents. The automated boot check reaches the UEFI menu. A full Contabo installation, networking, graphical login and recovery still need testing. Keep the provider console available.

- Choose `maplOS_v0.8.0_alpha.iso` for x86-64 or `maplOS_v0.8.0_alpha_arm64.iso` for ARM64.
- GitHub limits individual assets to less than 2 GiB. If the ISO is split, download every numbered part for your architecture and its matching checksum file into an empty folder. On Linux, run the following commands for x86-64. For ARM64, change the filename in the first line. For an unsplit ISO only the last check is needed.

```sh
iso=maplOS_v0.8.0_alpha.iso
if [ -f "$iso.part00" ]; then
    tail -n +2 "$iso.sha256" | sha256sum -c - &&
        cat "$iso".part[0-9][0-9] > "$iso" || exit 1
fi
head -1 "$iso.sha256" | sha256sum -c -
```

Use the verified whole ISO for installation. The checksums verify file integrity. They are unsigned.

This release includes the touch and desktop shell, Hub, Thunderbird, a Firefox profile, App Market and System Update channel controls. Thunderbird manages accounts, mail, contacts and calendars. Hub can hand a reply draft to Thunderbird for review and sending. Provider compatibility varies. The release checker is informational. No public OTA is enabled.

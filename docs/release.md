maplOS 1.0.0 alpha is for testing on a spare machine or VM. It adds on-demand Android stores, local rollback controls and fixes for clipped shadows on mapl windows. Use the x86-64 ISO for a compatible Contabo VPS. The ARM64 image requires compatible UEFI firmware. Board-specific boot support is still experimental.

**Back up first.** This is an interactive installer. Selecting a disk for installation can erase its contents. The automated boot check reaches the UEFI menu. A full Contabo installation, networking, graphical login and recovery still need testing. Keep the provider console available.

- Choose `maplOS_v1.0.0_alpha_x86_64.iso` for x86-64 or `maplOS_v1.0.0_alpha_arm64.iso` for ARM64.
- GitHub limits individual assets to less than 2 GiB. If the ISO is split, download every numbered part for your architecture and its matching checksum file into an empty folder. On Linux, run the following commands for x86-64. For ARM64, change the filename in the first line. For an unsplit ISO only the last check is needed.

```sh
iso=maplOS_v1.0.0_alpha_x86_64.iso
if [ -f "$iso.part00" ]; then
    tail -n +2 "$iso.sha256" | sha256sum -c - &&
        cat "$iso".part[0-9][0-9] > "$iso" || exit 1
fi
head -1 "$iso.sha256" | sha256sum -c -
```

Use the verified whole ISO for installation. The checksums verify file integrity. They are unsigned.

This release includes the touch and desktop shell, Hub, Thunderbird, a Firefox profile, App Market and System Update channel controls. Thunderbird manages accounts, mail, contacts and calendars. Hub can hand a reply draft to Thunderbird for review and sending. Provider compatibility varies. The release checker is informational. No public OTA is enabled.

## Testing this alpha

- App Market includes Waydroid, Vanilla Android images and installers for Aurora Store and F-Droid. Select a store and approve **Start Android**. Android needs kernel Binder support and compatible graphics. Runtime compatibility on a VPS or physical device remains unverified.
- Settings → System Update → Advanced offers rollback when a previous deployment is available. Stable rollback requires a retained stable deployment. There has been no stable release yet. Back up before testing. System settings may revert and application data migrations can be irreversible.
- See the [Contabo guide](https://github.com/hayliewordsman/MapleOS/blob/v1.0.0-alpha/docs/contabo.md) for hosting a whole ISO and testing individual updates. Check the provider's size limit before uploading.
- See [Android components and source](https://github.com/hayliewordsman/MapleOS/blob/v1.0.0-alpha/docs/android.md) for upstream projects and licences.

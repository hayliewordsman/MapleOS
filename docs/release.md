> [!CAUTION]
> **Data loss risk on x86-64 and ARM64. Do not boot this ISO on a computer or VPS with disks you need.**
> The installer can automatically erase and partition attached disks without asking, then reboot. Its configuration locks root and does not create a user. You may be unable to sign in. Earlier instructions describing interactive disk selection and account setup were incorrect.
>
> Use only a disposable VM with one new blank virtual disk, no physical disk passthrough and no other disks attached. Detach the ISO before the next boot. If installation has already started, do not run it again. Use your provider’s rescue console and backups for recovery.

maplOS 1.0 Beta 1 is a desktop tester build. Start with the [tester guide](https://github.com/hayliewordsman/MapleOS/blob/v1.0.0-beta.1/docs/beta1.md) and use a disposable VM. This build adds an update installer in Settings for future signed releases. Public OTA delivery remains disabled. Alpha users should use a new VM or the manual staging guide. Keep this media off working VPSs. The ARM64 image requires compatible UEFI firmware. Board-specific boot support is still experimental.

**Back up first.** The installer can automatically erase every attached disk. The automated boot check reaches the UEFI menu. A full Contabo installation, networking, graphical login and recovery still need testing. Keep the provider console available.

- Choose `maplOS_v1.0.0_beta1_x86_64.iso` for x86-64 or `maplOS_v1.0.0_beta1_arm64.iso` for ARM64.
- GitHub limits individual assets to less than 2 GiB. If the ISO is split, download every numbered part for your architecture and its matching checksum file into an empty folder. On Linux, run the following commands for x86-64. For ARM64, change the filename in the first line. For an unsplit ISO only the last check is needed.

```sh
iso=maplOS_v1.0.0_beta1_x86_64.iso
if [ -f "$iso.part00" ]; then
    tail -n +2 "$iso.sha256" | sha256sum -c - &&
        cat "$iso".part[0-9][0-9] > "$iso" || exit 1
fi
head -1 "$iso.sha256" | sha256sum -c -
```

Use the verified whole ISO for installation. The checksums verify file integrity. They are unsigned.

This release includes the touch and desktop shell, Hub, Thunderbird, a Firefox profile, App Market and System Update channel controls. Thunderbird manages accounts, mail, contacts and calendars. Hub can hand a reply draft to Thunderbird for review and sending. Provider compatibility varies. The install button appears only for a newer verified system image. Desktop testing is the priority. Phone and tablet work moves to v2.

## Testing Beta 1

- App Market includes Waydroid, Vanilla Android images and installers for Aurora Store and F-Droid. Select a store and approve **Start Android**. Android needs kernel Binder support and compatible graphics. Runtime compatibility on a VPS or physical device remains unverified.
- Settings → System Update → Advanced offers rollback when a previous deployment is available. Stable rollback requires a retained stable deployment. There has been no stable release yet. Back up before testing. System settings may revert and application data migrations can be irreversible.
- See the [Contabo guide](https://github.com/hayliewordsman/MapleOS/blob/v1.0.0-beta.1/docs/contabo.md) for hosting a whole ISO and testing individual updates. Check the provider's size limit before uploading.
- See [Android components and source](https://github.com/hayliewordsman/MapleOS/blob/v1.0.0-beta.1/docs/android.md) for upstream projects and licences.

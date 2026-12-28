# maplOS 1.0 Beta 1 tester guide

> [!CAUTION]
> **Data loss risk on x86-64 and ARM64. Do not boot this ISO on a computer or VPS with disks you need.**
> The installer can automatically erase and partition attached disks without asking, then reboot. Its configuration locks root and does not create a user. You may be unable to sign in. Earlier instructions describing interactive disk selection and account setup were incorrect.
>
> Use only a disposable VM with one new blank virtual disk, no physical disk passthrough and no other disks attached. Detach the ISO before the next boot. If installation has already started, do not run it again. Use your provider’s rescue console and backups for recovery.

Beta 1 is a desktop test build. The main questions are whether you can
install, sign in, use your usual apps and get back to your work after reboot.
Use a disposable UEFI virtual machine with a blank virtual disk. Keep your
main computer and accounts out of the test. Never point the installer at
a disk containing files you need.

## Get started

1. Get the [Beta 1 installer](https://github.com/hayliewordsman/MapleOS/releases/tag/v1.0.0-beta.1).
   Use x86-64 for Intel or AMD PCs and most VPSs, ARM64 for a compatible
   ARM64 UEFI guest. Verify the whole file using the release checksum.
2. As a starting test configuration, try four virtual CPUs, 8 GiB of RAM,
   a fresh 64 GiB virtual disk and a graphical console with virtio graphics.
   These are suggested test settings. Minimum requirements are unmeasured.
   Keep access to the console throughout installation.
3. Expect automatic installation and no guaranteed login. Disconnect the ISO
   before restarting. Record the last screen reached if you cannot sign in.
   Only run the following checks if you already have a working account.

## A first session

| Try this | Check |
| --- | --- |
| Launch two apps from the Dock. Switch through Overview and resize them. | Check focus, shadows, task icons and keyboard shortcuts. |
| Change the theme, create a note and restart. | Verify the theme and note are still there. |
| Use Writer with a disposable ODT or DOCX. | Save a copy, reopen it and compare formatting. |
| Visit a site in Browser. Optionally add a test mailbox to Thunderbird. | Check page loading and whether a Hub reply opens the correct Thunderbird draft for review. |
| Open System Update. Try a different channel and cancel its warning. | The selection should stay unchanged. Beta 1 starts on stable and beta for a new profile. |
| Check GitHub for updates. Look under Advanced. | No public OTA is active. Installation requires a newer verified offer. Stable rollback has no target yet. |
| Optionally launch F-Droid from App Market. | Record any Binder or graphics errors. Some VMs cannot run Waydroid. |

## Report a result

[Open a GitHub issue](https://github.com/hayliewordsman/MapleOS/issues/new)
for ordinary bugs. Include the version, CPU architecture, VM software or
device model, graphics configuration, last successful step, steps to reproduce,
expected result and observed result. Say whether the issue persists after
reboot. Report successful installations too. Redact screenshots and logs.
Never include passwords, keys, private messages, real documents or account
details. Do not post sensitive security findings in public issues.

## Limits

The automated installer check reaches the UEFI menu. Full disk installation,
Contabo networking, hardware graphics, real provider sign-in, signed public
upgrades and recovery still need independent validation. Keep backups.
There are no guarantees of third-party app compatibility. Phone and tablet
qualification, touch interfaces and mobile Office are on the v2 roadmap.

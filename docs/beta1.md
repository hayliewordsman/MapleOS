# maplOS 1.0 Beta 1 tester guide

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
3. Choose Install in the boot menu. Select only the disposable disk and create
   a local administrator. Eject the ISO after installation and boot from disk.
   At text login type the account name and password. Password input is hidden.
   The graphical session should start. Record the last screen reached if it fails.
4. In Settings → About, look for **1.0.0-beta.1**. Take a VM snapshot before
   testing recovery or app compatibility. An ISO installation can erase a disk.
   The [Contabo lab](contabo.md) explains manual staging for an existing alpha.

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

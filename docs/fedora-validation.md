# maplOS 0.6 validation

The v0.6 source milestone combines the 0.6 shell with Fedora 44 bootc.
Use a fresh VM and separate test storage for each target. Do not install
a test image over data you need. The Fedora deployment test and the
installer build are independent. An ISO that passes the boot catalogue check
still needs to go through setup on its target.

## Session and recovery

In a Fedora 44 x86-64 QEMU run, systemd started greetd on the first virtual
terminal. Signing in with a temporary unprivileged account opened Sway and
the maplOS desktop. Super+L locked the screen. The account password restored
the same Notes session. Super+Shift+E returned to the login prompt.

That run used a directly loaded kernel with a temporary writable overlay,
software-emulated graphics and SELinux disabled in the disposable guest.
It tested the PAM login path separately from installation, SELinux enforcement
and bootloader selection. No guest account or password is in the image recipe.
Beta 4 starts a dedicated graphical maplOS greeter on VT1. Enter your local
username and then your password. The unprivileged greeter asks greetd to
authenticate through PAM before launching the desktop. Ctrl+Alt+F3 opens a
text console for recovery. Super+L in the desktop still uses swaylock.
.

To repeat the shell tests on a Linux host with [Sway and Qt](../image/atomic/README.md),
run the following as an ordinary user.

```sh
make session-build
make restart-test
make docking-test
```

The restart test runs a fresh Sway compositor, simulates an abrupt failure
after opening a saved note and checks the draft and cursor in a second
process. The supervisor allows two restarts after short failures, then exits
Sway to return to the greeter. A normal exit ends the session immediately.
A crash can still lose edits inside the 400 ms autosave interval.

## Installer candidates

Earlier [native installer builds](https://github.com/hayliewordsman/MapleOS/actions/runs/51678508407)
passed checksum verification and advertised bootable UEFI entries. The
[read-only boot tests](https://github.com/hayliewordsman/MapleOS/actions/runs/51680432883)
downloaded each archive, checked its ISO, and reached the Fedora Linux 44
installer menu with QEMU networking disabled and no target disk. The media
test stops at that menu before installation. That earlier run used Fedora
branding. GitHub retains these development ISOs for one day.

| Platform | SHA-256 of the downloaded GitHub ZIP |
| --- | --- |
| x86-64 | `343a5dcdd813f643792f6f9f52d853d9e0514bea76aadcd6efbfdd4a648b66a6` |
| ARM64 | `4c581a3cd6a48d5c70016dc37e50f136c5eb61b628678070bf517dc8cf2a3165` |

These hashes apply to that run only. Inside the unpacked directory,
`SHA256SUMS` covers the ISO. The two native builds reported three bootc
lint warnings about runtime files, logs and missing tmpfiles entries.
Resolve those before production distribution.

The [installer workflow](../.github/workflows/installer.yml) builds natively
on x86-64 and ARM64. On a disposable Linux builder with rootful Podman, GNU
Make, Python 3, xorriso, cpio, mtools, isomd5sum and space for a second ISO,
use `sudo make atomic-installer`. This
runs the Fedora bootc recipe followed by the privileged bootc image builder.
The branding step adds a GTK product image with the mapl leaf, header
wordmark and palette. It edits GRUB menu captions, retains the Fedora
volume label used to locate stage 2, and regenerates the media check.
CI boots each candidate to its UEFI menu before upload. Check the actual
Anaconda language and disk selection pages separately. Confirm that the
wordmark appears at the top right, storage warnings remain legible, and
the installed text console shows the maplOS banner.

The builder needs access to the host's Podman storage. Only use a trusted
builder. Set MAPL_BUILDER to a reviewed image digest for reproducible tests.
The output directory under `out/installer-*` records the image IDs and the
ISO checksum. Verification with `sha256sum -c SHA256SUMS` checks for damage.
It does not establish a release signature.

For acceptance, boot the ISO with UEFI, use a blank virtual disk, choose
encrypted storage and create an administrator with a strong password. Keep
the recovery material outside the guest. Eject the ISO before the next boot.
Confirm `getenforce` reports Enforcing, `lsblk -f` shows the intended LUKS
volume, and `bootc status` identifies the expected OS. If the installer
does not offer these choices, record a failure. Never rely on an assumed
default account. Test on the [Orange Pi 5 Max](compute.md) separately. Generic ARM64
UEFI boot cannot establish compatibility with its firmware and peripherals.

## Installed system test

The [deployment workflow](../.github/workflows/atomic.yml) uses a separate
test-only image layer, fresh sparse files, QEMU and UEFI firmware (OVMF on
x86-64 or AAVMF on ARM64). A temporary root SSH
key, signing key and loopback registry live only on the disposable runner.
The installer trusts the local image store during the initial import. The
guest update policy rejects unapproved sources and requires a signature for
the test repository. Never distribute the test layer or its disk.

1. Boot deployment A and check the active greeter and bootc status. Use
   a separate 256 MiB virtio disk with a dedicated serial for /var/home.
   Format it as LUKS2 once. The runner feeds a random key over SSH on each
   boot. Create a user and test values in the Notes and shortcut settings
   files. This isolates the encrypted filesystem test from the UI and
   installer. It does not provide unattended unlock on a real device.
2. Offer B without a signature and require a signature rejection. Sign the
   manifest and verify it against the disposable public key.
3. Interrupt the download-only update client and confirm A and its data
   survive a restart. Complete a signed download without applying it.
   On x86-64, shut down once more and confirm A still boots. A clean
   shutdown after interrupting the client does not simulate power loss.
4. Queue the update. On ARM64, activate the downloaded deployment and
   check the OSTree finalizer explicitly before shutdown. On x86-64 let
   the normal shutdown sequence finalize it. Stop the registry and
   signature service. Boot B and check both markers.
5. Run `bootc rollback`, power down and boot A. Check the markers again.

### Verified results

The [installed VM tests](https://github.com/hayliewordsman/MapleOS/actions/runs/51808355326)
passed on x86-64 and ARM64. Both rejected the unsigned image, recovered from
an interrupted update command, booted the signed update and rolled back
without access to the registry. Each boot reopened the encrypted home
volume and verified the note and shortcut test values. The test exercises
bootc installation directly, independently of Anaconda's interactive setup.

| Architecture | Boot sequence | Update finalization |
| --- | --- | --- |
| x86-64 | A, A, A, B, A | Normal shutdown |
| ARM64 | A, A, B, A | Explicit OSTree finalization before shutdown |

In an [earlier ARM64 run](https://github.com/hayliewordsman/MapleOS/actions/runs/51682520826),
the update was queued but the old deployment returned after shutdown. In
the passing test, a temporary systemd override in the guest allowed 30
minutes for finalization. The service took over 18 minutes under emulation.
This test-only change does not ship in the image. Validate the normal
shutdown path on ARM64 hardware before treating updates as release-ready.

## Recovery on a configured test system

Check `bootc status` first. Before upgrading, identify the booted digest,
the expected repository and a known-good rollback entry. Back up the user
data separately. Use a system with an authenticated image source and the
correct trust policy. The [0.6 ISO has no public maplOS update channel](updates.md).

- Use `sudo bootc upgrade --download-only` to prepare an update. Inspect
  `bootc status` and confirm the origin. Use `sudo bootc upgrade --from-downloaded`
  to queue it, then reboot. Check the new digest and previous deployment.
- If a deployment starts but fails checks, verify the rollback entry and
  run `sudo bootc rollback`. Reboot and verify the booted digest, the
  active session and the saved data. Stop any external automatic rollout
  until the failing update has been withdrawn.
- If the new deployment does not boot, choose the earlier deployment in
  the UEFI bootloader menu. Inspect `bootc status` from that boot before
  changing the default. Do not run a second rollback blindly.

## Production release checks

Before production distribution, repeat the installed workflow on both architectures against
a signed release channel with a documented key rotation policy. Simulate power loss during
transfer and staging in separate VMs. Verify startup and retry with the
original user data. Test an invalid signature as well as a missing one.
Boot the previous deployment from the boot menu with networking disconnected
and the newer deployment unavailable. Verify encrypted storage can be
unlocked with the recovery material. Rollback changes the OS deployment.
Keep backups for user data and test application migration separately.

On reference hardware, record the board, firmware, graphics stack, display
outputs, speaker and microphone, suspend and wake, and a complete dock and
undock cycle. The compositor tests use virtual outputs and the Music test
uses a decoder without physical audio.

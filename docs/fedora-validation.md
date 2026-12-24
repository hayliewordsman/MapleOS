# maplOS 0.6 development checks

The development branch combines the 0.5.1 shell with Fedora 44 bootc.
Use a fresh VM and separate test storage for each target. Do not install
a development image over data you need. The Fedora deployment test and the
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
The text greeter uses agreety. The Qt login and lock designs remain previews.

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

Both [native installer builds](https://github.com/hayliewordsman/MapleOS/actions/runs/51678508407)
passed checksum verification and advertised bootable UEFI entries. The
[read-only boot tests](https://github.com/hayliewordsman/MapleOS/actions/runs/51680432883)
downloaded each archive, checked its ISO, and reached the Fedora Linux 44
installer menu with QEMU networking disabled and no target disk. The media
test stops at that menu before installation. The initial screen uses Fedora
branding. GitHub retains these development ISOs for one day.

| Platform | SHA-256 of the downloaded GitHub ZIP |
| --- | --- |
| x86-64 | `343a5dcdd813f643792f6f9f52d853d9e0514bea76aadcd6efbfdd4a648b66a6` |
| ARM64 | `4c581a3cd6a48d5c70016dc37e50f136c5eb61b628678070bf517dc8cf2a3165` |

These hashes apply to that run only. Inside the unpacked directory,
`SHA256SUMS` covers the ISO. The two native builds reported three bootc
lint warnings about runtime files, logs and missing tmpfiles entries.
Resolve those before distributing a release.

The [installer workflow](../.github/workflows/installer.yml) builds natively
on x86-64 and ARM64. On a disposable Linux builder with rootful Podman, GNU
Make and enough disk for the images, use `sudo make atomic-installer`. This
runs the Fedora bootc recipe followed by the privileged bootc image builder.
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
default account. Test on the proposed RK3588 board separately. Generic ARM64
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
   survive a restart. Then complete a download without applying it. Shut down
   and confirm A still boots. Neither shutdown simulates sudden power loss.
4. Stage the upgrade and shut down. Stop the registry and signature service.
   Boot B and check both markers.
5. Run `bootc rollback`, power down and boot A. Check the markers again.

The [first x86-64 installed run](https://github.com/hayliewordsman/MapleOS/actions/runs/51675779627)
passed the signature, download-only, upgrade and offline rollback checks
with an unencrypted test home. The [extended run](https://github.com/hayliewordsman/MapleOS/actions/runs/51677038013)
passed five x86-64 boots, including a timed interruption of the download-only
client, a subsequent signed update and offline rollback. The test reopened
a LUKS2 home disk and verified the draft and shortcut at each stage. The
same run installed the ARM64 system to disk but failed to start the QEMU
network device because its optional boot ROM was unavailable. The
[follow-up](https://github.com/hayliewordsman/MapleOS/actions/runs/51678354500)
booted the system disk, unlocked the LUKS volume and rejected an unsigned
update on ARM64. Its second SSH handshake timed out under emulation. The
[repeat run](https://github.com/hayliewordsman/MapleOS/actions/runs/51682520826)
uses a separate SSH control connection per boot and a longer handshake
timeout.

## Recovery on a configured test system

Check `bootc status` first. Before upgrading, identify the booted digest,
the expected repository and a known-good rollback entry. Back up the user
data separately. Use a system with an authenticated image source and the
correct trust policy. The development ISO has no public maplOS update channel.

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

## Release checks

Before release, repeat the installed workflow on both architectures against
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

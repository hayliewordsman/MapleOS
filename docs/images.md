# MapleOS 0.1 development images

These ISOs boot to a temporary root console in QEMU. Use a disposable VM.
There is no login, persistent disk, network adapter, installer, Android runtime
or graphical desktop. The [Hub preview](shell.md) runs separately on the host.

## Download and run

Download the archive matching the guest architecture from a successful
[VM images run](https://github.com/hayliewordsman/MapleOS/actions/workflows/images.yml).
Extract the ISO and its checksum into `out/` in the checkout. Artifacts expire
after 14 days. Rebuild locally or dispatch the workflow to regenerate them.

On an Ubuntu 24.04 x86-64 host with Make and Python 3, install
`qemu-system-x86` for x86-64 or `qemu-system-arm` and `qemu-efi-aarch64`
for ARM64. The ARM launcher accepts an alternative firmware path via
`ARM_FIRMWARE`. From the repository root, choose the matching target.

```sh
(cd out && sha256sum -c *.iso.sha256)
make run ARCH=x86_64
# Or use the ARM64 ISO
make run ARCH=aarch64
```

The console prints the kernel and architecture, then runs the C++ layout
checks. At the prompt, try `cat /etc/os-release`, `uname -m` and `/maple-test`.
Type `exit` to power off. All changes in the guest disappear.

## Build and verify

For both targets on Ubuntu 24.04 x86-64, install the following build and test tools.

```sh
sudo apt-get install make g++ g++-aarch64-linux-gnu cpio xorriso curl python3 qemu-system-x86 qemu-system-arm qemu-efi-aarch64
make image ARCH=x86_64
make smoke ARCH=x86_64
make image ARCH=aarch64
make smoke ARCH=aarch64
```

The build uses checksum-pinned Alpine Linux 3.23.8 virtual media, its kernel,
boot loaders and BusyBox initramfs. The original volume label remains for EFI
discovery. A second archive adds MapleOS init, system identification and a
statically linked target build of the policy tests. No loop mounts are required.
A checksum failure stops the build. Check the download in `build/cache/`
against the upstream release before retrying.

The smoke test uses software CPU emulation and boots the ISO via BIOS on x86-64
or UEFI on ARM64. It requires successful target tests, a working serial shell,
the MapleOS identifier and shutdown. This verifies early boot independently
of the planned Fedora Atomic deployment and recovery work. Review component
licenses and corresponding source obligations before redistributing images.

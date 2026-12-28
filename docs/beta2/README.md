# maplOS 1.0 Beta 2 installer checks

Use the [Beta 2 downloads](https://github.com/hayliewordsman/MapleOS/releases/tag/v1.0.0-beta.2) and [verification instructions](../release.md). Public OTA delivery remains disabled.

> [!CAUTION]
> The released 0.8 alpha, 1.0 alpha and 1.0 Beta 1 media can erase disks without
> confirmation and leave you without a login. This affects x86-64 and ARM64.
> Detach old installation media before rebooting. A change on this branch
> cannot repair a downloaded ISO or create an account on an installed system.

## If Beta 1 boots to a login you never set up

A maplOS banner and a `fedora login` prompt mean the system reached the text
greeter. There is no shared password. On a disposable Contabo test VPS you
can reinstall with the verified Beta 2 ISO. There is no
need to recover an empty test installation first.

If anything matters on that disk, stop and use the provider’s rescue
environment to copy it elsewhere before reinstalling. Verify the backup
independently. Treat a Custom Images reinstall as a disk replacement.
Keep any other volumes disconnected. A clean install cannot preserve an
existing deployment for rollback.

## Screenshots from the installed VM

The [Beta 2 build and VM checks](https://github.com/hayliewordsman/MapleOS/actions/runs/52296381018)
passed at [2bb16e0](https://github.com/hayliewordsman/MapleOS/commit/2bb16e00f8469a0a1213e49be84a065aa0b7d7e9).
The x86-64 guest completed installation offline, rebooted without the ISO and
signed in with the account created during setup. ARM64 passed the build,
media checksum and UEFI menu checks only. These are x86-64 screen captures.
Select a picture for the full resolution.

| Boot menu | Installation summary |
| --- | --- |
| [![maplOS Beta 2 UEFI menu](menu.png)](menu.png) | [![Setup waiting for disk and account choices](summary.png)](summary.png) |
| **Create User** | **Installation progress** |
| [![Administrator and password options](account.png)](account.png) | [![Dark mapl installer with leaf and wordmark](progress.png)](progress.png) |
| **First login** | **Desktop after sign-in** |
| [![Local sign-in at the maplos prompt](login.png)](login.png) | [![Hub and Notes open on the desktop](desktop.png)](desktop.png) |

## What to check on Beta 2

Use a disposable VM with a single new virtual disk. Keep a console open.

1. The boot menu, setup and progress pages should identify maplOS. The
   installer should wait on the installation summary. Stop if it starts
   writing immediately.
2. In **User Creation**, choose a local username and a strong password.
   Confirm that the summary shows an administrator. Save the username and
   password somewhere safe.
3. In **Installation Destination**, review the selected test disk and the
   partitioning plan. Only choose **Begin Installation** if you are prepared
   to erase that disk.
4. Once installation finishes, detach the ISO and boot from disk. Enter the
   local username at the text login and press Enter. Type the password and
   press Enter again. No characters appear while you type it.
5. Check that the desktop, Overview and Hub appear. Verify networking and
   sign in again after a second restart before setting up any services.

## What the automation covers

The [installer workflow](../../.github/workflows/installer.yml) builds native
x86-64 and ARM64 media and checks both UEFI menus. The x86-64 test uses
a new 40 GiB sparse disk and no network. It checks for zero allocated disk
blocks before confirming installation. It uses the graphical setup controls
and a random password that is discarded with the VM. It then boots from
the installed disk without the ISO and looks for the signed-in desktop.

The [faster rehearsal](../../.github/workflows/installer-check.yml) replaces
the installer runtime on a checksum-verified copy of the x86-64 Beta 1
media. Its installed operating system is still Beta 1. It cannot verify the
new installed system's boot branding or hostname.

Neither run tests Contabo networking, recovery, disk replacement on an
existing VPS or the full ARM64 installation. Fedora remains the upstream
base and is identified in the open source acknowledgements. Internal EFI
paths, package identifiers and media labels may still reference Fedora.

# Android apps on maplOS

## Beta 6 development

App Market starts Waydroid on demand. The bundled APKs are offline
installers. The first Android boot can take several minutes on a VM.
App Market allows up to 150 seconds for app discovery when starting a
session and retries individual timeouts. It checks for a visible window
and offers **Retry inside Android** if it cannot detect a separate one.
This opens the full Waydroid interface and retries the selected store.

On Beta 5, open Terminal in the graphical session and run each line separately.

```sh
waydroid status
waydroid app list | grep -i aurora
```

A running session with a frozen container can be idle. Listing apps wakes it
temporarily. If the list includes `com.aurora.store`, try
`waydroid app launch com.aurora.store`. If there is no window, run
`waydroid show-full-ui` and drag up from the bottom of Android Home to
see all apps. Test Files as a comparison. A visible Android desktop alone
does not establish that the store launched or has network access.

## 1.0 alpha

The Fedora build includes Waydroid, offline Vanilla Android system and vendor
images for the host architecture, F-Droid 2.0.3 and Aurora Store 4.8.4.
The [bundle builder](../image/atomic/android_bundle.py) verifies each download
against its pinned SHA-256 value. Missing or mismatched files fail the build.
The existing 0.8 release and standalone shell archive do not contain these payloads.

Open App Market, choose a store and confirm **Start Android**. A system
administrator authorizes the first container start. The helper initializes
Waydroid from `/usr/share/waydroid-extra/images` on a fresh installation.
It leaves existing configurations intact. The session starts as the current
user. The selected APK installs only if the package is missing. App Market
checks for the package before requesting launch. The other store remains
available independently. Store catalogues and app downloads require network
access. The image includes no Google account, Play Store, microG or ARM translation.

App Market checks the runtime, setup helper, Android system and vendor images,
and each store installer separately. A missing file affects the indicated
installation. It tells us nothing about whether the hardware can run Android.
The complete bundle shows **Android · Included with maplOS**.

Beta 4 checks for Binder before requesting administrator approval. The
maplOS prompt uses the system Polkit agent. Cancellation, denied approval,
initialisation failure, a failed container service, session startup, store
installation and app launch have separate messages. An interrupted first
setup can be retried without deleting the Android profile.

Waydroid requires Android Binder support and compatible graphics. A desktop
session on a VPS cannot demonstrate physical GPU compatibility. No SELinux
relaxation or automatic store login is part of setup. Verify operation on
installed Fedora systems, including offline first launch, startup time,
profile isolation, storage use and access after a system upgrade.

For diagnostics, open Terminal with Super+Enter in Beta 4. If Terminal
will not open, use Ctrl+Alt+F3 in the VM console, sign in with the local
account, and run these read-only checks. Ctrl+Alt+F1 returns to the desktop.

```sh
systemctl status waydroid-container --no-pager
journalctl -b -u waydroid-container --no-pager -n 40
grep -w binder /proc/filesystems
modinfo binder_linux
ls -l /dev/dri
```

An unloaded module may be available even when the filesystem check is
empty. A missing render node can select software rendering. Run
`waydroid status` in a terminal inside the desktop to check that user's
graphical session. Review logs for personal details before sharing.

The pinned [Waydroid system](https://ota.waydro.id/system) and
[vendor](https://ota.waydro.id/vendor) archives and the two APKs are build
inputs. Review every refresh against upstream metadata for both architectures.
Preinstalled images rely on OS updates for Android security fixes.

## Upstream sources and licences

The image includes unmodified Android components. The
[build recipe](../image/atomic/android_bundle.py) pins the binary versions
and hashes used on each architecture.

- [F-Droid 2.0.3 source and licence](https://f-droid.org/repo/org.fdroid.fdroid_2000053_src.tar.gz)
  and [Aurora Store 4.8.4 source and licences](https://f-droid.org/repo/com.aurora.store_76_src.tar.gz)
  come from F-Droid. Older files may move to the [archive](https://f-droid.org/archive/).
- [Waydroid](https://github.com/waydroid/waydroid) is distributed under the
  [GNU GPL v3](https://github.com/waydroid/waydroid/blob/main/LICENSE).
  See the [Fedora package sources](https://src.fedoraproject.org/rpms/waydroid).
- The Android system (20260927 Vanilla) and vendor (20261022 Mainline) builds
  use [LineageOS 20](https://github.com/LineageOS/android/tree/lineage-20.0)
  and [Waydroid manifests and patches](https://github.com/waydroid/android_vendor_waydroid/tree/lineage-20).
  See the [image build instructions](https://docs.waydro.id/development/compile-waydroid-lineage-os-based-images)
  and [Android component licensing](https://source.android.com/docs/setup/about/licenses).
  Individual components retain their upstream licences.

## Compatibility goals

Our first [app compatibility goal](compatibility.md) is to launch Android apps
from the MapleOS grid in individual desktop windows alongside native apps.
Use the phone layout when undocked and uninstall from Settings.

## Runtime policy

1. Offer an optional [Waydroid](https://waydro.id/) runtime on supported
   hardware. Prioritize ARM64 for Keys. Verify Binder, GPU acceleration and audio.
   Keep the runtime stopped until the user enables it.
2. Provide [F-Droid](https://f-droid.org/) and [Aurora Store](https://auroraoss.com/)
   as distinct sources. Initially hand installation to the chosen client.
   Record package name, installer and signing identity for updates.
3. Offer [microG](https://microg.org/) for apps that need supported Play
   Services APIs. Limit signature spoofing to approved components. Keep Google
   device registration and cloud messaging off until users opt in.
4. Export app launchers and bridge notifications. Share only explicitly
   selected files with Android. Never mount the user's entire home directory.

Waydroid shares the host kernel. Review container privileges and host bridges
before distributing an image. Track Android security patches separately from
host updates. Review redistribution rights and service terms for each client.
Aurora Store access can change, and microG cannot guarantee Play Integrity,
banking, payment or DRM compatibility. ARM-only native libraries also need a
separate compatibility decision on x86-64.

## First multi-window test

On a disposable Waydroid installation with a running Android session, record
the current setting and enable [desktop integration](https://docs.waydro.id/usage/waydroid-prop-options).

```sh
waydroid prop get persist.waydroid.multi_windows
waydroid prop set persist.waydroid.multi_windows true
```

Restart the Android session to apply the change. Use
[`waydroid app list` and `waydroid app launch PACKAGE`](https://docs.waydro.id/usage/install-and-run-android-applications)
to launch a resizable app and a portrait-only app separately. Inspect
`swaymsg -t get_tree` for distinct windows alongside Notes. Check focus, move,
resize, modal dialogs and closing one app while the other remains usable.
Record the image, package versions, CPU ABI and any activity restarts.
Restore the original property and restart the session after testing.

## Acceptance tests

- Skip setup and confirm native apps work without starting Android.
- With no Google account, install an open-source app from F-Droid, launch it
  from the shell and verify that uninstalling it removes its launcher.
- Simulate an unavailable Aurora Store and confirm F-Droid still works.
- Verify dark and light app themes, pointer scrolling, keyboard input and
  scaling on both displays. Unplug mid-edit, reconnect twice and check
  draft, selection and focus. Record apps that lose state or need relaunch.
- Open an Android notification in Hub and verify it focuses the correct
  task. Check that dismissal syncs without duplicate alerts.
- Reject an update from an unrelated signer. Verify a normal same-source update.
- Deny a file request, then grant a single document and check that adjacent
  files remain inaccessible.
- Test notification delivery while suspended with messaging enabled. Record
  wake-ups and battery usage. Repeat with the runtime stopped.

## Live two-app test for 0.5-dev

Use a dedicated Sway session with Maple Notes visible, GPU support, working
Binder, Waydroid and two installed apps compatible with the host ABI. Enable
multi-window mode with `waydroid prop set persist.waydroid.multi_windows true`
and restart the Waydroid session. Close both test apps. Substitute their
actual package names below.

```sh
make android-test ANDROID_PACKAGES='org.example.one org.example.two'
```

The test checks prerequisites, launches the packages, waits for distinct
Sway IDs, switches focus to each and requires both windows and Notes to
remain visible. It leaves them open for manual Dock, Hub, text input, audio
and docking checks. Record the runtime, ABI, app versions and observed IDs.
A missing prerequisite fails the test. The 0.5 development host lacked
Binder and Waydroid, so the Qt window studies only exercise shell behavior.

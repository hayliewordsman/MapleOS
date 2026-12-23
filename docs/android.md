# Android apps on MapleOS

Our first [app compatibility goal](compatibility.md) is to launch Android apps
from the MapleOS grid in individual desktop windows alongside native apps.
Use the phone layout when undocked and uninstall from Settings. No Android
image, store clients or Google services are bundled in this checkout.

## First implementation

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

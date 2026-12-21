# Android apps on MapleOS

The goal is to install an Android app from MapleOS, launch it from the same
app grid as a native app and uninstall it from Settings. No Android image,
store clients or Google services are bundled in this checkout.

## First implementation

1. Offer an optional [Waydroid](https://waydro.id/) runtime on supported
   hardware. Start with ARM64 and verify Binder, GPU acceleration and audio.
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

## Acceptance tests

- Skip setup and confirm native apps work without starting Android.
- With no Google account, install an open-source app from F-Droid, launch it
  from the shell and verify that uninstalling it removes its launcher.
- Simulate an unavailable Aurora Store and confirm F-Droid still works.
- Reject an update from an unrelated signer. Verify a normal same-source update.
- Deny a file request, then grant a single document and check that adjacent
  files remain inaccessible.
- Test notification delivery while suspended with messaging enabled. Record
  wake-ups and battery usage. Repeat with the runtime stopped.

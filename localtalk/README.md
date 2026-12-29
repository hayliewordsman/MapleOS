# localtalk for inmates

A standalone Android 4.2.2 (API 17) application. No Google Play services,
root access, internet account, or changes to the maplOS shell are required.
The APK and debug key stay outside Git. There is no release workflow.

## Updating from 0.1

Install 0.2 (version code 2) directly over 0.1. Keep app data intact.
Android requires the same package and signing key. If Android rejects
the signature, obtain the correctly signed update before continuing.
Uninstalling removes private messages and attachments.

The database upgrade adds local pins and deleted message IDs. It keeps
message rows, pending sends, profile, device identity and files. Both
versions use the same `localtalk/1` protocol. The host and participants
can update independently. Avoid downgrading the upgraded database.

## Use a trusted local network

1. Start the password-protected NetShare+ network on one tablet. Install
   Localtalk on each tablet. Set a display name on each device.
2. On the NetShare+ tablet check **this tablet hosts NetShare+**. Keep the
   host app running. Check **profile & network** in the hamburger menu for
   the host's local addresses.
3. Join that SSID in Android Wi-Fi settings on the other tablets. In
   Localtalk confirm the host IPv4 address. The suggested value comes from
   DHCP with a fallback of 192.168.49.1. Use the host's address on the
   shared Wi-Fi network, not a proxy port or an upstream router address.
4. Open **new chat**. Active users appear first, followed by previously
   discovered offline users. The six-character suffix distinguishes devices
   using the same name. Open a chat to queue messages even while offline.
   Both devices and the relay must be connected at the same time to deliver.
5. Scroll through the conversation and tap the down arrow to return to
   the newest message. Hold a bubble to copy, pin or delete it. The **pins**
   button lists local pins. Deleting removes only your tablet’s copy. Deleting
   a pending message removes the queued send, but a transfer already in
   progress may still arrive.
6. Tap a text message to copy its source to Android’s clipboard. Drag across
   the composer to select a range or hold to select a word. **copy** uses
   the selection or the entire draft. **paste** replaces the selection or
   inserts at the cursor. Other apps can read clipboard contents. The
   formatting buttons wrap a selection in `**bold**`, `*italic*` or
   `__underline__` markers.
7. Tap **+** for files up to 32 MiB each. Tap the contact header to browse
   attachments. Opening and picking files requires compatible Android viewers
   and file pickers. Attachments use text cards to avoid decoding media.
   From ES File Explorer, select files, choose Share and Localtalk, pick a
   contact and confirm **send**. Up to 32 files can be shared at once.
8. Open **app settings** in the left drawer to manage notifications and set
   a 4–6 digit PIN. The PIN locks the interface when leaving, including
   Home, opening a viewer or choosing files. Keep the PIN safe. There is
   no recovery feature. The service can still receive messages while locked.
   Notifications show only the unread count. Local delivery needs a running
   service and a connection to the host. No external push provider is used.

The host relays TCP port 41752. Client-to-client routing, broadcast discovery
and internet forwarding are unnecessary. A network that blocks direct TCP to
the host or only permits an HTTP proxy cannot carry this protocol. The app
doesn't configure NetShare+. Host mode listens on all interfaces. Use **go
offline** before changing networks. Android can stop the background service
under memory pressure. Reopen the app to resume.

**Privacy:** The PIN protects the interface. Traffic and the local database are unencrypted. Network members
can join without app authentication. The host can read or alter traffic.
Display names and installation IDs do not prove identity. Use only with
trusted participants and non-sensitive content. Local history and attachments
stay in app-private storage until deleted or the app data is removed.
Deleted incoming message IDs are retained to suppress duplicate deliveries.
External viewers get temporary access to individual opened files.

## Build and test

Use JDK 17, Android SDK Platform 17 and Build Tools 34.0.0 on Linux.
Set ANDROID_HOME and run `./build.sh` here. Alternatively set BUILD_TOOLS
and ANDROID_JAR to absolute paths. ECJ may point to an Eclipse compiler JAR.
The script generates a local debug key on first use, builds
`build/localtalk.apk` and checks Android 4.2 signature compatibility.
Retain the same local key for test updates. Do not distribute the key.
Check both APKs with `test/check-update.sh path/to/old.apk build/localtalk.apk`.

Run the standalone three-tablet protocol test with the relay port free:

```sh
mkdir -p build/test
javac -d build/test src/org/mapl/localtalk/Relay.java test/RelayTest.java
java -Xmx8m -cp build/test org.mapl.localtalk.RelayTest
```

For JP5S validation, connect three tablets, switch between recipients,
rotate with a draft, queue offline, restart, reconnect and check for
duplicates and pending → delivered → seen. Transfer a picture, a video and
a document, and check both header galleries. Sample
`adb shell dumpsys meminfo org.mapl.localtalk` on the host and clients
while idle, scrolling, and transferring files. Compare TOTAL PSS with the
10 MiB goal. The desktop test heap limit does not measure Android memory.

The static DM Sans instances (300/400/500) and Fraunces (600) are from
MapleOS shell/MapleUI/fonts, with their licenses in assets. The leaf comes
from logos/maple-logomark.svg on brand/dark-mapl at 298c1ee. The launcher
art combines that leaf with the MapleUI Wi-Fi indicator (Lucide, ISC).
See art/localtalk.svg and art/Lucide-LICENSE.txt.

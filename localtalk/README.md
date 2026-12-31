# localtalk

A standalone Android 4.2.2 (API 17) application. No Google Play services,
root access, internet account, or changes to the maplOS shell are required.
The APK and debug key stay outside Git. There is no release workflow.

## Updating from 0.1 through 0.4

Install 0.5 (version code 5) over the existing installation. Keep app data intact.
Android requires the same package and signing key. If Android rejects
the signature, obtain the correctly signed update before continuing.
Uninstalling removes private messages and attachments.

The package stays `org.mapl.localtalk`. Version 0.5 adds a photo table to the existing database from
0.2 through 0.4 and retains the 0.1 migration. Existing conversations, pending sends,
profile, PIN and files stay in place. Messages, attachments and receipts
use `localtalk/1` across all five versions. Hosts can update independently.

Typing indicators need 0.3 or later on both tablets and the host. The sender polls
with the intended contact ID for a few seconds after editing. Drafts stay
on the sender's device. The host returns the typing flag only to that contact
and expires stale signals within five seconds of the last update. An older
host falls back to ordinary presence without indicators. Presence polling
continues during uploads and retries temporary failures.

## New in 0.5

- In **profile & network**, choose a photo, drag to frame it, adjust the zoom
  and tap **use photo**, then **save & connect**. Only a 96 × 96 JPEG is shared.
  Everyone on the network with a compatible client can see and retain it.
  Removal is shared when devices next connect to a compatible host.
  Photo exchange needs 0.5 or later on both devices and the host. The optional
  roster request falls back to typing indicators or basic presence on older hosts.
- Audio previews keep the title, artist and cover together in a bounded cache.
  The player strips trailing Rockchip `rkutf8` markers from displayed tags.
- **Clear cache** now deletes local attachments after confirmation. Save
  anything you want to keep to Downloads first.

## New in 0.4

- Tap a picture or video to open it full screen. Use the top left arrow to
  return, or the three dots at the top right for the same actions as a long
  press. The video timeline and playback controls are at the bottom.
- Tap an audio card to play or pause. The square cover, title and artist come
  from embedded tags when available. Audio and video never start from
  scrolling or loading a preview. Playback stops when you leave the app.
  Supported formats depend on the tablet’s Android codecs.
- Hold any message and choose **reply**. Send a text response or cancel the
  quote. Tap a quote to find the original in the chat. Earlier clients receive
  the excerpt and response as plain text. An excerpt is part of the reply
  and may remain after the original is deleted.
- Double-tap a word or hold to select it, then drag the two handles to adjust
  the range. These controls use Localtalk’s own selection interface.
- Turn on **dark mapl** in **app settings** to use the dark MapleUI palette.
  The preference stays on this device.

## Finding attachments

Localtalk writes sent and received attachments directly to the primary
external app folder, normally
`/sdcard/Android/data/org.mapl.localtalk/files/attachments/`. Filenames there
are IDs used by chat history. Avoid renaming or removing them. The PIN cannot
protect files on shared storage from other apps. The chat database remains
internal. Actual storage partitions depend on the device.

Older files and files received while the card is unavailable use the internal
files directory, normally `/data/data/org.mapl.localtalk/files/`. In **app
settings**, **move internal files to SD card** verifies each copy before
removing the internal original. **Clear cache** permanently removes attachment
files from both locations, including orphaned copies. Pending sends and
active writes are protected. The chat keeps a placeholder for each cleared
attachment. Profile photos, exported copies and other devices are unaffected.
Localtalk does not re-download missing files. If the card is unavailable,
run the action again after mounting it.

Long-press any attachment, including one from an old
chat, and choose **save to downloads**. On the primary shared storage the
destination is usually `/sdcard/Download/localtalk/`. The first save creates
the folder. A numbered suffix avoids overwriting another file.

Enable **save new files to downloads** in **app settings** to copy new sent
and received files there automatically. This is off by default. Public copies
are readable outside the PIN lock and remain after deleting a message or
uninstalling. Tap an APK and confirm to export a copy and open the standard
Android installer. The OS still controls installation. Only open packages
from sources you trust. Opening an APK requires writable shared storage.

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
   the composer to select a range or double-tap to select a word. **copy** uses
   the selection or the entire draft. **paste** replaces the selection or
   inserts at the cursor. Other apps can read clipboard contents. The
   formatting buttons wrap a selection in `**bold**`, `*italic*` or
   `__underline__` markers. Apply bold and italic to the same selection for
   `***both***`. Suggestions and autocorrection follow the keyboard settings.
7. Tap **+** for files up to 32 MiB each. Tap the contact header to browse
   attachments. Photos and videos show sampled previews.
   Documents and file picking use compatible Android apps.
   From ES File Explorer, select files, choose Share and Localtalk, pick a
   contact and confirm **send**. Up to 32 files can be shared at once.
8. Open **app settings** in the left drawer to manage notifications and set
   a 4–6 digit PIN. The PIN locks the interface when leaving, including
   Home, opening an external viewer or choosing files. Keep the PIN safe. There is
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
trusted participants and non-sensitive content. Chat history remains in the private database.
SD-card attachments and exported files may be accessible to other apps.
Deleted incoming message IDs are retained to suppress duplicate deliveries.
For ordinary files the app grants the viewer read access to the selected attachment.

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
javac -d build/test src/org/mapl/localtalk/{Relay,AudioTags}.java test/{Relay,AudioTags}Test.java
java -cp build/test org.mapl.localtalk.AudioTagsTest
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

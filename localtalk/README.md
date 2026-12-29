# localtalk for inmates

A standalone Android 4.2.2 (API 17) application. No Google Play services,
root access, internet account, or changes to the maplOS shell are required.
The APK and debug key stay outside Git. There is no release workflow.

## Use a trusted local network

1. Start the password-protected NetShare+ network on one tablet. Install the
   same APK on each tablet. Set a display name on each device.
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
5. Tap a message to copy its source, or **copy** for the entire draft. **paste**
   inserts at the cursor. This private clipboard lasts for the app process.
   Use **bold** (\*\*bold\*\*), *italic* (\*italic\*) and underline
   (\_\_underline\_\_). Tap **+** for files up to 32 MiB. Tap the contact
   header to browse shared files. Opening and picking files requires compatible
   Android viewers and file pickers. Attachments use text cards to avoid decoding
   media in the app.

The host relays TCP port 41752. Client-to-client routing, broadcast discovery
and internet forwarding are unnecessary. A network that blocks direct TCP to
the host or only permits an HTTP proxy cannot carry this protocol. The app
doesn't configure NetShare+. Host mode listens on all interfaces. Use **go
offline** before changing networks. Android can stop the background service
under memory pressure. Reopen the app to resume.

**Privacy:** Traffic and the local database are unencrypted. Network members
can join without app authentication. The host can read or alter traffic.
Display names and installation IDs do not prove identity. Use only with
trusted participants and non-sensitive content. Local history and attachments
remain in app-private storage until app data is cleared or the app is removed.
External viewers get temporary access to individual opened files.

## Build and test

Use JDK 17, Android SDK Platform 17 and Build Tools 34.0.0 on Linux.
Set ANDROID_HOME and run `./build.sh` here. Alternatively set BUILD_TOOLS
and ANDROID_JAR to absolute paths. ECJ may point to an Eclipse compiler JAR.
The script generates a local debug key on first use, builds
`build/localtalk.apk` and checks Android 4.2 signature compatibility.
Retain the same local key for test updates. Do not distribute the key.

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
from logos/maple-logomark.svg on brand/dark-mapl at 298c1ee.

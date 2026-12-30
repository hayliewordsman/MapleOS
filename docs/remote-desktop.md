# Remote desktops in maplOS Beta 6 development

The development image supports up to three concurrent standard accounts.
Each one runs its own Sway desktop and WayVNC server. Disconnecting a
viewer leaves the session running. Signing out, stopping the desktop or
rebooting ends the session. Save work first.

## On the server

1. Keep the provider console available for recovery. In the local desktop
   open **Settings → Users** to create a standard account for each tester.
   Administrator approval is required. A tester gets a regular Linux login
   with a home folder and shell access. Only invite people you trust.
2. Arrange SSH access for each tester with their own public key. Verify the
   host key fingerprint through the provider console. Restrict SSH to your
   trusted network or VPN and test a fresh login before relying on it.
   Settings shows SSH service status. Creating a user or starting a desktop
   does not configure SSH keys or change the firewall. On a server already
   accepting SSH passwords, creating an account may grant immediate SSH access.
3. Sign the tester out of the local graphical desktop. In **Settings →
   Remote Desktop**, choose limits, optionally select **Include browser
   access**, and press **Start** beside that account. Approve the request
   locally. Keep the local administrator account separate.
4. Copy the command under the running session. Replace `HOST` with the server
   address. Each user needs their own command and UID.

On a small VPS, start with one user at 1280 × 720, 30 fps maximum, 100% of
one CPU core and 2048 MiB of RAM. Increase memory if applications close
under load. Leave room for the host and other sessions. Limits cover the
desktop service and its children. They do not cap separate SSH sessions.
Three concurrent desktops in CI do not establish capacity on a given VPS.

## On the tester’s computer

Run the copied command in an OpenSSH client that supports forwarding to
remote Unix sockets. For example, for a viewer-only session with UID 1001,
run the following on a trusted single-user client.

```sh
ssh -N -o ExitOnForwardFailure=yes -L 127.0.0.1:5901:/run/mapl-remote-1001/vnc.sock tester@HOST
```

Keep the terminal open and connect TigerVNC Viewer to `127.0.0.1::5901`.
If you enabled browser access, the Settings command also forwards
`127.0.0.1:6080` to the user's `web.sock`. Open
[the local viewer](http://127.0.0.1:6080/) in the same client's browser.
Use different local ports for multiple tunnels on one client.

SSH authenticates the tester and encrypts the connection. VNC itself has
no second password. Anyone on the client computer with access to the local
forwarded port can use the desktop. Never expose those ports publicly.
Close the tunnel with Ctrl+C when finished. Reconnect using the same command.
If the connection fails, check SSH access, forwarding permissions, the UID
and session status. Leave SELinux enabled.

**Stop desktop** closes apps for that user after confirmation. It leaves
their account and SSH access intact. Revoke SSH access separately when
testing ends. Use the provider console for recovery and administrator
actions. App Market offers Android stores only on the local desktop.
The desktop sessions share a host kernel and are unsuitable for untrusted
tenants.

## Verification

The [remote workflow](../.github/workflows/remote.yml) exercises account
creation, three systemd services, private sockets, SSH forwarding, browser
origin checks, reconnects, TigerVNC and noVNC, plus native Polkit prompts.
It runs in a disposable network-isolated Fedora container. Validate the
installed bootc image separately on each architecture, including SELinux,
login, key provisioning, the local approval flow and a full reboot.

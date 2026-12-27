# Thunderbird and Hub

Open **Thunderbird** from the Dock, Apps or Settings → Hub. Use its own
account wizard and address book and calendar tabs. Thunderbird handles
provider authentication and stores its own credentials. The shell has no
account wizard, OAuth clients, IMAP or SMTP implementation. There is
no mapl relay or mapl-hosted copy of the mailbox. Compatibility depends
on the provider, account type, permissions and Thunderbird version.
Check [Gmail](https://support.mozilla.org/en-US/kb/thunderbird-and-gmail)
and [Microsoft support](https://support.mozilla.org/en-US/kb/thunderbird-and-exchange)
before assuming that mail access includes calendars and contacts.

## Hub integration

The Fedora image installs the maplOS Hub extension using Thunderbird policy.
It can be disabled in Add-ons. Open Thunderbird and leave it running. Check
**Settings → Hub** for connection status. The first profile to connect owns
the bridge. Quit other profiles before switching.

- New unread Inbox messages, excluding junk, send a subject, author and
  opaque identifier to Hub. Select the entry to open the original.
  Local flags and dismissals do not change the mailbox.
- Write a reply in Hub, then choose **Review** or Ctrl+Enter. Thunderbird
  opens the threaded reply and resolves Reply-To and the sending account.
  Check the recipient and press **Send** there. The extension cannot send
  automatically. The local draft remains until cleared. Review does not
  confirm delivery. Check drafts and Sent before retrying.
- The extension can target the last 100 notifications in this Thunderbird
  session. Earlier items, dismissed messages and previous sessions have no
  active reply handle. Native notifications can also appear separately.
  Calendar reminders depend on Thunderbird's own notification support.
  No address book or calendar database is mirrored into Hub.
- **Settings → Hub → Check for texts** uses ModemManager. SMS replies go
  directly to the modem after checking its SIM identity. Charges may apply.

The local Hub database at `$XDG_DATA_HOME/maplos/hub/inbox.sqlite` stores
summaries and drafts without separate encryption. Protect the local account
and disk. Removing a Thunderbird account invalidates live handles. Previously
stored summaries are local history. Earlier development databases and keyring
entries are left intact. There is no automatic migration or token reuse.
Revoke old grants with the provider and remove obsolete maplos-mail entries
in the system keyring after saving anything needed.

## Verification

Run `node tests/thunderbird.js` and `python3 tests/live_services.py` for
isolated extension and native messaging tests. For release qualification,
test a disposable account in a clean Fedora profile, new mail, switching
identities, Reply-To, offline recovery, revocation, calendar reminders and
the compact display. A desktop Thunderbird UI can require a larger screen.

## Standalone design preview

Hub shows a reply arrow beside email and text events. Select it to open the
message and editor inside Hub. The back arrow or Escape saves the draft for
that event in memory. Use Send or Ctrl+Enter to simulate a reply. Enter alone
inserts a line break. The preview shows the most recent simulated reply per
event. Quitting clears all drafts and replies. No mail or modem service is connected.

## mapl keys layout study

[Unihertz Titan Pocket dimensions](https://www.unihertz.com/products/titan-pocket)
are the design target for the enclosure, 132.5 × 73.2 × 16.8 mm. Test the
3.1-inch panel at 716 × 720 pixels using a 358 × 360 logical viewport and 2×
scale. The screenshots below are Qt captures with sample data. Hardware fit,
keyboard mapping, touch response and engraving tolerances need a physical sample.

| Hub | Reply in Hub | Notes |
| --- | --- | --- |
| ![Hub](keys/hub.png) | ![Email reply](keys/email.png) | ![Notes with only the handle](keys/notes.png) |

The [single-colour mark](keys/Maple-Keys.svg) uses the maplOS leaf with
negative-space veins, mapl in Fraunces SemiBold and keys in DM Sans Medium.
The lettering is outlined. Black denotes the area to etch. The physical finish depends on the
material and process.

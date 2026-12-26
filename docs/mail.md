# Mail and Hub replies

## Live session in 0.7.2-dev

Open **Settings → Mail & messages**, or choose the controls icon in Hub.
Use a disposable test account. Connecting and refreshing read the server.
Pressing **Send** or Ctrl+Enter with a connected account can submit a real
message. SMS charges may apply. No credentials or messages ship in the build.

- Manual setup uses the email address as the login, IMAP over TLS on 993
  or POP3 over TLS on 995, and SMTP over TLS on 465. Enter hostnames without
  ports. POP3 needs UIDL. Refresh looks at up to 30 small messages, with
  a 1 MiB limit per message. IMAP opens Inbox read-only. Flags are local.
  A manually supplied OAuth access token needs replacement when it expires.
- Microsoft browser sign-in appears for a configured public client. Register
  a desktop application with the localhost redirect and delegated Outlook
  IMAP.AccessAsUser.All and SMTP.Send scopes. Set MAPL_MICROSOFT_CLIENT_ID
  to its public application ID in the session environment. MSAL handles
  browser sign-in and refresh. The Microsoft route requires STARTTLS on
  port 587. Provider policy may disable SMTP submission.
- The system Secret Service holds credentials and token caches. Keep the
  keyring unlocked to refresh, reply or remove an account. Confirming
  removal deletes its credential, local messages and drafts. Local contacts
  are independent. Revoke provider consent separately.
- **Check for texts** reads recent received texts from one messaging modem.
  Replies check the device and SIM identity before submission. Local
  contacts resolve exact addresses. Local calendar events use device time.
- Hub saves messages and drafts in a user-private SQLite database under
  XDG_DATA_HOME/maplos/hub. The database is not separately encrypted.
  Use encrypted storage. Dismissed mail retains a remote identifier to
  prevent duplicate imports. App notifications clear at session restart.
  Replies with an uncertain outcome remain drafts. Check delivery before
  retrying. SMTP acceptance does not prove inbox delivery.
- Internal tests use fixtures for provider and modem operations. No
  production registration, carrier or provider is qualified yet.

## Standalone design preview

Hub shows a reply arrow beside email and text events. Select it to open the
message and editor inside Hub. The back arrow or Escape saves the draft for
that event in memory. Use Send or Ctrl+Enter to simulate a reply. Enter alone
inserts a line break. The preview shows the most recent simulated reply per
event. Quitting clears all drafts and replies. No mail or modem service is connected.

## Proposed account support

| Account feature | Behaviour |
| --- | --- |
| IMAP | Default for synced folders, server flags and changes made from other devices. |
| POP3 | Optional download mode. Leave originals on the server by default, deduplicate by UIDL when available and show that local read and folder state do not sync. |
| SMTP submission | Outgoing mail for IMAP and POP3 accounts. Allow separate outgoing server settings. |
| Provider sign-in | Launch the system browser with OAuth 2.0 authorization code and PKCE. Reuse SSO and MFA where offered. Request provider-approved mailbox access. |

SSO authenticates the account. Mailbox access depends on the provider, registered
client, granted scopes and organization policy. Offer Google and Microsoft as
initial integration targets. Support OAuth on IMAP and SMTP where enabled and
evaluate Gmail API and Microsoft Graph for accounts that require provider APIs.
Do not promise compatibility with every enterprise tenant or POP3 OAuth server.

Use certificate-validated TLS and the system secret service. Never fall back to
cleartext on authentication failure. Label the sending account and recipient
before submission. Mail and Hub share one outbox, thread identifiers and draft
store keyed by account and conversation. Respect Reply-To and preserve
In-Reply-To and References. Keep Reply All an explicit choice. Show pending,
failed and confirmed delivery states accurately. Retain drafts on failure.

Route text replies through the selected modem and SIM. For other applications
expose inline replies only through an authorized reply action. Open the app
when it provides no reply action. Keep notification history in Hub and reserve
the top-edge gesture for Control Center.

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

# Mail and Hub replies

## Running preview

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

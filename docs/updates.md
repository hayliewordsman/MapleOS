# Updating maplOS

Beta 2, Beta 3 and Beta 4 can check for a signed Beta 5 update. Back up first and
keep console access. Select **Stable and beta** or the channel that includes
alpha builds. Do not boot the installer to update an existing deployment.
Beta 3 itself was published as [manual media only](beta3/upgrade.md).

## Installing from Settings in the 1.0 beta development branch

**1.0 alpha can discover a beta but cannot install it from Settings.**
Test the first transition using the [manual staging guide](contabo.md).
Keep a backup and a rescue console. Boot the new deployment and check the
version in About. Installing the ISO over the existing disk can erase data.

For a configured beta installation, open **Settings → System Update**.
Check GitHub, review the version, architecture and maximum image download,
then choose **Download and install**. Confirm and authorize the change.
Save work before selecting **Restart to finish**. Restart is a separate
decision. An absent verifier, missing signature or unsuitable version
leaves no install option. A failed check never permits an unsigned fallback.

This branch uses a signed release manifest for each architecture. The release workflow checks the registry, identity and signed metadata.
The local unit tests use disposable keys and simulated bootc.
The user session verifies the offer. The fixed administrator helper repeats
the checks against the installed version, fetches the signed file again and
compares the offer identifier. It asks bootc to pull an exact SHA-256 digest
from the fixed project registry and retain the previous deployment. It checks
the staged digest before reporting success. The channel preference filters
offers. System-wide installation always requires administrator approval.

### Preparing beta updates

The tester image includes [Cosign v3.1.7](https://github.com/sigstore/cosign/releases/tag/v3.1.7)
under the [Apache 2.0 licence](https://github.com/sigstore/cosign/blob/v3.1.7/LICENSE).
For public updates the receiving system accepts only a Sigstore bundle
signed by the exact project workflow `.github/workflows/sign-update.yml` on
the matching release tag, with the GitHub Actions OIDC issuer. Publish the
signed JSON and its `.sigstore.json` bundle together. The release workflow checks anonymous registry access and verifies each bundle before publication. Test the first reboot on a disposable VM.

### Alternative for deployments with offline keys

A provisioned public key replaces the workflow policy. An invalid signature
never falls through to a different trust mechanism.

1. Provision an offline Ed25519 release key outside the source tree. Review its
   public fingerprint independently and include only its PEM public key as
   `image/atomic/trust/release.pem` in the **receiving** image. Bootstrap the
   first trusted beta manually. Test rotation before retiring the current key.
2. Build and test separate bootc images on both architectures. Publish reviewed
   candidates to `ghcr.io/hayliewordsman/maplos` with anonymous read access.
   Verify each single-platform manifest digest, CPU, OS version, revision and
   boot results. Keep immutable digests available through the support window.
3. On the signing station use the exact raw registry manifest bytes, including
   their original whitespace. For example, after checking the x86-64 digest,
   run `python3 tools/sign_update.py v1.0.0-beta.2 x86_64 manifest.json /offline/release.key output`.
   Use an existing empty output directory. Repeat with the ARM manifest and
   `aarch64`. The tool signs the tag, CPU, fixed repository, digest and byte
   size. Attach both JSON files and both detached signatures to the matching
   GitHub release. ISO parts and checksums are separate from these offers.
4. Verify anonymous download, insufficient storage, rejected signatures,
   power loss, reboot and rollback on both architectures before publication.
   Keep private keys off GitHub and out of the build context.

## Test a build on one machine

Use the [Contabo guide](contabo.md) to build a candidate, verify its checksum
and stage it over SSH. This does not publish an OTA. A local build keeps the
code and archive private. The public GitHub testing workflow is visible.

## System Update → Advanced in 1.0 alpha

The recovery service records eligible local deployments at boot. **Roll back
to previous system** uses bootc to queue the previous deployment, including
a previous test build. **Roll back to stable** requires an actual stable
maplOS deployment booted on this computer and retained with OSTree. No stable
release exists yet. A 0.x release, alpha, beta, release candidate or Fedora
base version cannot be the saved stable version.

The helper pins a stable OSTree deployment on boot and records its digest,
state root, checksum and deployment serial. A retained stable version can
survive multiple test upgrades. The latest recorded stable target replaces
the previous record. Old pins are not automatically deleted. Monitor disk
space and review retained deployments before testing on constrained hosts.
This is local recovery, independent of where new images are published. It
does not authenticate arbitrary downloaded images.

Check the target before confirming. Administrator authorization is required.
The helper rechecks the target and refuses another queued rollback or a
pending update. It changes the next boot without restarting. Save your work
and restart separately. User data under `/var`, including normal home
directories, stays on disk. System configuration under `/etc` can revert.
An older application may not read a newer database or profile. Keep an
independent backup. Rollback neither restores deleted files nor reverses
application migrations. Test recovery on a disposable VM first. Keep remote
console access for network or SSH failures. Automatic health-based recovery
and a public stable image service are future work.

## System Update in 0.8

In 0.8.0-alpha, Settings → System Update saves a per-user choice. **Stable only**
includes published stable releases. **Stable and beta** adds beta versions.
**Stable, beta, and alpha** adds all alpha versions, including numeric 0.x
releases. A clean alpha profile starts on all three. A fresh 1.0 beta profile
starts on stable and beta. A fresh stable profile starts on stable only.
Changing to either experimental choice requires confirmation. Cancel keeps
the current choice. A preference change never downgrades the system.

**Check GitHub for updates** requests the first 100 public releases from the
project's GitHub API. It ignores drafts, development versions, malformed tags
and ambiguous pre-releases. Release names are informational. There is no
privileged installer, automatic download or public signing policy in this
build. GitHub receives normal connection metadata when you choose Check.
Multi-user policy and authorization for system-wide staging are still open.

System Update reads bootc status on an active
deployment. It displays the available running, staged and previous image
identifiers. These labels do not establish trust or enable remote updates.
The [0.7.2 checklist](0.7.2.md) tracks installation and recovery separately.

## What works in 0.6

Settings → System Update shows the shell version and whether the machine
booted an OSTree deployment. There is no public update channel in 0.6.
The installers contain a local image. They cannot fetch a later maplOS
version or security fixes from the project. A source tag identifies the
code for a milestone. It does not update a computer.

Use 0.6 in a disposable VM. Back up any files you want to keep outside the
VM. To try a newer build, install it in a separate VM with a fresh disk.
Keep the original until you have checked your data. Do not install over an
existing disk as an upgrade. The [recovery commands](fedora-validation.md#recovery-on-a-configured-test-system)
apply to test systems already configured with a trusted source.

## Proposed public channel

Publish the system image to [GitHub Container Registry](https://docs.github.com/en/packages/working-with-a-github-packages-registry/working-with-the-container-registry)
using GitHub Actions. Make the package public explicitly so devices can
pull anonymously. GitHub currently offers [free public package storage and transfers](https://docs.github.com/en/billing/concepts/product-billing/github-packages).
Review terms before launch and keep a migration plan. No project web server
or GitHub account on the device is required.

1. Build the Fedora bootc image for ARM64 and x86-64. Rebuild for Fedora
   security fixes as well as maplOS changes. Record the exact image digests.
2. Test and sign the release images in a protected job. Publish a multi-platform
   image index. Verify the index and selected architecture against a pinned
   policy using signatures available from the registry. Prove compatibility
   with the target bootc version before choosing a signing format. The VM
   tests use a disposable key and separate signature server.
3. Advance the stable channel only to tested digests. Retain a known-good
   version. Configure new installations with the public image reference,
   trusted public keys and rules for rejecting unsigned, unapproved and stale
   images. Plan key rotation. An existing 0.6 system needs a separate verified
   migration or a fresh installation. Creating the registry alone cannot
   connect it.
4. In Settings, show the available version, download size and release notes.
   Let the user choose when to download on metered connections. Ask the
   system service to stage the verified image with bootc, reusing unchanged
   layers. Keep the shell unprivileged. Offer restart now or later, then
   report the actual booted version and any failure.
5. Retain the previous deployment for offline recovery. Rollback changes
   system files. It does not undo user data changes or replace backups.

Before enabling this channel, exercise a clean anonymous install, key
rotation, invalid signatures, loss of power, insufficient space, recovery
without the registry and normal shutdown on both architectures. Verify
user data and settings after upgrade and rollback. See the
[validation report](fedora-validation.md#verified-results) for the limits
of the existing lab tests.

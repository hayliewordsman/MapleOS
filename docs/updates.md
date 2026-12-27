# Updating maplOS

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

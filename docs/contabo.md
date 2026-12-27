# Contabo lab

## Install once

Use a spare x86-64 VPS. The [Contabo Custom Images API](https://api.contabo.com/#tag/Images/operation/createCustomImage)
accepts a direct URL for an ISO or QCOW2 image. Check your image quota, firmware,
graphical console, networking details and rescue access first. The automated
test reaches the installer menu with UEFI. It does not exercise Contabo's
firmware, a disk install or the graphical session.

1. Back up anything important off the VPS. An initial installation or
   reprovisioning can overwrite the selected disk.
2. Get the whole x86-64 ISO and verify its SHA-256 against the GitHub release.
   Use the [release instructions](release.md) for split assets. A split part,
   GitHub page or login-protected Actions link cannot serve as an ISO URL.
3. If using Internet Archive, upload the verified ISO unchanged. Use the
   original file's download URL, for example
   `https://archive.org/download/ITEM_ID/maplOS_v1.0.0_beta1_x86_64.iso`.
   Check it in a signed-out session and verify that the downloaded bytes
   have the same checksum. Check whether Contabo follows the host's redirects.
4. Choose Linux in Custom Images. After the import finishes, use the provider
   console to run the installer, configure networking and create a local
   administrator. No password or VPS access key is bundled. If using disk
   encryption, confirm that the console can unlock it after a reboot.
5. Boot from the installed disk. Verify networking, console login, the Sway
   session and `sudo bootc status`. Keep a working rescue console and a tested
   backup before changing deployments. Do not expose a password-only SSH
   service. Set up your own authorized key and restrict access to your
   administrative network. Verify a second SSH login before closing the console.

## Build a test update

The test build has no release step, registry push, public update feed or
automatic deployment. Use a trusted checkout of the commit you want to test.
Choose one build route.

- **GitHub Actions** runs [Test update](../.github/workflows/candidate.yml)
  on every push to a `testing/` branch. For example, run
  `git push origin HEAD:refs/heads/testing/contabo`. Download the x86-64
  `.oci.tar` file from that run and record the SHA-256 in the run summary.
  The repo is public. Anyone with access to the workflow can see the build.
  Never include credentials, SSH keys or private changes in it.
- **Private build** uses a clean, local commit on a trusted Linux builder
  matching the VPS architecture. Run `make test`, then
  `sudo image/testing/build.sh` with rootful Podman. If Git needs a safe
  directory, authorize only this trusted checkout for that invocation.
  The archive and checksum are under `out/`. Neither the commit nor the
  archive needs to go to GitHub.

## Stage one build over SSH

Use a trusted archive and verify the expected checksum independently. A hash
checks integrity. It cannot replace authentication of the build source.
Review the commit, have a current snapshot, check free space in `/var`
and `/boot` and keep the rescue console open. The archive, locally loaded
container and staged deployment can all occupy space at once.

On the builder, replace the revision and hostname with the actual values.

```sh
archive=maplOS-test-x86_64-FULL_COMMIT_SHA.oci.tar
scp "$archive" image/testing/stage.py admin@VPS:
ssh admin@VPS
```

On the VPS, run the helper as the administrator. It uses sudo for Podman
and bootc. Use the checksum from the trusted build, not an arbitrary URL.

```sh
python3 stage.py maplOS-test-x86_64-FULL_COMMIT_SHA.oci.tar EXPECTED_SHA256
sudo bootc status
```

The [staging helper](../image/testing/stage.py) checks the architecture,
checksum, revision label and existing deployment state. It loads the archive
into local rootful Podman storage and runs [bootc switch](https://bootc-dev.github.io/bootc/man/bootc-switch.8.html)
with a commit-specific local tag. It never reboots. Review the staged
deployment and confirm that the current system remains available. When ready,
run `sudo systemctl reboot`. After reconnecting, use `sudo bootc status` to
verify the booted image. Check SSH, networking, display, Notes, Hub drafts,
Thunderbird profile, browser and user settings.

This switches system deployments without repartitioning the disk. Persistent
user data and `/var` normally survive. Changes under `/etc` are merged.
Applications can still migrate or damage data. If the new system boots but
fails acceptance, run `sudo bootc rollback`, check status and reboot again.
If SSH is unreachable, use the console to select the previous deployment or
use rescue mode. Rollback does not restore user files or undo data migrations.

The test machine stays on a local image reference. Repeat this process for
each test revision. Returning to a future signed public channel requires an
explicit switch after the signing policy and migration have been validated.

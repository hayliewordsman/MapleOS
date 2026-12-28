# Contabo lab

## Alpha and Beta 1 installation suspended

> [!CAUTION]
> **Data loss risk on x86-64 and ARM64. Do not boot this ISO on a computer or VPS with disks you need.**
> The installer can automatically erase and partition attached disks without asking, then reboot. Its configuration locks root and does not create a user. You may be unable to sign in. Earlier instructions describing interactive disk selection and account setup were incorrect.
>
> Use only a disposable VM with one new blank virtual disk, no physical disk passthrough and no other disks attached. Detach the ISO before the next boot. If installation has already started, do not run it again. Use your provider’s rescue console and backups for recovery.

Use the procedure below only for a working deployment with a known administrator,
a backup and rescue access. Keep the ISO detached.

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

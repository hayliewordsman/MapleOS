# Upgrade a Beta 2 test VPS to Beta 3

Use a disposable x86-64 test host first. The helper stages the system image
inside the verified ISO on an existing bootc installation. It never starts
Anaconda, partitions a disk or reboots. **Do not use Contabo’s reinstall
option to update a working VPS.** The image needs no first-party update server.

1. Take an independent backup and a VPS snapshot. Check you can reach the
   Contabo console. Detach any installer media. Save your work and record
   network settings. Have at least 20 GiB free on a standard installation.
2. With the administrator you created in Beta 2, open Terminal or SSH. Run
   `sudo bootc status` and check the current deployment. Finish or resolve
   any pending upgrade or rollback first.
3. Download the helper from the tagged release and review the source before
   granting administrator access.

```sh
curl -fLSs https://raw.githubusercontent.com/hayliewordsman/MapleOS/v1.0.0-beta.3/image/testing/upgrade-beta3.py -o upgrade-beta3.py
```

4. Copy the **whole ISO** SHA-256 for your architecture from the release
   notes. Replace `FULL_ISO_SHA256` below. The helper downloads three parts
   from the public GitHub release into a temporary directory, checks the
   complete image before mounting it read-only, checks the CPU, then uses
   `bootc switch --retain`. You can add `--iso /path/to/complete.iso` if
   the ISO is already on the VPS. Checksums confirm integrity. Verify the
   source and digest independently. This is a manual administrator operation.

```sh
sudo python3 -I upgrade-beta3.py FULL_ISO_SHA256
sudo bootc status
```

5. Only restart after the helper reports success and you see a staged
   deployment alongside the running system. Use `sudo systemctl reboot` when
   ready. Check your existing login, networking, files and Settings → About.
   The expected version is 1.0.0-beta.3.
6. If necessary, use the boot menu to select the previous system. From
   Beta 3, `sudo bootc rollback` queues the previous deployment. Check
   `sudo bootc status` and restart separately. The deployment change
   preserves the shared home and /var on a normal install. Rollback cannot
   undo app data migrations or restore deleted documents.

This uses a local OCI image. Future versions require a new explicit update.
The mounted ISO is removed after staging. Keep the release available for
recovery. Do not use the temporary local image reference as an online feed.

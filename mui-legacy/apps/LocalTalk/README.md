# localtalk bundling for mUI legacy

`localtalk` (always styled lowercase) is bundled as a preinstalled app alongside
`mapl share` in `vendor/mapl/config/mui_legacy.mk`.

Once the latest `localtalk` build finishes, bundle it with one command:

```sh
./mui-legacy/tools/bundle_localtalk.sh /path/to/localtalk-release.apk
```

The script copies the APK to `mui-legacy/apps/LocalTalk/prebuilt/localtalk.apk`,
records its SHA-256 checksum, and audits the archive to guarantee zero stray
third-party tethering branding remains.

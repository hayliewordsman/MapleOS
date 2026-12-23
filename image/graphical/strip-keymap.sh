#!/bin/sh
# Qt evdev .qmap v1, big endian. Only the two keys on the dedicated navigation
# device reach the shell. No default map, Home, touch or fingerprint events.
set -eu
printf 'QMAP\000\000\000\001\000\000\000\002\000\000\000\000'
# Linux KEY_BACK (158) -> Qt::Key_F29 (0x0100004c)
printf '\000\236\377\377\001\000\000\114\000\000\000\000'
# Linux KEY_APPSELECT (580) -> Qt::Key_F30 (0x0100004d)
printf '\002\104\377\377\001\000\000\115\000\000\000\000'

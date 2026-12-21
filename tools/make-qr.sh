#!/usr/bin/env bash
set -euo pipefail
command -v qrencode >/dev/null || { echo 'Install qrencode first'; exit 1; }
umask 077
mkdir -p qr-labels
read -rs -p 'Setup Wi-Fi password (same as on appliance): ' password; echo
[[ ${#password} -ge 8 && ${#password} -le 63 && "$password" =~ ^[[:print:]]+$ ]] || { echo 'Invalid password'; exit 1; }
# Escape the separators specified by the Wi-Fi QR payload format.
escaped=${password//\\/\\\\}
escaped=${escaped//;/\\;}
escaped=${escaped//:/\\:}
escaped=${escaped//,/\\,}
escaped=${escaped//\"/\\\"}
printf 'WIFI:T:WPA;S:PiHole-Setup;P:%s;;' "$escaped" | qrencode -o qr-labels/1-connect.png
printf '%s' 'http://192.168.4.1:8080/' | qrencode -o qr-labels/2-configure.png
unset password escaped
echo 'Private QR labels generated. Do not commit or post them.'

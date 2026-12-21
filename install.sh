#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
[[ $EUID -eq 0 ]] || { echo "Run with sudo"; exit 1; }
for command in python3 nmcli pihole systemctl; do
  command -v "$command" >/dev/null || { echo "Required: $command. See docs/INSTALL.md"; exit 1; }
done
# The setup hotspot secret is intentionally not part of this public repository.
install -d -m 700 /etc/pihole-home
if [[ ! -s /etc/pihole-home/setup-password ]]; then
  printf 'Enter the existing setup QR password to keep those labels, or a new unique password.\n'
  read -rs -p 'Setup Wi-Fi password: ' setup_password
  printf '\n'
  [[ ${#setup_password} -ge 8 && ${#setup_password} -le 63 && "$setup_password" =~ ^[[:print:]]+$ ]] || { echo 'Use 8–63 printable ASCII characters'; exit 1; }
  (umask 077; printf '%s\n' "$setup_password" >/etc/pihole-home/setup-password)
  unset setup_password
fi
chmod 600 /etc/pihole-home/setup-password
python3 -m py_compile manager.py
install -d -m 755 /opt/pihole-home
stamp=$(date +%Y%m%d-%H%M%S)
if [[ -f /opt/pihole-home/manager.py ]]; then
  cp -a /opt/pihole-home/manager.py "/opt/pihole-home/manager.py.${stamp}.bak"
fi
systemctl stop pihole-home 2>/dev/null || true
install -m 755 manager.py /opt/pihole-home/manager.py
install -m 644 systemd/pihole-home.service /etc/systemd/system/pihole-home.service
systemctl daemon-reload
systemctl enable --now pihole-home.service
systemctl is-active pihole-home pihole-FTL
echo 'Installation complete. Test on a single device before router changes.'

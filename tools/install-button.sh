#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
[[ $EUID -eq 0 ]] || { echo 'Run with sudo'; exit 1; }
# No hardware or GPIO access until the owner explicitly installs the optional feature.
python3 -c 'import gpiozero' || { echo 'Install python3-gpiozero and the supported Pi OS GPIO backend first'; exit 1; }
install -D -m 755 reset_button.py /opt/pihole-home/reset_button.py
install -m 644 systemd/pihole-home-button.service /etc/systemd/system/
systemctl daemon-reload
systemctl enable --now pihole-home-button

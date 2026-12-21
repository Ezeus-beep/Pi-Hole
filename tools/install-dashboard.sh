#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
[[ $EUID -eq 0 ]] || { echo "Run with sudo"; exit 1; }
python3 -m py_compile dashboard.py
install -D -m 755 dashboard.py /opt/pihole-home/dashboard.py
install -m 644 systemd/pihole-home-dashboard.service /etc/systemd/system/
systemctl daemon-reload
systemctl enable --now pihole-home-dashboard

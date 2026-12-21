# Optional dashboard (development only)

The candidate dashboard is **read-only** with aggregate DNS counters and local network status. It deliberately has no unauthenticated pause, reset, network-change or router-control endpoint. Sensitive actions are delegated to Pi-hole's authenticated administration UI or the optional hardware button. It does not imply the entire network is protected.

Install with `sudo bash tools/install-dashboard.sh` on a test Pi. Open `http://PI_IP:8081/` from a device on the same private IPv4 Wi-Fi subnet. The service runs as an unprivileged systemd user and rejects non-local requests, mismatched Host headers and setup-mode IPs. Do not port-forward it; aggregate statistics are visible to local clients. Disable it with `sudo systemctl disable --now pihole-home-dashboard`.

Counters are optional. Generate a Pi-hole application password in the local authenticated Pi-hole web UI, store it in a root-only file /etc/pihole-home/api-password (mode 0600), and add a systemd drop-in using `sudo systemctl edit pihole-home-dashboard`:
```ini
[Service]
LoadCredential=pihole-app-password:/etc/pihole-home/api-password
```
Restart the dashboard. No secret should be in a Git repository or given to the browser. If the installed FTL API differs, statistics may be unavailable; the native admin page remains available.

Reference: https://docs.pi-hole.net/api/auth/ and the installed Pi-hole /api/docs. Verify the stats response fields and account permissions on the actual device before enabling. No hardware test performed.

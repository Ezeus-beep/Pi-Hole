# Install and rollback

For an existing, tested build, first verify:
```sh
sudo systemctl is-active pihole-home pihole-FTL
hostname -I
```

Back up the microSD card and Pi-hole settings. Do not proceed over SSH without a recovery path (known Wi-Fi, a local console or a spare card). Verify no clients rely on your test Pi for their sole DNS.

On a fresh card flash Raspberry Pi OS Lite using Imager, set a unique user credential and build Wi-Fi, enable SSH if needed, and update OS packages. Follow the official Pi-hole installation procedure at https://docs.pi-hole.net/main/basic-install/ and select a conservative blocklist. Verify DNS on the Pi and a second device before installing this project.

From this repository on the Pi:
```sh
sudo bash install.sh
```
The installer performs no router settings changes. It will create a timestamped backup when updating. System services should be active afterward.
```sh
sudo journalctl -u pihole-home -n 30 --no-pager
sudo systemctl is-active pihole-home pihole-FTL
```

To enter setup mode, use `sudo touch /run/pihole-home-reset`. Expect SSH to disconnect. Scan the two QR codes and submit a network; do not use production DNS clients during provisioning.

Rollback via local console or SSH:
```sh
sudo systemctl stop pihole-home
sudo nmcli device set wlan0 autoconnect yes
sudo nmcli connection down pihole-home-setup || true
sudo systemctl start pihole-FTL
```
If reverting a version, copy the appropriate timestamped manager backup into /opt/pihole-home/manager.py, compile it, then start pihole-home. Restore original router DNS first if needed. Use the saved card image if connectivity cannot be recovered.

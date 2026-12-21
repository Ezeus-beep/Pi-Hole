# Security / updates

The development dashboard is opt-in and unprivileged. LAN clients can read aggregate data; use native authenticated Pi-hole controls for mutations. Do not port forward DNS, SSH, setup or dashboard ports. Unique setup passwords and unique Pi-hole/SSH credentials are recommended for gifts. Wi-Fi credentials sent through the local setup page use HTTP over WPA2: anyone who knows the shared setup password and can access that network should not be considered trusted. To retain existing labels, enter the historical setup password locally during installation; do not deploy multiple identical setup networks together. A shared QR label is not a production security boundary.

On a candidate build, the root-only file /etc/pihole-home/setup-password defines the QR password. Generate a new label if changed, and verify the setup credentials. Do not commit the file, QR labels or any passwords. Existing labels remain valid if the same password is entered.

## Automatic security updates
Raspberry Pi OS 32-bit uses Raspbian and Raspberry Pi package sources, which do not necessarily provide separately labeled security-only origins. Debian also uses a security archive. Inspect the exact repositories and origin labels with `apt-cache policy` on the device. Review `sudo unattended-upgrade --dry-run --debug` and `systemctl list-timers apt-daily-upgrade.timer` before enabling a schedule. Do not configure blanket automatic upgrades or unattended reboots solely to meet a security-only requirement. The initial prototype includes a Debian-only security rule, which may not cover the Pi's packages. No universal security-only coverage has been verified on the Pi.

Manually apply reviewed security fixes and current Pi-hole releases during maintenance with the router DNS fallback documented. See https://www.raspberrypi.com/documentation/computers/os.html. Keep a backup; do not deploy a new release automatically. Complete update validation before gifts are distributed.

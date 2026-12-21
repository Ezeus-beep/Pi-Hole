# Quick setup for recipients

1. Plug in the appliance. If it cannot find a remembered Wi-Fi network, wait approximately two minutes for setup mode (timing varies; test pending).
2. Scan the Wi-Fi QR code. Join the setup network when asked. It has no internet; choose to stay connected.
3. Scan the website QR code (or type http://192.168.4.1:8080/).
4. Choose your 2.4 GHz home Wi-Fi or type its name. Enter the password and select Connect.
5. The setup network disappears while the device attempts to connect. Rejoin your home Wi-Fi. If the setup network returns, scan both codes again and retry. The page may not remember or show an earlier error. This is a known non-blocking issue.
6. Find the appliance in the router's connected devices list. Use its IP for DNS or follow the network-wide instructions in NETWORK.md. Connecting the appliance alone does not enable filtering on other devices.

The same setup QR labels work after moving to a new home if the setup SSID and password remain unchanged. Keep the labels private. Never put your actual home Wi-Fi password on a QR label for this product.

If only one device should use the filter, set its Wi-Fi DNS manually to the Pi's stable address. On iPhone: Settings → Wi-Fi → information button → Configure DNS → Manual. Restore Automatic to undo. This affects only that Wi-Fi network on that device.

If internet names stop resolving, restore DNS on the router or the individual device. Do not merely unplug the appliance. Contact the network owner for assistance. Use the advanced Pi-hole admin page at http://PI_IP/admin/ for troubleshooting and blocking controls; never expose it to the internet.

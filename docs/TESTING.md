# Hardware test record and release gates

## Verified baseline observations (December 16, 2026)
- v0.2 and v0.3 service startup, hotspot, two QR codes, no automatic captive-page pop-up.
- Successful WPA2 setup and Wi-Fi credential submission; Pi-hole FTL restarts.
- Incorrect password rejected; failed trial profile removed; setup hotspot returns; correct retry succeeds.
- v0.3 nearby SSID options, manual entry, password toggle and duplicate managed profile cleanup.
- Moved from home Wi-Fi to a Windows hotspot, obtained new IP, and automatically returned to saved home network when the hotspot was disabled (v0.2).
- Local and external DNS responses verified; a normal shutdown/power-on restored services and subsequent external lookup worked.
- User reported no failure message after retrying; phone may require both QR scans again.

## Deferred gates (do not mark passed until observed)
1. Complete loss of every saved network, including across initial boot.
2. Setup hotspot returns after ~120 seconds; scans and QR codes work; no credentials required for a remembered network to reconnect when it returns.
3. Periodic recovery from setup mode when a known router is back online.
4. Regression on all new software, including multiple profiles with special characters, hidden networks, wrong credentials, interrupted setup, and abrupt power loss on spare SD.
5. DHCP reservation, router LAN DNS advertisement, verify default DNS from Wi-Fi and wired clients after renewing leases; check IPv6 and encrypted DNS bypass; document rollback.
6. Actual GPIO button wiring and behavior if enabled.
7. Fresh SD card install; test security update dry run and expiration of credentials/setup session.
8. Recipient usability test without developer assistance.

Do not enable network-wide DNS for a household before rollback and availability have been tested. Record date, version, command/output and result for each run; do not log secrets.

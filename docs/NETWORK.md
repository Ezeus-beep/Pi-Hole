# Whole-home setup (router owner must authorize changes)

## Preflight

Record the original router DNS and DHCP settings privately. Keep a working router admin session and a way to access the router by IP address if DNS fails. Ensure nobody depends on uninterrupted internet while testing. Connect the Pi to the normal LAN, not an isolated guest network.

On the Pi:
```sh
hostname -I
nmcli -f GENERAL.DEVICE,GENERAL.HWADDR,IP4.ADDRESS,IP4.GATEWAY device show wlan0
sudo systemctl is-active pihole-home pihole-FTL
sudo pihole status
```
From a Windows device on the same LAN, substitute the current Pi IP:
```powershell
nslookup google.com PI_IP
nslookup doubleclick.net PI_IP
```
A normal domain should resolve. A blocked test domain returns a blocking answer only if on the configured list; check Pi-hole's query log. Do not assume a single blocklist will block every ad.

## Activate
1. Find the router's connected clients or DHCP reservations screen. Reserve the Pi's **actual network-interface MAC** with the working IPv4 address. Avoid hardcoding a static address on the Pi: it moves among networks.
2. Renew the Pi's lease or restart at a convenient time and verify the reserved IP still matches.
3. In **LAN DHCP DNS** settings, enter the Pi's IPv4 address. Do not replace upstream WAN settings without checking the router's model; do not create a forwarding loop by using the router as Pi-hole's upstream resolver.
4. If the router supports IPv6 RDNSS/DHCPv6 DNS settings, configure them to distribute a stable reachable IPv6 Pi-hole address; verify on clients. Do not disable IPv6 indiscriminately. Some routers do not expose these controls. If no LAN DNS customization is available, per-device configuration is safe; a DHCP-server handoff or filtered secondary router needs separate model-specific planning. Never activate two competing DHCP servers.
5. Renew leases/reconnect devices. From a Windows Wi-Fi and wired device run `ipconfig /all` and `nslookup google.com` and `nslookup doubleclick.net` without an explicit DNS server. On phones check that DNS is Automatic in Wi-Fi settings. Confirm queries arrive in Pi-hole's admin query log.
6. Test normal browsing, account login, streaming, updates and smart-home services. Check encrypted DNS, VPNs and guest/isolation behavior; do not promise universal blocking.

## Roll back
Restore the original router DNS settings (or Automatic), then renew client leases/reconnect. If a service is broken, Pi-hole's authenticated admin page can temporarily disable blocking or allow a narrowly identified domain. **Unplugging Pi-hole alone does not restore DNS** when the router still advertises its address. An unfiltered secondary DNS may bypass filtering even when the primary works. A second independently powered, filtered resolver is a separate option for redundancy.

During Pi Wi-Fi provisioning, DNS stops temporarily. Switch router DNS back to its original settings before moving or reconfiguring an appliance that is the household's only resolver.

Source: https://docs.pi-hole.net/main/post-install/

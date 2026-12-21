# Repeatable test labs

## 1. Software tests (no Raspberry Pi needed)
From the repository root, run:

```sh
python3 -m unittest discover -s tests -v
python3 -m compileall -q manager.py dashboard.py reset_button.py tests integration
bash -n install.sh
bash -n integration/run.sh
```

The suite uses simulated NetworkManager and systemd responses for recovery logic,
real local HTTP requests for the setup page, and real UDP/TCP DNS requests against
a synthetic upstream. It does not exercise the Pi's Wi-Fi firmware or FTL.

## 2. Real Pi-hole in isolated Docker
On a Linux host with Docker (or the GitHub-hosted Actions runner):

```sh
bash integration/run.sh
```

The lab downloads the official Pi-hole image, logs its digest, and starts a
separate synthetic DNS upstream. Disposable containers and a dedicated Docker
network are removed on exit. The DNS and API ports are bound to loopback only
(1053 and 18081); neither the host's DNS nor the router is reconfigured.
Don't run concurrent copies on the same host, since they share those ports.
The image tag is intentionally latest to test current compatibility; results
apply to the printed image digest.

The test validates UDP/TCP DNS, adding and removing a denylist domain, retaining
the allow path, API authentication and statistics, and persistence across an
FTL container restart. It is **not** a test of Raspberry Pi OS, the provisioning
manager against real NetworkManager, WPA2, radio scan, GPIO, or router DHCP.

## 3. Non-disruptive actual Pi test using a Windows hotspot
Use a spare microSD; keep the working card untouched. Configure only a unique
2.4 GHz mobile hotspot SSID, not your regular router credentials. Enable SSH
using a unique credential on the lab SD. Keep a screen/keyboard or removable SD
recovery path available. Install Pi-hole and the development manager on it.
Do not advertise this lab Pi's DNS to your household.

- Confirm the Pi has a hotspot-issued IP and FTL and the manager are active.
- From the PC, verify the Pi resolves an allowed domain and a known blocked
  domain using explicit DNS server selection.
- Turn off the Windows hotspot. Wait at least 120 seconds plus radio/activation
  time; confirm the setup network appears and the two QR codes still work
  without automatic captive-portal redirection.
- With setup open, restore the PC hotspot. Let the setup session time out
  (5 minutes) and allow up to ~90 seconds for the retry pass. Check that the Pi
  rejoins the PC's network without entering its password again and FTL starts.
- Repeat with the hotspot off at boot. Then test a wrong Wi-Fi password, scan
  both QR codes again and submit the correct one. Check FTL DNS after every
  successful recovery. Repeat for at least two different saved networks.
- Verify a normal reboot, then use a spare card for abrupt power-loss testing.

For Ethernet-capable clients, connect a wired client and a Wi-Fi client to
the same lab router and explicitly set DNS to the Pi address. Test normal
resolution and filtering on both; the Pi itself may be connected via Wi-Fi.
Test router DNS only on a lab router or after preparing household rollback.
For router-wide coverage, verify the router advertises the reserved Pi IPv4
address to clients and does not advertise an unfiltered IPv6 DNS server as
an alternative. See [NETWORK.md](NETWORK.md).

## Remaining limitations
An x86 container cannot reproduce the single-radio Pi Zero 2 W chipset,
GPIO, phone Wi-Fi behavior or arbitrary routers. No successful lab run alone
certifies a gift appliance for production. Use [TESTING.md](TESTING.md) as
the promotion checklist.

#!/usr/bin/env python3
"""Optional, read-only LAN dashboard. No privileged control endpoints."""
import html
import ipaddress
import json
import subprocess
import os
from pathlib import Path
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.request import Request, build_opener, HTTPRedirectHandler, ProxyHandler

PORT = 8081
AP_ADDRESS = ipaddress.ip_address("192.168.4.1")

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None

def run(*argv):
    return subprocess.run(argv, capture_output=True, text=True, timeout=5, check=True).stdout.strip()

def interfaces():
    rows = json.loads(run("ip", "-j", "-4", "addr", "show", "dev", "wlan0"))
    return [ipaddress.ip_interface(f"{a['local']}/{a['prefixlen']}")
            for row in rows for a in row.get("addr_info", [])
            if a.get("family") == "inet" and a.get("scope") == "global"]
    
def allowed(peer, host, addrs):
    try:
        address = ipaddress.ip_address(peer)
        for entry in addrs:
            if entry.ip == AP_ADDRESS or not entry.ip.is_private:
                continue
            if address in entry.network and host == f"{entry.ip}:{PORT}":
                return True
    except ValueError:
        pass
    return False

def api_json(path, method="GET", payload=None, sid=None):
    # Only requests to the local FTL server; never redirect or use proxy settings.
    opener = build_opener(ProxyHandler({}), NoRedirect())
    body = json.dumps(payload).encode() if payload is not None else None
    headers = {"Content-Type": "application/json"}
    if sid:
        headers["X-FTL-SID"] = sid
    with opener.open(Request("http://127.0.0.1/api/" + path, data=body, method=method, headers=headers), timeout=3) as response:
        return json.loads(response.read(262144))

def statistics():
    # Optional credential provisioned through systemd, never sent to the browser.
    credential = Path(os.environ.get("CREDENTIALS_DIRECTORY", "/nonexistent")) / "pihole-app-password"
    sid = None
    try:
        password = credential.read_text().rstrip("\n")
        session = api_json("auth", "POST", {"password": password})["session"]
        if not session.get("valid") or not session.get("sid"):
            return None
        sid = session["sid"]
        data = api_json("stats/summary", sid=sid)["queries"]
        total, blocked = int(data["total"]), int(data["blocked"])
        if not 0 <= blocked <= total:
            return None
        return total, blocked
    except (OSError, ValueError, KeyError, TypeError):
        return None
    finally:
        if sid:
            try:
                api_json("auth", "DELETE", sid=sid)
            except (OSError, ValueError):
                pass

def render(address, wifi, running, counts):
    esc = html.escape
    state = "DNS service running" if running else "DNS service unavailable"
    stats = (f"<div><strong>{counts[0]:,}</strong><small>DNS queries</small></div>"
             f"<div><strong>{counts[1]:,}</strong><small>Blocked queries</small></div>") if counts else "<p>Statistics are unavailable. Open Pi-hole to view them.</p>"
    return f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Pi-hole Home</title><style>
*{{box-sizing:border-box}}body{{font:16px system-ui;background:#f3f7f4;color:#193229;margin:0;padding:24px}}
main{{max-width:640px;margin:auto}}header{{display:flex;align-items:center;justify-content:space-between;gap:12px}}h1{{font-size:26px}}section{{background:white;border:1px solid #d4e2da;border-radius:14px;padding:20px;margin:16px 0}}
a{{color:#176743}}.stats{{display:flex;gap:24px;flex-wrap:wrap}}strong{{font-size:28px;display:block}}small{{color:#52665d}}.action{{display:block;background:#176743;color:white;padding:14px;text-decoration:none;border-radius:8px;text-align:center}}p{{line-height:1.5}}code{{overflow-wrap:anywhere}}
</style><main><header><h1>Pi-hole Home</h1><small>{esc(state)}</small></header>
<section class="stats">{stats}</section>
<section><h2>Your network</h2><p>Wi-Fi: {esc(wifi)}<br>DNS address: <code>{esc(address)}</code></p><p>Devices are filtered only if they use this DNS address. A router DNS reservation is needed for reliable whole-home use.</p></section>
<section><h2>Manage blocking</h2><p>Use Pi-hole's authenticated administration page to temporarily pause filtering, view query statistics, or troubleshoot a website.</p><a class="action" href="http://{esc(address)}/admin/">Open Pi-hole administration</a></section>
<section><h2>Change Wi-Fi</h2><p>When the appliance cannot find a saved network it will offer the setup Wi-Fi. Use your two setup QR codes. If it is currently connected, use the physical setup button if installed or ask the administrator. Restore your router's previous DNS settings before reconfiguring.</p></section>
<section><h2>Connect a device</h2><p>Set individual device DNS to the reserved address shown above, or ask the router owner to configure LAN DHCP DNS. To undo it, restore Automatic DNS.</p></section></main></html>"""

class Handler(BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(5)
    def log_message(self, *_):
        pass
    def do_GET(self):
        try:
            addrs = interfaces()
            host = self.headers.get("Host", "")
            if not allowed(self.client_address[0], host, addrs):
                self.send_error(403)
                return
            if self.path != "/":
                self.send_error(404)
                return
            address = host.removesuffix(f":{PORT}")
            wifi = run("nmcli", "-g", "GENERAL.CONNECTION", "device", "show", "wlan0")
            running = subprocess.run(["systemctl", "is-active", "--quiet", "pihole-FTL"], timeout=5).returncode == 0
            body = render(address, wifi, running, statistics()).encode()
            self.send_response(200)
            for key, value in {"Content-Type":"text/html; charset=utf-8", "Content-Length":str(len(body)), "Cache-Control":"no-store", "X-Frame-Options":"DENY", "X-Content-Type-Options":"nosniff", "Content-Security-Policy":"default-src 'none'; style-src 'unsafe-inline'; frame-ancestors 'none'", "Referrer-Policy":"no-referrer"}.items():
                self.send_header(key, value)
            self.end_headers()
            self.wfile.write(body)
        except (OSError, ValueError, subprocess.SubprocessError):
            try:
                self.send_error(503)
            except OSError:
                pass

if __name__ == "__main__":
    HTTPServer(("0.0.0.0", PORT), Handler).serve_forever()

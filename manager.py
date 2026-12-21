#!/usr/bin/env python3
"""Pi-hole Home 0.4 — experimental provisioning manager."""
import subprocess as sp
import time, os, html, secrets, logging, signal, tempfile, uuid
from pathlib import Path
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import parse_qs

IF='wlan0'; AP='pihole-home-setup'; SSID='PiHole-Setup'; IP='192.168.4.1'
RESET='/run/pihole-home-reset'; DELAY=120; RETRY=300; RECOVERY_BUDGET=90
logging.basicConfig(level=logging.INFO, format='%(levelname)s %(message)s')
log=logging.getLogger('pihole-home')

def run(args, timeout=60, check=True):
    r=sp.run(args, capture_output=True, text=True, timeout=timeout)
    if check and r.returncode:
        # Never log command arguments or raw output: they may contain secrets.
        raise RuntimeError(f'{args[0]} failed (exit {r.returncode})')
    return r

def nm(*args, wait=45, **kw):
    return run(['nmcli','--wait',str(wait),*args], timeout=wait+10, **kw)

class RecoveryPolicy:
    """Two-minute loss debounce. A manual request bypasses the delay."""
    def __init__(self, delay=DELAY):
        self.delay=delay
        self.missing_since=None

    def should_setup(self, online, forced, now):
        if online:
            self.missing_since=None
        elif self.missing_since is None:
            self.missing_since=now
        return forced or (self.missing_since is not None and now-self.missing_since>=self.delay)

    def reset(self):
        self.missing_since=None
def active(): return nm('-g','GENERAL.CONNECTION','device','show',IF).stdout.strip()
def connected():
    return active() not in ('','--',AP) and nm('-g','GENERAL.STATE','device','show',IF).stdout.startswith('100')
def ftl(action): run(['systemctl',action,'pihole-FTL'])
def active_uuid():
    return nm('-g','GENERAL.CON-UUID','device','show',IF).stdout.strip()

def scan():
    # Scan before starting the AP: single-radio hardware may not scan in AP mode.
    r=nm('-t','--escape','no','-f','SSID','device','wifi','list','ifname',IF,'--rescan','yes',check=False)
    return sorted({x for x in r.stdout.splitlines() if x and x != SSID and len(x.encode())<=32})

def down(): nm('connection','down',AP,check=False)
def setup_password():
    """The reusable label password stays local, not in source control."""
    from pathlib import Path
    value=Path('/etc/pihole-home/setup-password').read_text().rstrip('\n')
    if not 8 <= len(value) <= 63 or not value.isascii() or not value.isprintable():
        raise ValueError('Setup password must be 8–63 printable ASCII characters')
    return value

def hotspot():
    password=setup_password()
    ftl('stop')
    nm('connection','delete',AP,check=False)
    nm('connection','add','type','wifi','ifname',IF,'con-name',AP,'ssid',SSID,
       '802-11-wireless.mode','ap','802-11-wireless.band','bg','802-11-wireless.channel','6',
       'wifi-sec.key-mgmt','wpa-psk','wifi-sec.proto','rsn','wifi-sec.pairwise','ccmp',
       'wifi-sec.group','ccmp','wifi-sec.pmf','1',
       'ipv4.method','shared','ipv4.addresses',IP+'/24','ipv6.method','disabled','connection.autoconnect','no')
    with tempfile.NamedTemporaryFile(mode='w',dir='/run',prefix='pihome-ap-',encoding='utf-8') as secret:
        secret.write('802-11-wireless-security.psk:'+password+'\n')
        secret.flush()
        nm('connection','up',AP,'passwd-file',secret.name)
    if active()!=AP: raise RuntimeError('Hotspot not active')
    log.info('Setup hotspot active')

def remembered():
    # UUIDs avoid escaping problems in connection names.
    rows=nm('-t','-f','UUID,TYPE','connection','show').stdout.splitlines()
    out=[]
    for row in rows:
        ident,_,kind=row.partition(':')
        if kind not in ('wifi','802-11-wireless'): continue
        mode=nm('-g','802-11-wireless.mode','connection','show',ident,check=False).stdout.strip()
        auto=nm('-g','connection.autoconnect','connection','show',ident,check=False).stdout.strip()
        if mode in ('infrastructure','--','') and auto=='yes': out.append(ident)
    return out

def recover():
    down()
    deadline=time.monotonic()+RECOVERY_BUDGET
    for ident in remembered():
        if connected(): return True
        remaining=deadline-time.monotonic()
        if remaining<5: break
        wait=min(20,max(1,int(remaining)-2))
        nm('connection','up','uuid',ident,'ifname',IF,wait=wait,check=False)
        if connected(): return True
    return connected()

def join(ssid,password):
    ident=str(uuid.uuid4())
    saved=False
    try:
        # A root-only keyfile avoids passing credentials in process arguments.
        # Encode SSID as bytes to avoid keyfile escaping ambiguity.
        def escape(v):
            return v.replace('\\','\\\\').replace(' ','\\s').replace('\t','\\t')
        path='/etc/NetworkManager/system-connections/PiHome-'+ident+'.nmconnection'
        data=f"[connection]\nid=PiHome-{ident[:8]}\nuuid={ident}\ntype=wifi\ninterface-name={IF}\nautoconnect=false\n[wifi]\nmode=infrastructure\nssid="+''.join(f'{b};' for b in ssid.encode())+f"\n[wifi-security]\nkey-mgmt=wpa-psk\npsk={escape(password)}\n[ipv4]\nmethod=auto\n[ipv6]\nmethod=auto\n"
        fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        with os.fdopen(fd,'w') as f: f.write(data)
        nm('connection','load',path)
        log.info('Activating trial Wi-Fi profile %s',ident[:8])
        r=nm('connection','up','uuid',ident,'ifname',IF,check=False)
        if r.returncode or not connected() or active_uuid()!=ident:
            log.warning('Trial activation unsuccessful (exit %s)',r.returncode)
            raise RuntimeError('Wi-Fi activation failed')
        nm('connection','modify','uuid',ident,'connection.autoconnect','yes','connection.autoconnect-priority','10')
        saved=True
        log.info('New Wi-Fi profile connected and saved')
        for old in remembered():
            if old==ident: continue
            name=nm('-g','connection.id','connection','show',old,check=False).stdout.strip()
            old_ssid=nm('-g','802-11-wireless.ssid','connection','show',old,check=False).stdout.rstrip('\n')
            if name.startswith('PiHome-') and old_ssid==ssid:
                if nm('connection','delete','uuid',old,check=False).returncode:
                    log.warning('Could not remove redundant profile %s',old[:8])
        return True
    except Exception as exc:
        log.warning('Trial profile error: %s',type(exc).__name__)
        return saved
    finally:
        if not saved:
            nm('connection','delete','uuid',ident,check=False)
            if 'path' in locals() and os.path.exists(path): os.unlink(path)

class SetupServer(HTTPServer):
    allow_reuse_address = True
    def handle_error(self, request, client_address):
        log.warning("Setup browser disconnected or request failed")

class Handler(BaseHTTPRequestHandler):
    def setup(self):
        super().setup(); self.connection.settimeout(5)
    def log_message(self,*args): pass
    def page(self,message='',form=True):
        options="".join(f'<option value="{html.escape(x,quote=True)}"></option>' for x in self.server.networks)
        fields=f'''<form method="post" action="/connect"><input type="hidden" name="token" value="{self.server.token}"><label>Home Wi-Fi name<input name="ssid" list="networks" required maxlength="32" autocomplete="off"></label><datalist id="networks">{options}</datalist><label>Wi-Fi password<input id="pw" name="password" type="password" required maxlength="63"></label><label><input style="width:auto" type="checkbox" onchange="document.getElementById('pw').type=this.checked?'text':'password'"> Show password</label><button>Connect</button></form>''' if form else ''
        body=f'''<!doctype html><html lang="en"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Pi-hole Home</title><style>body{{font:18px system-ui;max-width:440px;margin:40px auto;padding:20px}}input,button{{box-sizing:border-box;width:100%;padding:14px;margin:8px 0;font:inherit}}button{{background:#176743;color:white;border:0;border-radius:8px}}</style><h1>Pi-hole Home</h1><p>{html.escape(message)}</p>{fields}<p>Use your 2.4 GHz home Wi-Fi. After connecting, rejoin your home network. If unsuccessful, join PiHole-Setup again and scan the second QR code.</p></html>'''
        self.send_response(200); self.send_header('Content-Type','text/html; charset=utf-8'); self.send_header('Cache-Control','no-store'); self.send_header('Referrer-Policy','no-referrer'); self.send_header('X-Frame-Options','DENY'); self.send_header('X-Content-Type-Options','nosniff'); self.send_header('Content-Security-Policy',"default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; form-action 'self'; frame-ancestors 'none'"); self.end_headers(); self.wfile.write(body.encode())
    def do_GET(self):
        if self.path=='/' and self.headers.get('Host')==IP+':8080':
            self.page(self.server.message)
        else: self.send_error(404)
    def do_POST(self):
        if self.path!='/connect' or self.headers.get('Host')!=IP+':8080': self.send_error(403); return
        if self.server.pending is not None: self.send_error(409); return
        if self.headers.get_content_type()!='application/x-www-form-urlencoded': self.send_error(415); return
        try:
            n=int(self.headers.get('Content-Length','0'))
            if not 0<n<4096: raise ValueError()
            p=parse_qs(self.rfile.read(n).decode(),strict_parsing=True)
            if not secrets.compare_digest(p['token'][0],self.server.token): raise ValueError()
            s=p['ssid'][0]; w=p['password'][0]
            if not 0<len(s.encode())<=32 or not 8<=len(w.encode())<=63 or any(c in s+w for c in '\x00\r\n'): raise ValueError()
        except (ValueError,KeyError,UnicodeError): self.send_error(400); return
        self.server.pending=(s,w)
        self.page('Connecting now. Your phone will disconnect. Wait up to 60 seconds. If PiHole-Setup returns, scan both QR codes again and retry. Otherwise rejoin your home Wi-Fi.',False)

def setup_mode():
    message='Enter your home Wi-Fi details.'
    try:
        networks=scan()
        nm('device','set',IF,'autoconnect','no')
        while True:
            hotspot()
            with SetupServer((IP,8080),Handler) as server:
                server.timeout=1; server.token=secrets.token_urlsafe(32); server.pending=None
                server.message=message; server.networks=networks; server.last_visit=time.monotonic()
                while server.pending is None and time.monotonic()-server.last_visit<RETRY:
                    server.handle_request()
                    if active()!=AP: raise RuntimeError('Hotspot lost')
                pending=server.pending
            down()
            if pending:
                if join(*pending): return
                message='Could not connect. Check the network name and password and try again.'
            else:
                log.info('Setup idle; retrying remembered networks')
                if recover(): return
                networks=scan()
    finally:
        try:
            down()
        finally:
            try: nm('device','set',IF,'autoconnect','yes')
            finally: ftl('start')

def terminate(signum,frame): raise SystemExit(0)

def main():
    signal.signal(signal.SIGTERM,terminate)
    log.info('Pi-hole Home v0.4 starting')
    # Recover DNS after a previous abnormal exit.
    nm('device','set',IF,'autoconnect','yes')
    if active()==AP: down()
    ftl('start')
    policy=RecoveryPolicy()
    while True:
        try:
            forced=os.path.exists(RESET)
            if forced: os.unlink(RESET)
            if policy.should_setup(connected(),forced,time.monotonic()):
                log.info('Entering setup mode (%s)', 'manual request' if forced else 'Wi-Fi unavailable')
                setup_mode(); policy.reset()
            time.sleep(2)
        except Exception as exc:
            log.error('Recovery error: %s',type(exc).__name__)
            try: recover()
            except Exception: log.error('Remembered network recovery failed')
            try: ftl('start')
            except Exception: log.error('Pi-hole restart failed')
            policy.reset(); time.sleep(10)

if __name__=='__main__': main()

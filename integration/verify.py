"""Exercise a real Pi-hole v6 instance in an isolated Docker network."""
import json
import os
import subprocess
import time
from urllib.request import Request, build_opener, ProxyHandler
from dns_wire import query

HOST='127.0.0.1'
PORT=1053
ALLOWED='allowed.pihome.example'
BLOCKED='blocked.pihome.example'
CONTAINER=os.environ['PIHOLE_CI_CONTAINER']

def check(name, expected, tcp=False):
    desired=(0,[expected])
    deadline=time.monotonic()+90
    while True:
        try:
            found=query(HOST,PORT,name,tcp=tcp)
            if found==desired:
                print(f"PASS {'TCP' if tcp else 'UDP'} {name} -> {expected}",flush=True)
                return
        except (OSError, ValueError):
            found='DNS not ready'
        if time.monotonic()>=deadline:
            raise AssertionError(f'{name}: expected {desired!r}, observed {found!r}')
        time.sleep(2)

def cli(*args):
    subprocess.run(['docker','exec',CONTAINER,'pihole',*args],check=True,timeout=90)

def api(path, method='GET', payload=None, sid=None):
    body=json.dumps(payload).encode() if payload is not None else None
    headers={'Content-Type':'application/json'}
    if sid: headers['X-FTL-SID']=sid
    req=Request('http://127.0.0.1:18081/api/'+path,data=body,headers=headers,method=method)
    with build_opener(ProxyHandler({})).open(req,timeout=5) as r:
        data=r.read()
        return json.loads(data) if data else None

def main():
    check(ALLOWED,'192.0.2.10')
    check(BLOCKED,'192.0.2.20')
    cli('deny',BLOCKED)
    check(BLOCKED,'0.0.0.0')
    check(ALLOWED,'192.0.2.10',tcp=True)
    check(BLOCKED,'0.0.0.0',tcp=True)
    auth=api('auth','POST',{'password':os.environ['PIHOLE_CI_PASSWORD']})['session']
    assert auth['valid'] and auth['sid'], 'API authentication failed'
    sid=auth['sid']
    try:
        deadline=time.monotonic()+20
        while True:
            stats=api('stats/summary',sid=sid)['queries']
            if 0 < int(stats['blocked']) <= int(stats['total']): break
            if time.monotonic()>=deadline: raise AssertionError('API did not count blocked queries')
            time.sleep(1)
        print('PASS authenticated API reports blocked queries',flush=True)
    finally:
        api('auth','DELETE',sid=sid)
    # Restart while denylist is populated, then ensure removal restores resolution.
    subprocess.run(['docker','restart',CONTAINER],check=True,timeout=60)
    check(ALLOWED,'192.0.2.10')
    check(BLOCKED,'0.0.0.0')
    cli('deny','remove',BLOCKED)
    check(BLOCKED,'192.0.2.20')
    print('PASS denylist survives restart; removal restores DNS',flush=True)

if __name__=='__main__': main()

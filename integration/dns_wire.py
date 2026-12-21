"""Small deterministic DNS wire helper, for lab tests only."""
import socket
import struct
import secrets

HEADER = struct.Struct('!HHHHHH')
def name_bytes(name):
    return b''.join(bytes([len(x)])+x.encode('ascii') for x in name.rstrip('.').split('.'))+b'\0'

def read_name(data, pos):
    parts=[]; end=None; seen=set()
    while True:
        if pos in seen or pos >= len(data):
            raise ValueError('invalid DNS name')
        seen.add(pos)
        n=data[pos]
        if n & 0xc0 == 0xc0:
            if end is None: end=pos+2
            pos=((n & 0x3f)<<8)|data[pos+1]
        elif n == 0:
            return '.'.join(parts), end if end is not None else pos+1
        elif n > 63 or pos+1+n > len(data):
            raise ValueError('invalid DNS label')
        else:
            parts.append(data[pos+1:pos+1+n].decode('ascii'))
            pos += 1+n

def answer(packet, address_for):
    ident, flags, qd, _, _, _=HEADER.unpack_from(packet)
    if qd!=1 or flags & 0x8000:
        raise ValueError('not a simple query')
    name, pos=read_name(packet,12)
    qtype, qclass=struct.unpack_from('!HH',packet,pos)
    address=address_for(name.lower())
    resource=b''
    if address and qtype==1 and qclass==1:
        resource=b'\xc0\x0c'+struct.pack('!HHIH',1,1,0,4)+socket.inet_aton(address)
    return HEADER.pack(ident,0x8080 | (flags&0x100) | (0 if address else 3),1,int(bool(resource)),0,0)+packet[12:pos+4]+resource

def read_exact(sock, size):
    data=b''
    while len(data)<size:
        chunk=sock.recv(size-len(data))
        if not chunk: raise OSError('connection closed')
        data+=chunk
    return data

def query(host, port, name, tcp=False, timeout=3):
    ident=secrets.randbits(16)
    packet=HEADER.pack(ident,0x100,1,0,0,0)+name_bytes(name)+struct.pack('!HH',1,1)
    if tcp:
        with socket.create_connection((host,port),timeout=timeout) as s:
            s.sendall(struct.pack('!H',len(packet))+packet)
            d=read_exact(s,struct.unpack('!H',read_exact(s,2))[0])
    else:
        with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as s:
            s.settimeout(timeout)
            s.connect((host,port)); s.send(packet); d=s.recv(65535)
    got,flags,qd,an,_,_=HEADER.unpack_from(d)
    if got!=ident or not flags&0x8000 or qd!=1:
        raise ValueError('invalid DNS response')
    received_name,pos=read_name(d,12)
    if received_name.lower()!=name.rstrip('.').lower():
        raise ValueError('wrong DNS question')
    pos+=4; addresses=[]
    for _ in range(an):
        _,pos=read_name(d,pos)
        typ,cls,ttl,length=struct.unpack_from('!HHIH',d,pos)
        pos+=10
        if pos+length>len(d): raise ValueError('truncated RDATA')
        if typ==1 and cls==1 and length==4: addresses.append(socket.inet_ntoa(d[pos:pos+4]))
        pos+=length
    return flags & 15, addresses

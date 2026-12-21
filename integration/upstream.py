"""Isolated synthetic DNS server; this is not the Pi-hole implementation."""
import socketserver
import struct
import threading
from dns_wire import answer, read_exact

def lookup(name):
    return {'allowed.pihome.example':'192.0.2.10','blocked.pihome.example':'192.0.2.20'}.get(name)

class UDP(socketserver.BaseRequestHandler):
    def handle(self):
        packet,sock=self.request
        try: sock.sendto(answer(packet,lookup),self.client_address)
        except (ValueError, struct.error, IndexError, UnicodeError): pass

class TCP(socketserver.BaseRequestHandler):
    def handle(self):
        self.request.settimeout(3)
        try:
            data=read_exact(self.request,struct.unpack('!H',read_exact(self.request,2))[0])
            response=answer(data,lookup)
            self.request.sendall(struct.pack('!H',len(response))+response)
        except (OSError, ValueError, struct.error, IndexError, UnicodeError): pass

def main():
    with socketserver.ThreadingUDPServer(('0.0.0.0',53), UDP) as udp, socketserver.ThreadingTCPServer(('0.0.0.0',53),TCP) as tcp:
        threading.Thread(target=udp.serve_forever,daemon=True).start()
        tcp.serve_forever()

if __name__=='__main__': main()

import pathlib, sys, socketserver, threading, unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'integration'))
from dns_wire import query
from upstream import UDP, TCP

class WireTests(unittest.TestCase):
    def test_actual_udp_and_tcp_sockets(self):
        for cls, handler, tcp in [(socketserver.ThreadingUDPServer,UDP,False),(socketserver.ThreadingTCPServer,TCP,True)]:
            with self.subTest(tcp=tcp), cls(('127.0.0.1',0),handler) as server:
                t=threading.Thread(target=server.serve_forever,daemon=True)
                t.start()
                try:
                    self.assertEqual(query('127.0.0.1',server.server_address[1],'allowed.pihome.example',tcp), (0,['192.0.2.10']))
                    self.assertEqual(query('127.0.0.1',server.server_address[1],'blocked.pihome.example',tcp), (0,['192.0.2.20']))
                    self.assertEqual(query('127.0.0.1',server.server_address[1],'missing.pihome.example',tcp), (3,[]))
                finally:
                    server.shutdown()
                    t.join(2)

import http.client
import threading
import unittest
from urllib.parse import urlencode
from unittest.mock import patch, MagicMock
import manager as m

class RecoveryTests(unittest.TestCase):
    def test_transient_loss_and_full_loss(self):
        policy = m.RecoveryPolicy()
        self.assertFalse(policy.should_setup(False, False, 0))
        self.assertFalse(policy.should_setup(False, False, 119))
        self.assertFalse(policy.should_setup(True, False, 119))
        self.assertFalse(policy.should_setup(False, False, 120))
        self.assertFalse(policy.should_setup(False, False, 239))
        self.assertTrue(policy.should_setup(False, False, 240))
        policy.reset()
        self.assertFalse(policy.should_setup(False, False, 241))
        self.assertTrue(policy.should_setup(True, True, 242))

    def test_wrong_password_then_correct(self):
        servers = []
        def factory(*args):
            s = MagicMock()
            s.__enter__.return_value = s
            def request():
                s.pending = ('Test lab', 'wrongpass' if len(servers)==1 else 'correctpass')
            s.handle_request.side_effect = request
            servers.append(s)
            return s
        with patch.object(m, 'SetupServer', side_effect=factory), \
             patch.object(m, 'scan', return_value=['Test lab']), \
             patch.object(m, 'nm') as nm, patch.object(m, 'hotspot') as ap, \
             patch.object(m, 'down'), patch.object(m, 'ftl') as ftl, \
             patch.object(m, 'active', return_value=m.AP), \
             patch.object(m, 'join', side_effect=[False, True]) as join:
            m.setup_mode()
        self.assertEqual(ap.call_count, 2)
        self.assertIn('Could not connect', servers[1].message)
        self.assertEqual(join.call_count, 2)
        nm.assert_any_call('device','set',m.IF,'autoconnect','yes')
        ftl.assert_called_once_with('start')

    def test_idle_hotspot_retries_saved_network(self):
        server = MagicMock()
        server.__enter__.return_value = server
        with patch.object(m, 'SetupServer', return_value=server), \
             patch.object(m, 'RETRY', 0), patch.object(m, 'scan', return_value=[]), \
             patch.object(m, 'nm'), patch.object(m, 'hotspot'), patch.object(m,'down'), \
             patch.object(m, 'recover', return_value=True) as recover, \
             patch.object(m, 'ftl') as ftl, patch.object(m, 'join') as join:
            m.setup_mode()
        recover.assert_called_once()
        join.assert_not_called()
        ftl.assert_called_once_with('start')

    def test_failed_hotspot_restores_dns(self):
        with patch.object(m,'scan',return_value=[]), patch.object(m,'nm') as nm, \
             patch.object(m,'hotspot',side_effect=RuntimeError('simulated')), \
             patch.object(m,'down'), patch.object(m,'ftl') as ftl:
            with self.assertRaises(RuntimeError):
                m.setup_mode()
        ftl.assert_called_once_with('start')
        nm.assert_any_call('device','set',m.IF,'autoconnect','yes')

    def test_recovery_stops_after_budget(self):
        with patch.object(m,'down'), patch.object(m,'remembered', return_value=['a','b','c']), \
             patch.object(m,'connected', return_value=False), patch.object(m,'nm') as nm, \
             patch.object(m.time,'monotonic',side_effect=[0,0,88]):
            self.assertFalse(m.recover())
        nm.assert_called_once_with('connection','up','uuid','a','ifname',m.IF,wait=20,check=False)

class HttpTests(unittest.TestCase):
    def setUp(self):
        self.server = m.SetupServer(('127.0.0.1',0), m.Handler)
        self.server.token='test-csrf-token'
        self.server.pending=None
        self.server.message='Test setup'
        self.server.networks=['Test lab', '"><img src=x>']
        self.thread=threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.thread.join, 2)
        self.addCleanup(self.server.shutdown)

    def request(self, method='GET', path='/', data=None, host=None, content_type='application/x-www-form-urlencoded'):
        h=http.client.HTTPConnection('127.0.0.1',self.server.server_port,timeout=3)
        try:
            h.request(method,path,body=data,headers={'Host':host or m.IP+':8080','Content-Type':content_type})
            r=h.getresponse()
            return r.status, r.read().decode(), dict(r.getheaders())
        finally:
            h.close()

    def form(self, **overrides):
        data={'token':self.server.token,'ssid':'Test lab','password':'testpassword'}
        data.update(overrides)
        return urlencode(data)

    def test_get_and_no_captive_redirection(self):
        status,body,headers=self.request()
        self.assertEqual(status,200)
        self.assertIn('Test lab',body)
        self.assertIn('&lt;img',body)
        self.assertNotIn('<img src=x>',body)
        self.assertEqual(headers['Cache-Control'],'no-store')
        self.assertEqual(self.request(path='/hotspot-detect.html')[0],404)
        self.assertEqual(self.request(host='captive.apple.com')[0],404)

    def test_valid_post_and_duplicate(self):
        status,body,_=self.request('POST','/connect',self.form())
        self.assertEqual(status,200)
        self.assertEqual(self.server.pending,('Test lab','testpassword'))
        self.assertNotIn('testpassword',body)
        self.assertEqual(self.request('POST','/connect',self.form())[0],409)

    def test_invalid_forms(self):
        for payload in [self.form(token='bad'),self.form(password='short'),self.form(ssid='x'*33),
                        self.form(ssid='a\nb'),self.form(password='a'*64), 'invalid', 'x'*4096]:
            with self.subTest(payload=payload[:15]):
                self.assertEqual(self.request('POST','/connect',payload)[0],400)
                self.assertIsNone(self.server.pending)
        self.assertEqual(self.request('POST','/connect',self.form(),host='attacker.example')[0],403)
        self.assertEqual(self.request('POST','/connect',self.form(),content_type='text/plain')[0],415)

if __name__ == '__main__':
    unittest.main()

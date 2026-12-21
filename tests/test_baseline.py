"""Contract checks for the recorded v0.3 baseline; no Linux network changes."""
import unittest
import manager

class BaselineContract(unittest.TestCase):
    def test_setup_url_and_network(self):
        self.assertEqual(manager.IP, '192.168.4.1')
        self.assertEqual(manager.SSID, 'PiHole-Setup')
        self.assertEqual(manager.DELAY, 120)
        self.assertEqual(manager.RETRY, 300)

if __name__ == '__main__':
    unittest.main()

import unittest
import ipaddress
from unittest.mock import patch
import dashboard

class DashboardTests(unittest.TestCase):
    def test_local_only(self):
        addresses = [ipaddress.ip_interface("192.168.50.10/24")]
        self.assertTrue(dashboard.allowed("192.168.50.24", "192.168.50.10:8081", addresses))
        self.assertFalse(dashboard.allowed("10.0.0.1", "192.168.50.10:8081", addresses))
        self.assertFalse(dashboard.allowed("192.168.50.24", "evil.example", addresses))
        self.assertFalse(dashboard.allowed("192.168.4.3", "192.168.4.1:8081", [ipaddress.ip_interface("192.168.4.1/24")]))
    def test_render_escapes_network(self):
        page = dashboard.render("192.168.50.10", "<script>alert(1)</script>", True, (200, 20))
        self.assertNotIn("<script>", page)
        self.assertIn("200", page)
        self.assertIn("20", page)
    def test_no_credentials_means_no_stats(self):
        with patch.dict("os.environ", {"CREDENTIALS_DIRECTORY":"/unavailable"}):
            self.assertIsNone(dashboard.statistics())

if __name__ == "__main__":
    unittest.main()

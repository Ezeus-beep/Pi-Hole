"""Focused mocked tests; never touch real NetworkManager/systemd."""
import unittest
from unittest.mock import patch, Mock
import manager

class RecoveryTests(unittest.TestCase):
    def test_recover_uses_saved_profile(self):
        with patch.object(manager, "down") as down, patch.object(manager, "remembered", return_value=["saved"]) as saved, patch.object(manager, "connected", side_effect=[False, True]), patch.object(manager, "nm") as nm:
            self.assertTrue(manager.recover())
            down.assert_called_once()
            saved.assert_called_once()
            nm.assert_called_once_with("connection", "up", "uuid", "saved", "ifname", "wlan0", wait=20, check=False)

    def test_failed_setup_restores_ftl_and_autoconnect(self):
        with patch.object(manager, "scan", return_value=[]), patch.object(manager, "nm") as nm, patch.object(manager, "hotspot", side_effect=RuntimeError("test")), patch.object(manager, "down") as down, patch.object(manager, "ftl") as ftl:
            with self.assertRaises(RuntimeError):
                manager.setup_mode()
            down.assert_called_once()
            ftl.assert_called_once_with("start")
            nm.assert_any_call("device", "set", "wlan0", "autoconnect", "no")
            nm.assert_any_call("device", "set", "wlan0", "autoconnect", "yes")

    def test_connected_rejects_setup_network(self):
        with patch.object(manager, "active", return_value=manager.AP):
            self.assertFalse(manager.connected())

if __name__ == "__main__":
    unittest.main()

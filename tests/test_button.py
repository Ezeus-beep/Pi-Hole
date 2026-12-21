import unittest
from reset_button import HoldDetector

class ButtonTest(unittest.TestCase):
    def test_hold_and_release(self):
        d = HoldDetector()
        self.assertFalse(d.sample(True, 0.0))
        self.assertFalse(d.sample(True, 4.99))
        self.assertTrue(d.sample(True, 5.0))
        self.assertFalse(d.sample(True, 8.0))
        self.assertFalse(d.sample(False, 9.0))
        self.assertFalse(d.sample(True, 10.0))
        self.assertTrue(d.sample(True, 15.0))
    def test_short_press(self):
        d = HoldDetector()
        self.assertFalse(d.sample(True, 1.0))
        self.assertFalse(d.sample(False, 4.0))
        self.assertFalse(d.sample(True, 10.0))

if __name__ == "__main__":
    unittest.main()

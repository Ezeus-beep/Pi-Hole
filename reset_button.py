#!/usr/bin/env python3
"""Optional five-second GPIO 17 setup button. No factory reset."""
import time
from pathlib import Path

RESET = Path("/run/pihole-home-reset")
HOLD_SECONDS = 5.0

class HoldDetector:
    def __init__(self):
        self.since = None
        self.fired = False

    def sample(self, pressed, now):
        if not pressed:
            self.since = None
            self.fired = False
            return False
        if self.since is None:
            self.since = now
        if not self.fired and now - self.since >= HOLD_SECONDS:
            self.fired = True
            return True
        return False

def main():
    from gpiozero import Button
    detector = HoldDetector()
    with Button(17, pull_up=True, bounce_time=0.05) as button:
        while True:
            if detector.sample(button.is_pressed, time.monotonic()):
                RESET.touch(mode=0o600, exist_ok=True)
            time.sleep(0.05)

if __name__ == "__main__":
    main()

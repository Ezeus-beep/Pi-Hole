# Optional physical setup button (unverified hardware)

Do not install this feature until the button is available. Use a momentary normally-open switch between BCM GPIO17 (physical pin 11) and ground (physical pin 9). Disconnect power before wiring. Never connect the button to the 5 V or 3.3 V power rail. Confirm physical pin numbering for your board. Install the required GPIO headers or have someone with soldering experience fit them.

With the Pi shut down and wiring confirmed, boot normally and install Raspberry Pi OS packages python3-gpiozero and the compatible GPIO backend. Run `sudo bash tools/install-button.sh` on the test device. The button uses an internal pull-up, ignores short presses, and requests existing Wi-Fi setup mode only once after a five-second hold. It does not erase settings or factory reset the device.

Software hold logic is unit-tested; hardware, service permissions and electrical behavior are not. Disable with `sudo systemctl disable --now pihole-home-button` and power down before removing wires.

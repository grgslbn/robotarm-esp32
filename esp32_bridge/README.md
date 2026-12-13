# ESP32 Wi-Fi bridge

The ESP32 (AZ-Delivery DevKit, ESP32-WROOM-32, CP2102) serves a web page and passes commands to the arm's own controller. It runs on the ESP32, but has not been connected to the arm yet.

## Wiring
Disconnect all power first.

| ESP32 pin | Arm controller | Note |
|---|---|---|
| GND | GND | required |
| 16 (receives) | TX, pin 1 | 5 V signal: **must** go through the divider below, or a level shifter |
| 17 (sends) | RX, pin 0 | check the voltage on RX first, see below |

The empty `BT` socket behind the power jack is the likely place for all three wires. Its exact pins and voltage are not confirmed yet, so do not connect anything to it until [the findings](../docs/findings.md) say so.

Divider for pin 16: 1 kΩ from arm TX to pin 16, and 2 kΩ from pin 16 to GND. Two 1 kΩ resistors in series make the 2 kΩ. This turns 5 V into 3.3 V.

Pin 17: the arm's USB chip may hold RX near 5 V, which is too high for the ESP32. With the arm powered, its USB cable unplugged and the ESP32 not connected, measure from RX (pin 0) to GND:
- About 3.4 V or less: connect pin 17 to RX directly.
- Higher: put a small diode (1N4148 or Schottky) between them, with the striped end towards pin 17. The ESP32 can then pull RX low but never sees the 5 V.

A two-channel 3.3 V / 5 V level shifter replaces both the divider and the diode.

- Power the ESP32 from its own USB cable, not from the arm.
- Unplug the arm's USB cable while the ESP32 is connected: both use the same two pins.

## Build and flash
Copy `secrets.example.h` to `secrets.h` and fill it in. In the Arduino IDE, open `esp32_bridge.ino`, choose the board "ESP32 Dev Module", and upload. The address is printed on the serial monitor at 115200 baud. It is usually http://uarm.local.

Anyone on the same Wi-Fi network can control the arm. Do not expose it to the internet.

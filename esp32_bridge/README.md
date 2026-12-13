# ESP32 Wi-Fi bridge

The ESP32 (AZ-Delivery DevKit, ESP32-WROOM-32, CP2102) serves a web page and passes commands to the arm's own controller. It runs on the ESP32, but has not been connected to the arm yet.

## Wiring
Disconnect all power first.

The arm's empty `BT` socket sits behind its power jack. Seen from the jack, the holes are `TX`, `RX`, `GND`, `5V` from left to right. Connect it through a two-channel 3.3 V / 5 V logic level converter (the common type with `HV` and `LV` sides):

| Arm `BT` socket | Converter, 5 V side | Converter, 3.3 V side | ESP32 pin |
|---|---|---|---|
| 5V | HV | LV | 3V3 |
| GND | GND | GND | GND |
| TX | HV1 | LV1 | 16 (receives) |
| RX | HV2 | LV2 | 17 (sends) |

The arm's 5 V goes only to `HV`, never to an ESP32 pin.

**Not confirmed yet:** `TX` could mean the board's output or the place for a module's output. Leave pin 17 unconnected at first and check that the ESP32 hears the arm's `@1` start-up message on pin 16. If it hears nothing, try `RX` instead.

- Power the ESP32 from its own USB cable, not from the arm.
- Unplug the arm's USB cable while the ESP32 is connected: both use the same two pins.

## Build and flash
Copy `secrets.example.h` to `secrets.h` and fill it in. In the Arduino IDE, open `esp32_bridge.ino`, choose the board "ESP32 Dev Module", and upload. The address is printed on the serial monitor at 115200 baud. It is usually http://uarm.local.

Anyone on the same Wi-Fi network can control the arm. Do not expose it to the internet.

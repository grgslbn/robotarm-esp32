# uArm findings (13 December 2026)

## Board
- ATmega328P with the Optiboot 4.4 bootloader (115200 baud), FTDI FT232R USB serial.
- It originally ran an unidentified 11.6 KB sketch that ignored the uArm commands. The remains of a stock "Metal 2.2.1" install were still in flash behind it.
- It now runs uArm Metal firmware 2.2.1, built from [UArmForArduino](https://github.com/uArm-Developer/UArmForArduino) commit `c704efc`, example `Metal`, with the `arduino:avr` core 1.8.8. The board reports hardware version 2.1.
- Flashing left the calibration EEPROM alone. All three calibration flags were set.
- It is uFactory's own round board, not an Uno with a shield. An empty four-hole socket marked `BT` (Bluetooth) sits behind the `5V ONLY` power jack. Seen from the jack, its labels read `TX`, `RX`, `GND`, `5V` from left to right. Still to check: whether `TX` is the board's output or the place for a module's output, and the signal voltage (5 V is likely).

## Serial protocol
115200 baud, 8N1. Send `#<id> <command>\n`; the reply is `$<id> OK <values>\r\n` or `$<id> E<code>`. The board prints `@1` when it has started.

| Command | Meaning | Tested |
|---|---|---|
| `P203` / `P202` / `P201` | firmware / hardware / device name | yes |
| `P220` | position, `X.. Y.. Z..` in mm | yes |
| `P200` | servo angles, `B.. L.. R.. H..` | yes |
| `P231` / `P233` | pump state / tip sensor | reply only |
| `M210 F<Hz> T<s>` | buzzer | accepted |
| `G0 X Y Z F<mm/s>` | absolute move | yes, repeatable but offset (see below) |
| `G204 X Y Z F<mm/s>` | relative move | yes, drifts (see below) |
| `M231 V1` / `M231 V0` | pump on / off | accepted and state changed, suction not checked |

Speeds from 1 to 99 mm/s are raised to 100. `F0` jumps straight to the target.

## Watch out
- Opening the USB port resets the board, and the firmware then moves the arm to (0, 150, 150).
- A 5 V, 2 A supply got through the test below without a board restart, with no load. The original adapter is 6 V, 1.5 A. Forum posts reportedly call for 5 V at 3 A or more; this has not been checked against an official document.
- On the Mac mini (macOS 26.3) the port was listed, but every attempt to configure it failed with "Invalid argument", at every baud rate. Plugging the arm into another USB port fixed it; the cause is not known.
- The pump is probably not wired up (Georges, 13 December), so the accepted pump commands say nothing about the pump itself.
- With the servos unpowered, all angles read 0, so the reported position means nothing.
- `arduino-cli` hung while reading `~/Documents/Arduino`. Setting `ARDUINO_DIRECTORIES_USER` to another folder avoided it.

## First powered test (5 V, 2 A, no load)
| Step | Measured X, Y, Z (mm) |
|---|---|
| Home, commanded (0, 150, 150) | -9.6, 138.9, 144.1 |
| After +20 mm in Z | -15.8, 132.7, 158.8 |
| After -20 mm in Z | -21.7, 119.2, 131.4 |

The arm ended about 26 mm from where it started. `G204` adds its offset to the *measured* position, so each move builds on the previous error. Use absolute `G0` moves for anything repeatable. The positions come from the servos' own sensors, not an outside measurement.

## Absolute moves (`G0`)
Repeated `G0` moves to the same target landed within about 1.5 mm of each other, with a steady offset of 1 to 1.5 cm from the target. These are also the servos' own readings, and the individual values are not recorded here. Because the offset is steady, it could probably be corrected in software once it has been measured with a ruler.

Run from the Mac mini with servo power on and no load:

| Commanded X, Y, Z (mm) | Measured X, Y, Z (mm) |
|---|---|
| (0, 150, 150), start-up | -9.0, 143.3, 144.7 |
| (0, 150, 170) | -11.7, 143.0, 164.3 |
| (0, 150, 150) | -10.4, 138.0, 143.9 |

Home was 5.6 mm away from the first reading when the arm returned to it, mostly in Y.

## Coordinates and reach
From the firmware source (`uArmController.h` and `.cpp`, commit `c704efc`), not measured on this arm:
- The origin is on the base's turning axis. X is sideways, Y is forwards, Z is up. The shoulder joint is at Z 107.45 mm, so Z 0 is roughly the bottom of the base.
- The position is that of a point 25 mm in front of the wrist joint, not the tip of the attached tool.
- The lower arm is 148.25 mm and the upper arm 160.2 mm. With the firmware's joint limits, the distance from the axis can be about 127 to 344 mm at Z 100, and 129 to 308 mm at Z 200. This ignores the arm's own calibration offsets.
- `G0` only refuses a target with no solution at all. It accepts one that breaks the joint limits, so the control pages set their own limits: X -100 to 100, Y 130 to 200, Z 80 to 180.

## ESP32
ESP32-D0WD-V3, revision 3.1, 4 MB flash. The bridge firmware is installed and starts; it joins the Wi-Fi network and serves the page at http://uarm.local. With no arm wired to it, a move returns "The arm did not answer", as intended. Reading the flash at 460800 baud failed with corrupt data; uploading with the Arduino default settings worked.

## Not tested yet
Suction, the valve, lifting a load, and accuracy against a ruler.

# uArm findings (13 December 2026)

## Board
- ATmega328P with the Optiboot 4.4 bootloader (115200 baud), FTDI FT232R USB serial.
- It originally ran an unidentified 11.6 KB sketch that ignored the uArm commands. The remains of a stock "Metal 2.2.1" install were still in flash behind it.
- It now runs uArm Metal firmware 2.2.1, built from [UArmForArduino](https://github.com/uArm-Developer/UArmForArduino) commit `c704efc`, example `Metal`, with the `arduino:avr` core 1.8.8. The board reports hardware version 2.1.
- Flashing left the calibration EEPROM alone. All three calibration flags were set.

## Serial protocol
115200 baud, 8N1. Send `#<id> <command>\n`; the reply is `$<id> OK <values>\r\n` or `$<id> E<code>`. The board prints `@1` when it has started.

| Command | Meaning | Tested |
|---|---|---|
| `P203` / `P202` / `P201` | firmware / hardware / device name | yes |
| `P220` | position, `X.. Y.. Z..` in mm | yes |
| `P200` | servo angles, `B.. L.. R.. H..` | yes |
| `P231` / `P233` | pump state / tip sensor | reply only |
| `M210 F<Hz> T<s>` | buzzer | accepted |
| `G0 X Y Z F<mm/s>` | absolute move | no |
| `G204 X Y Z F<mm/s>` | relative move | yes, drifts (see below) |
| `M231 V1` / `M231 V0` | pump on / off | accepted and state changed, suction not checked |

Speeds from 1 to 99 mm/s are raised to 100. `F0` jumps straight to the target.

## Watch out
- Opening the USB port resets the board, and the firmware then moves the arm to (0, 150, 150).
- A 5 V, 2 A supply got through the test below without a board restart, with no load. The original adapter is 6 V, 1.5 A. Forum posts reportedly call for 5 V at 3 A or more; this has not been checked against an official document.
- With the servos unpowered, all angles read 0, so the reported position means nothing.
- `arduino-cli` hung while reading `~/Documents/Arduino`. Setting `ARDUINO_DIRECTORIES_USER` to another folder avoided it.

## First powered test (5 V, 2 A, no load)
| Step | Measured X, Y, Z (mm) |
|---|---|
| Home, commanded (0, 150, 150) | -9.6, 138.9, 144.1 |
| After +20 mm in Z | -15.8, 132.7, 158.8 |
| After -20 mm in Z | -21.7, 119.2, 131.4 |

The arm ended about 26 mm from where it started. `G204` adds its offset to the *measured* position, so each move builds on the previous error. Use absolute `G0` moves for anything repeatable. The positions come from the servos' own sensors, not an outside measurement.

## Not tested yet
Absolute moves (`G0`), suction, the valve, lifting a load, and accuracy against a ruler.

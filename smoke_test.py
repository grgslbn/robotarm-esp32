"""uArm Metal smoke test. Reads only, unless --move or --pump is given.

Opening the port resets the board, and firmware 2.2.1 then drives the arm to
(0, 150, 150). With servo power connected, the arm therefore moves on every run.
"""
import argparse
import sys
import time

import pyuarm

HOME = (0, 150, 150)  # where the firmware sends the arm at start-up, in mm


def confirm(question):
    return input(question + " [y/N] ").strip().lower() == "y"


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--port", help="serial port (default: first FTDI port found)")
    p.add_argument("--move", action="store_true", help="raise the arm 20 mm and lower it again")
    p.add_argument("--pump", action="store_true", help="run the pump for 2 seconds")
    args = p.parse_args()

    if not confirm("The arm may move to its home position now. Is the area clear?"):
        return 1

    arm = pyuarm.UArm(port_name=args.port, timeout=5)
    arm.connect()
    try:
        if not arm.connection_state or arm.firmware_version is None:
            print("The arm did not answer.")
            return 1
        time.sleep(3)  # let the start-up move finish
        angles = arm.get_servo_angle()
        print("firmware", arm.firmware_version, "| hardware", arm.hardware_version)
        print("position", arm.get_position(), "| servo angles", angles)

        if not (args.move or args.pump):
            return 0
        if not angles or not any(angles[:3]):
            print("All servo angles read 0, so the servos look unpowered. Stopping here.")
            return 1

        if args.move and confirm("Raise the arm 20 mm and lower it again?"):
            # Absolute moves: relative ones (G204) start from the measured position and drift.
            x, y, z = HOME
            for target in ((x, y, z + 20), HOME):
                # The firmware raises any speed below 100 mm/s to 100.
                print("move to", target, "accepted:", arm.set_position(*target, speed=100, wait=True))
                time.sleep(1)
                print("position", arm.get_position())
        if args.pump and confirm("Run the pump for 2 seconds?"):
            try:
                print("pump on:", arm.set_pump(True, wait=True))
                time.sleep(2)
            finally:
                print("pump off:", arm.set_pump(False, wait=True))
        return 0
    finally:
        arm.disconnect()


if __name__ == "__main__":
    sys.exit(main())

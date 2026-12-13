# Robotarm ESP32

Remote control for a uFactory uArm Metal through an ESP32. The first step is driving the arm over USB.

```sh
./setup.sh
.venv/bin/python smoke_test.py          # read only
.venv/bin/python smoke_test.py --move   # small up and down move
.venv/bin/python smoke_test.py --pump   # pump for 2 seconds
```

## Control from a browser
With the arm on USB and its 5 V adapter plugged in:

```sh
.venv/bin/python web_control.py
```

Open http://localhost:8765, clear the space around the arm and press Connect. The page only works on the computer running the program. The arm moves to its home position when you connect.

The [ESP32 Wi-Fi version](esp32_bridge/README.md) is on hold until the wiring parts are here.

See [docs/findings.md](docs/findings.md) for the board, firmware and serial protocol.

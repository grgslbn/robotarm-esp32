# Robotarm ESP32

Remote control for a uFactory uArm Metal through an ESP32. The first step is driving the arm over USB.

```sh
./setup.sh
.venv/bin/python smoke_test.py          # read only
.venv/bin/python smoke_test.py --move   # small up and down move
.venv/bin/python smoke_test.py --pump   # pump for 2 seconds
```

See [docs/findings.md](docs/findings.md) for the board, firmware and serial protocol.

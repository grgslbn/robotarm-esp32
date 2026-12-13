"""Control the uArm from a browser on this computer, over USB.

Run it, open http://localhost:8765 and press Connect. Connecting resets the
board, and the arm then moves to its home position (0, 150, 150).
"""
import argparse
import json
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import serial
from serial.tools import list_ports

HTTP_PORT = 8765
SPEED = 100  # mm/s; the firmware raises anything slower to this
# Cautious limits in mm around the home position (0, 150, 150).
LIMITS = {"x": (-100, 100), "y": (120, 200), "z": (80, 180)}
HOME = {"x": 0, "y": 150, "z": 150}


class ArmError(Exception):
    """A problem to show on the page."""


class Arm:
    def __init__(self, port=None):
        self.port = port
        self.serial = None
        self.next_id = 1
        self.lock = threading.Lock()

    def connect(self):
        with self.lock:
            if self.serial:
                return
            port = self.port or next((p.device for p in list_ports.comports() if p.vid == 0x0403), None)
            if not port:
                raise ArmError("No arm found. Is its USB cable plugged in?")
            try:
                self.serial = serial.Serial(port, 115200, timeout=0.2, write_timeout=1)
                # The board prints @1 once it has started after the reset.
                deadline = time.monotonic() + 8
                while not self.serial.readline().startswith(b"@1"):
                    if time.monotonic() > deadline:
                        raise ArmError("The arm did not start. Unplug its USB cable and try another port.")
                self._ask("P203")
            except (ArmError, OSError) as e:
                self._close()
                if isinstance(e, ArmError):
                    raise
                raise ArmError(f"Could not open the USB port ({e}). Try another USB port.") from e

    def ask(self, command):
        with self.lock:
            if not self.serial:
                raise ArmError("Not connected.")
            try:
                return self._ask(command)
            except OSError as e:  # includes serial.SerialException
                self._close()
                raise ArmError("The USB connection was lost. Press Connect again.") from e

    def _ask(self, command):
        number = self.next_id
        self.next_id = number % 65535 + 1
        self.serial.write(f"#{number} {command}\n".encode())
        deadline = time.monotonic() + 2
        while time.monotonic() < deadline:
            parts = self.serial.readline().decode(errors="replace").split()
            if parts and parts[0] == f"${number}":
                if parts[1:2] == ["OK"]:
                    return parts[2:]
                raise ArmError(f"The arm refused the command ({' '.join(parts[1:])}).")
        raise ArmError("The arm did not answer.")

    def _close(self):
        if self.serial:
            self.serial.close()
            self.serial = None

    def status(self):
        if not self.serial:
            return {"connected": False}
        position = [float(v[1:]) for v in self.ask("P220")]
        # With the servos unpowered, every angle reads 0.
        powered = any(float(v[1:]) for v in self.ask("P200")[:3])
        return {"connected": True, "powered": powered, "position": position}

    def move(self, data):
        target = {}
        for axis, (low, high) in LIMITS.items():
            value = data.get(axis)
            if type(value) is not int or not low <= value <= high:
                raise ArmError("That position is outside the allowed range.")
            target[axis] = value
        self.ask("G0 X{x} Y{y} Z{z} F{f}".format(f=SPEED, **target))


PAGE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>uArm control</title>
<style>
:root{color-scheme:light dark}
body{font:17px system-ui,sans-serif;max-width:28rem;margin:2rem auto;padding:0 1rem}
fieldset{border:0;padding:0;margin:0}
label{display:block;margin:1.2rem 0}
label span,#pos{font-variant-numeric:tabular-nums}
label span{float:right}
input{width:100%;height:2rem}
button{font:inherit;padding:.8rem;margin:.3rem 0;width:100%}
#stop{background:#b3261e;color:#fff;border:0;border-radius:6px}
#stop:disabled{opacity:.4}
#msg{min-height:3em}
</style></head><body>
<h1>uArm control</h1>
<div id="start">
<p>Clear the space around the arm first. When you connect, it moves to its home position.</p>
<button id="connect">Connect</button>
</div>
<fieldset id="controls" disabled>
<label>Left / right (X) <span id="vx"></span><input id="x" type="range"></label>
<label>Reach (Y) <span id="vy"></span><input id="y" type="range"></label>
<label>Height (Z) <span id="vz"></span><input id="z" type="range"></label>
<button id="stop">Stop</button>
<button id="home">Go to home position</button>
</fieldset>
<p id="pos"></p>
<p id="msg" role="status"></p>
<script>
const LIMITS=__LIMITS__,HOME=__HOME__,AXES=['x','y','z'];
const $=id=>document.getElementById(id);
const say=t=>$('msg').textContent=t;
const show=()=>AXES.forEach(a=>$('v'+a).textContent=$(a).value+' mm');
const setHome=()=>{AXES.forEach(a=>$(a).value=HOME[a]);show()};
AXES.forEach(a=>{[$(a).min,$(a).max]=LIMITS[a];$(a).oninput=show;$(a).onchange=move});
setHome();
async function send(path,data){
  try{
    const r=await fetch(path,{method:'POST',headers:{'X-Arm':'1'},body:JSON.stringify(data||{})});
    const t=await r.text();say(t);return r.ok;
  }catch(e){say('The control program is not running.');return false}
}
function move(){say('Sending...');return send('/move',Object.fromEntries(AXES.map(a=>[a,+$(a).value])))}
$('stop').onclick=()=>send('/stop');
$('home').onclick=()=>{setHome();move()};
$('connect').onclick=async()=>{
  $('connect').disabled=true;say('Connecting. The arm may move now.');
  if(await send('/connect'))setHome();
  $('connect').disabled=false;refresh();
};
async function refresh(){
  let s={connected:false};
  try{
    const r=await fetch('/status');
    if(r.ok)s=await r.json();else{$('pos').textContent=await r.text();return}
  }catch(e){say('The control program is not running.')}
  $('controls').disabled=!s.connected;$('start').hidden=s.connected;
  $('pos').textContent=!s.connected?'':!s.powered?'The servos have no power. Plug in the arm\\'s 5 V adapter.':
    'Measured position: '+AXES.map((a,i)=>a.toUpperCase()+' '+s.position[i].toFixed(0)).join(', ')+' mm';
}
(async function loop(){await refresh();setTimeout(loop,1000)})();
</script></body></html>
""".replace("__LIMITS__", json.dumps(LIMITS)).replace("__HOME__", json.dumps(HOME))


def make_handler(arm, http_port):
    hosts = {f"localhost:{http_port}", f"127.0.0.1:{http_port}"}

    class Handler(BaseHTTPRequestHandler):
        def reply(self, code, text, kind="text/plain"):
            body = text.encode()
            self.send_response(code)
            self.send_header("Content-Type", kind + "; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def allowed(self):
            # Keeps other websites from reaching the arm through this browser.
            return self.headers.get("Host") in hosts

        def do_GET(self):
            if not self.allowed():
                self.reply(403, "Not allowed.")
            elif self.path == "/":
                self.reply(200, PAGE, "text/html")
            elif self.path == "/status":
                try:
                    self.reply(200, json.dumps(arm.status()), "application/json")
                except ArmError as e:
                    self.reply(502, str(e))
            else:
                self.reply(404, "Not found.")

        def do_POST(self):
            if not self.allowed() or self.headers.get("X-Arm") != "1":
                self.reply(403, "Not allowed.")
                return
            try:
                data = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or "{}")
                if self.path == "/connect":
                    arm.connect()
                    self.reply(200, "Connected.")
                elif self.path == "/move":
                    arm.move(data)
                    self.reply(200, "Move accepted.")
                elif self.path == "/stop":
                    arm.ask("G203")
                    self.reply(200, "Stop accepted.")
                else:
                    self.reply(404, "Not found.")
            except ArmError as e:
                self.reply(502, str(e))
            except (ValueError, AttributeError):
                self.reply(400, "Bad request.")

        def log_message(self, *args):
            pass

    return Handler


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--port", help="serial port (default: first FTDI port found)")
    p.add_argument("--http-port", type=int, default=HTTP_PORT)
    args = p.parse_args()
    server = ThreadingHTTPServer(("127.0.0.1", args.http_port), make_handler(Arm(args.port), args.http_port))
    print(f"Open http://localhost:{args.http_port} (Ctrl-C to quit)", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())

#pragma once
static const char PAGE[] PROGMEM = R"HTML(<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>uArm</title>
<style>
:root{color-scheme:light dark}
body{font:17px system-ui,sans-serif;max-width:26rem;margin:2rem auto;padding:0 1rem}
label{display:block;margin:1.2rem 0}
label span{float:right;font-variant-numeric:tabular-nums}
input{width:100%;height:2rem}
button{font:inherit;padding:.8rem;margin:.3rem 0;width:100%}
#stop{background:#b3261e;color:#fff;border:0;border-radius:6px}
#msg{min-height:3em}
</style></head><body>
<h1>uArm</h1>
<label>Left / right (X) <span id="vx"></span><input id="x" type="range" min="-100" max="100" value="0"></label>
<label>Reach (Y) <span id="vy"></span><input id="y" type="range" min="120" max="200" value="150"></label>
<label>Height (Z) <span id="vz"></span><input id="z" type="range" min="80" max="180" value="150"></label>
<button id="stop">Stop</button>
<button id="home">Go to home position</button>
<button id="pump">Pump on</button>
<p id="msg" role="status">Move a slider; the arm moves when you let go.</p>
<script>
const $=id=>document.getElementById(id);let pump=false;
const show=()=>['x','y','z'].forEach(a=>$('v'+a).textContent=$(a).value+' mm');
async function send(path,data){
  $('msg').textContent='Sending...';
  try{
    const r=await fetch(path,{method:'POST',headers:{'X-Arm':'1'},body:new URLSearchParams(data||{})});
    $('msg').textContent=await r.text();return r.ok;
  }catch(e){$('msg').textContent='No connection to the ESP32.';return false}
}
const move=()=>send('/move',{x:$('x').value,y:$('y').value,z:$('z').value});
['x','y','z'].forEach(a=>{$(a).oninput=show;$(a).onchange=move});
$('stop').onclick=()=>send('/stop');
$('home').onclick=()=>{$('x').value=0;$('y').value=150;$('z').value=150;show();move()};
$('pump').onclick=async()=>{if(await send('/pump',{on:pump?0:1})){pump=!pump;$('pump').textContent=pump?'Pump off':'Pump on'}};
show();
</script></body></html>)HTML";

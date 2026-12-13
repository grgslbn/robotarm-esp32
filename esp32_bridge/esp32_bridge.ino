// Wi-Fi bridge for the uArm Metal: serves a control page and forwards commands
// to the arm's own controller over serial. See README.md for the wiring.
#include <ESPmDNS.h>
#include <WebServer.h>
#include <WiFi.h>

#include "page.h"
#include "secrets.h"

const int ARM_RX = 16;  // from Arduino TX (pin 1), through a level shifter or divider
const int ARM_TX = 17;  // to Arduino RX (pin 0)

// Cautious limits in mm around the home position (0, 150, 150); keep page.h in step.
const int X_MIN = -100, X_MAX = 100;
const int Y_MIN = 120, Y_MAX = 200;
const int Z_MIN = 80, Z_MAX = 180;
const int SPEED = 100;  // mm/s; the firmware raises anything slower to this

WebServer server(80);
unsigned int nextId = 1;

// Sends one command and waits for its "$<id> ..." reply. Empty string on timeout.
String ask(const String &command) {
  const unsigned int id = nextId;
  nextId = nextId == 65535 ? 1 : nextId + 1;
  while (Serial2.available()) Serial2.read();  // drop stale input
  Serial2.printf("#%u %s\n", id, command.c_str());

  const String prefix = "$" + String(id) + " ";
  String line;
  const unsigned long start = millis();
  while (millis() - start < 1500) {
    while (Serial2.available()) {
      const char c = Serial2.read();
      if (c == '\n') {
        line.trim();
        if (line.startsWith(prefix)) return line.substring(prefix.length());
        line = "";
      } else if (line.length() < 80) {
        line += c;
      }
    }
    delay(1);
  }
  return "";
}

void run(const String &command, const char *done) {
  const String reply = ask(command);
  if (reply.startsWith("OK")) {
    server.send(200, "text/plain", done);
  } else if (reply == "") {
    server.send(504, "text/plain", "The arm did not answer. Check its power and the wiring.");
  } else {
    server.send(502, "text/plain", "The arm refused the command (" + reply + ").");
  }
}

// The custom header keeps other websites from sending commands through a visitor's browser.
bool allowed() {
  if (server.header("X-Arm") == "1") return true;
  server.send(403, "text/plain", "Missing X-Arm header.");
  return false;
}

// Reads a whole number and checks its range.
bool readArg(const char *name, int low, int high, int &value) {
  const String text = server.arg(name);
  char *end;
  const long n = strtol(text.c_str(), &end, 10);
  if (text == "" || *end != '\0' || n < low || n > high) return false;
  value = n;
  return true;
}

void handleMove() {
  if (!allowed()) return;
  int x, y, z;
  if (!readArg("x", X_MIN, X_MAX, x) || !readArg("y", Y_MIN, Y_MAX, y) || !readArg("z", Z_MIN, Z_MAX, z)) {
    server.send(400, "text/plain", "That position is outside the allowed range.");
    return;
  }
  char command[48];
  snprintf(command, sizeof command, "G0 X%d Y%d Z%d F%d", x, y, z, SPEED);
  run(command, "Move accepted.");
}

void handlePump() {
  if (!allowed()) return;
  int on;
  if (!readArg("on", 0, 1, on)) {
    server.send(400, "text/plain", "Use on=0 or on=1.");
    return;
  }
  run(on ? "M231 V1" : "M231 V0", on ? "Pump switched on." : "Pump switched off.");
}

void handleStop() {
  if (allowed()) run("G203", "Stop accepted.");
}

void connectWifi() {
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  for (int i = 0; i < 60 && WiFi.status() != WL_CONNECTED; i++) delay(250);
  if (WiFi.status() == WL_CONNECTED) {
    Serial.print("Open http://uarm.local or http://");
    Serial.println(WiFi.localIP());
  } else {
    WiFi.mode(WIFI_AP);
    if (WiFi.softAP(AP_SSID, AP_PASSWORD)) {
      Serial.println("Could not join Wi-Fi. Join network " AP_SSID " and open http://192.168.4.1");
    } else {
      Serial.println("Could not start the fallback network. Is AP_PASSWORD at least 8 characters?");
    }
  }
  MDNS.begin("uarm");
}

void setup() {
  Serial.begin(115200);  // messages for a computer on the ESP32's USB port
  Serial2.begin(115200, SERIAL_8N1, ARM_RX, ARM_TX);
  connectWifi();

  const char *headers[] = {"X-Arm"};
  server.collectHeaders(headers, 1);
  server.on("/", HTTP_GET, [] { server.send_P(200, "text/html", PAGE); });
  server.on("/move", HTTP_POST, handleMove);
  server.on("/pump", HTTP_POST, handlePump);
  server.on("/stop", HTTP_POST, handleStop);
  server.begin();
}

void loop() {
  server.handleClient();
  delay(1);
}

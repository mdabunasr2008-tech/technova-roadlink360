/*
 * RoadLink 360 - ESP32 warning unit firmware (prototype)
 * Team Technova - Road Safety Hackathon 2027
 *
 * Receives warning state from the edge computer over USB serial (115200 baud) and drives
 * an amber lamp, a red lamp and a buzzer. Protocol, one ASCII line each:
 *     W,<level 0-3>,<CODE>     0 none, 1 advisory, 2 warning, 3 critical
 *     H                        heartbeat (sent about once a second)
 *
 * Fail-safe behaviour:
 *   - Lamp test at power-up.
 *   - If the heartbeat stops for LINK_TIMEOUT_MS, the unit shows a slow amber "caution" blink
 *     instead of going dark, so a dead link is visible and does not look like "all clear".
 *   - A warning that is not refreshed for MAX_HOLD_MS is cleared, so it cannot stick on.
 *
 * Wiring note: do NOT drive real LED panels or loud sirens from the GPIO pins directly.
 * Use a logic-level MOSFET or relay driver and a suitable supply. Verify all voltages and
 * currents against your parts' datasheets before connecting anything.
 */
#include <Arduino.h>

const uint8_t PIN_AMBER  = 25;
const uint8_t PIN_RED    = 26;
const uint8_t PIN_BUZZER = 27;

const unsigned long LINK_TIMEOUT_MS = 5000;
const unsigned long MAX_HOLD_MS     = 15000;

enum Level : uint8_t { L_NONE = 0, L_ADVISORY = 1, L_WARNING = 2, L_CRITICAL = 3 };

Level level = L_NONE;
unsigned long lastRxMs = 0;
unsigned long lastWarnMs = 0;
bool linkSeen = false;

char lineBuf[48];
uint8_t lineLen = 0;

void setOutputs(bool amber, bool red, bool buzzer) {
  digitalWrite(PIN_AMBER, amber ? HIGH : LOW);
  digitalWrite(PIN_RED, red ? HIGH : LOW);
  digitalWrite(PIN_BUZZER, buzzer ? HIGH : LOW);
}

// True during the first half of each period.
bool phase(unsigned long periodMs) {
  return (millis() % periodMs) < (periodMs / 2);
}

void handleLine(const char *s) {
  lastRxMs = millis();
  linkSeen = true;
  if (s[0] == 'W' && s[1] == ',') {
    int v = atoi(s + 2);
    if (v >= 0 && v <= 3) {
      level = (Level)v;
      lastWarnMs = millis();
    }
  }
  // 'H' needs no action beyond refreshing lastRxMs.
}

void readSerial() {
  while (Serial.available() > 0) {
    char c = (char)Serial.read();
    if (c == '\n' || c == '\r') {
      if (lineLen > 0) {
        lineBuf[lineLen] = '\0';
        handleLine(lineBuf);
        lineLen = 0;
      }
    } else if (lineLen < sizeof(lineBuf) - 1) {
      lineBuf[lineLen++] = c;
    } else {
      lineLen = 0;  // overlong line: discard
    }
  }
}

void render() {
  unsigned long now = millis();

  if (level != L_NONE && now - lastWarnMs > MAX_HOLD_MS) {
    level = L_NONE;  // stale warning
  }

  bool linkLost = linkSeen && (now - lastRxMs > LINK_TIMEOUT_MS);
  if (linkLost) {
    setOutputs(phase(2000), false, false);  // slow amber caution blink
    return;
  }

  switch (level) {
    case L_ADVISORY:
      setOutputs(phase(1000), false, false);
      break;
    case L_WARNING:
      setOutputs(phase(400), false, false);
      break;
    case L_CRITICAL:
      setOutputs(phase(240), !phase(240), phase(480));
      break;
    default:
      setOutputs(false, false, false);
      break;
  }
}

void setup() {
  pinMode(PIN_AMBER, OUTPUT);
  pinMode(PIN_RED, OUTPUT);
  pinMode(PIN_BUZZER, OUTPUT);
  Serial.begin(115200);
  setOutputs(true, true, false);  // lamp test (buzzer stays off)
  delay(800);
  setOutputs(false, false, false);
}

void loop() {
  readSerial();
  render();
}

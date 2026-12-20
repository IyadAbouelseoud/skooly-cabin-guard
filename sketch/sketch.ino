// Skooly CabinGuard: STM32U585 side of the Arduino UNO Q.
//
// Job: sample the Modulino sensors, drive Buzzer / Pixels / Vibro, and fail safe.
// If the Linux app stops sending heartbeats while a trip is active, this sketch
// switches to the FAULT pattern on its own, so a crash can never leave a calm
// or "clear" signal showing.
//
// PROVISIONAL API NOTES (confirm on the installed libraries before the demo,
// see docs/OPEN_QUESTIONS.md Q3-Q5):
//   - Bridge: Bridge.begin(), Bridge.provide(), Bridge.provide_safe(), Bridge.update()
//     as in public UNO Q examples (Arduino_RouterBridge).
//   - Modulino method names below follow the Arduino_Modulino examples; Light and
//     Movement getters changed between library versions, so open the installed
//     examples (File > Examples > Modulino) and adjust the lines marked VERIFY.
//   - Messages from the sketch must stay under 256 bytes: get_snapshot returns
//     a short CSV string, never JSON.

#include <Arduino_RouterBridge.h>
#include <Arduino_Modulino.h>

ModulinoThermo thermo;
ModulinoDistance distance;
ModulinoMovement movement;
ModulinoLight light;
ModulinoBuzzer buzzer;
ModulinoPixels pixels;
ModulinoVibro vibro;

// Must match python/cabinguard/alerts.py
enum Pattern {
  P_OFF = 0, P_READY = 1, P_SCANNING = 2, P_URGENT = 3, P_URGENT_ESCALATED = 4,
  P_RECHECK = 5, P_CLEAR_CANDIDATE = 6, P_FAULT = 7, P_CONFIRMED = 8
};

volatile int requestedPattern = P_OFF;
volatile unsigned long lastHeartbeatMs = 0;
volatile bool heartbeatSeen = false;
const unsigned long HEARTBEAT_TIMEOUT_MS = 3000;  // keep equal to policy.json heartbeat_timeout_ms

bool okThermo = false, okDistance = false, okMovement = false, okLight = false;
bool okBuzzer = false, okPixels = false, okVibro = false;

float tC = 0, rh = 0, lightRel = 0, distMm = 0, moveG = 0;
bool validT = false, validL = false, validD = false, validM = false, validH = false;
unsigned long lastSampleMs = 0;
float lightCalibration = 0;  // brightest reading seen at startup, so light is relative (0..1)

// ---------------------------------------------------------------- Bridge calls
String get_snapshot() {
  int flags = (validT ? 1 : 0) | (validL ? 2 : 0) | (validD ? 4 : 0) | (validM ? 8 : 0) | (validH ? 16 : 0);
  unsigned long age = millis() - lastSampleMs;
  // "t_c,rh,light_rel,dist_mm,move_g,flags,age_ms" (about 40 bytes)
  return String(tC, 2) + "," + String(rh, 1) + "," + String(lightRel, 3) + "," + String(distMm, 0) + "," +
         String(moveG, 3) + "," + String(flags) + "," + String(age);
}

void set_alert(int pattern) { requestedPattern = pattern; }

void heartbeat(int counter) {
  (void)counter;
  lastHeartbeatMs = millis();
  heartbeatSeen = true;
}

// --------------------------------------------------------------------- Sensors
void sampleSensors() {
  if (okThermo) {
    tC = thermo.getTemperature();
    rh = thermo.getHumidity();
    validT = !isnan(tC);
    validH = !isnan(rh);
  }
  if (okDistance && distance.available()) {
    distMm = distance.get();  // VERIFY: units are millimetres on the installed library
    validD = distMm > 0;
  }
  if (okMovement) {
    movement.update();
    float x = movement.getX(), y = movement.getY(), z = movement.getZ();  // VERIFY getter names (g units)
    float mag = sqrt(x * x + y * y + z * z);
    moveG = fabs(mag - 1.0);  // deviation from gravity at rest
    validM = mag > 0.2;       // all zeros means the sensor is not really answering
  }
  if (okLight) {
    light.update();
    float al = light.getAL();  // VERIFY: ambient light getter on the installed library
    if (al > lightCalibration) lightCalibration = al;
    lightRel = lightCalibration > 0 ? al / lightCalibration : 0;
    validL = lightCalibration > 0;
  }
  lastSampleMs = millis();
}

// --------------------------------------------------------------------- Outputs
void fill(int r, int g, int b, int brightness) {
  if (!okPixels) return;
  for (int i = 0; i < 8; i++) pixels.set(i, ModulinoColor(r, g, b), brightness);
  pixels.show();
}

void showPattern(int p, unsigned long now) {
  bool blinkFast = (now / 200) % 2;
  bool blinkSlow = (now / 600) % 2;
  switch (p) {
    case P_READY:           fill(255, 255, 255, 5); break;
    case P_SCANNING:        fill(0, 0, 0, 0); if (okPixels) { pixels.set((now / 120) % 8, ModulinoColor(0, 80, 255), 40); pixels.show(); } break;
    case P_URGENT:          fill(blinkFast ? 255 : 0, 0, 0, 60); if (okBuzzer && blinkFast) buzzer.tone(2000, 150); if (okVibro && blinkSlow) vibro.on(300); break;
    case P_URGENT_ESCALATED:fill(255, 0, 0, blinkFast ? 100 : 20); if (okBuzzer) buzzer.tone(2600, 250); if (okVibro) vibro.on(600); break;
    case P_RECHECK:         fill(255, 150, 0, 40); if (okBuzzer && (now % 2000) < 60) buzzer.tone(900, 120); break;
    case P_CLEAR_CANDIDATE: fill(0, 200, 180, blinkSlow ? 40 : 15); break;
    case P_FAULT:           fill(180, 0, 255, blinkSlow ? 60 : 10); if (okBuzzer && (now % 3000) < 450 && ((now % 3000) / 150) % 2 == 0) buzzer.tone(600, 100); break;
    case P_CONFIRMED:       fill(0, 255, 0, 30); break;
    default:                fill(0, 0, 0, 0); break;
  }
}

// ------------------------------------------------------------------------ Main
void setup() {
  Bridge.begin();
  Modulino.begin();
  okThermo = thermo.begin();
  okDistance = distance.begin();
  okMovement = movement.begin();
  okLight = light.begin();
  okBuzzer = buzzer.begin();
  okPixels = pixels.begin();
  okVibro = vibro.begin();

  // Short handlers only. Output changes happen in loop(), never inside a callback.
  Bridge.provide("get_snapshot", get_snapshot);
  Bridge.provide_safe("set_alert", set_alert);
  Bridge.provide("heartbeat", heartbeat);
}

unsigned long lastDrawMs = 0;

void loop() {
  unsigned long now = millis();
  if (now - lastSampleMs >= 200) sampleSensors();

  int p = requestedPattern;
  bool tripActive = (p != P_OFF);
  // Fail safe: once the Linux side has spoken, silence during a trip means FAULT.
  if (heartbeatSeen && tripActive && now - lastHeartbeatMs > HEARTBEAT_TIMEOUT_MS) p = P_FAULT;

  if (now - lastDrawMs >= 50) {
    showPattern(p, now);
    lastDrawMs = now;
  }
}

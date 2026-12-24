// Skooly CabinGuard: the small, fast half of the Arduino UNO Q.
//
// What it does, over and over:
//   1. reads the four sensors (temperature, distance, movement, light)
//   2. drives the lights, the buzzer and the vibration motor
//   3. watches the big half: if Linux goes silent during a trip, it raises the
//      purple FAULT alarm by itself, so a crash can never look like "all clear"
//
// Plug the Modulinos in any order. A part that is missing is tried again every
// three seconds, so plugging it in while the app runs is enough.

#include <Arduino_RouterBridge.h>
#include <Arduino_Modulino.h>

ModulinoThermo thermo;
ModulinoDistance distance;
ModulinoMovement movement;
ModulinoLight light;
ModulinoBuzzer buzzer;
ModulinoPixels pixels;
ModulinoVibro vibro;

// Same names and numbers as python/cabinguard/alerts.py (a test checks this).
enum Pattern {
  P_OFF = 0, P_READY = 1, P_SCANNING = 2, P_URGENT = 3, P_URGENT_ESCALATED = 4,
  P_RECHECK = 5, P_CLEAR_CANDIDATE = 6, P_FAULT = 7, P_CONFIRMED = 8
};

const unsigned long HEARTBEAT_TIMEOUT_MS = 3000;  // same as heartbeat_timeout_ms in policy.json
const unsigned long SAMPLE_EVERY_MS = 200;
const unsigned long PLUG_CHECK_EVERY_MS = 3000;
const unsigned long OUTPUT_TEST_MS = 3000;

int requestedPattern = P_OFF;
unsigned long lastHeartbeatMs = 0;
bool heartbeatSeen = false;
unsigned long outputTestStartMs = 0;
bool outputTestRunning = false;

bool okThermo = false, okDistance = false, okMovement = false, okLight = false;
bool okBuzzer = false, okPixels = false, okVibro = false;

float tC = 0, rh = 0, lightRel = 0, distMm = 0, moveG = 0;
bool validT = false, validH = false, validL = false, validD = false, validM = false;
unsigned long lastSampleMs = 0, lastPlugCheckMs = 0, lastDrawMs = 0;
float brightest = 0;  // brightest light seen so far; readings are shown as a share of it (0 to 1)

// ------------------------------------------------- Calls that Python can make
// All are registered with provide_safe, so they run between two passes of loop()
// and never in the middle of a sensor reading.

String get_snapshot() {
  int flags = (validT ? 1 : 0) | (validL ? 2 : 0) | (validD ? 4 : 0) | (validM ? 8 : 0) | (validH ? 16 : 0);
  // "t_c,rh,light_rel,dist_mm,move_g,flags,age_ms", about 40 characters
  return String(tC, 2) + "," + String(rh, 1) + "," + String(lightRel, 3) + "," + String(distMm, 0) + "," +
         String(moveG, 3) + "," + String(flags) + "," + String(millis() - lastSampleMs);
}

int get_parts() {
  // One bit per part, in the order of PARTS in python/cabinguard/hardware/base.py
  bool parts[] = {okThermo, okDistance, okMovement, okLight, okBuzzer, okPixels, okVibro};
  int bits = 0;
  for (int i = 0; i < 7; i++) if (parts[i]) bits |= 1 << i;
  return bits;
}

bool set_alert(int pattern) {
  requestedPattern = pattern;
  return true;
}

bool test_outputs() {
  outputTestStartMs = millis();
  outputTestRunning = true;
  return true;
}

bool heartbeat(int counter) {
  (void)counter;
  lastHeartbeatMs = millis();
  heartbeatSeen = true;
  return true;
}

// ------------------------------------------------------------- Plugged in or not
bool answers(uint8_t address) {
  Wire1.beginTransmission(address);  // Wire1 is the Qwiic connector on the UNO Q
  return Wire1.endTransmission() == 0;
}

void checkPlugs() {
  // Sensors are asked every time, so an unplugged one is noticed.
  okThermo = answers(0x44) && (okThermo || thermo.begin());
  okDistance = answers(0x29) && (okDistance || distance.begin());
  okMovement = answers(0x6A) && (okMovement || movement.begin());
  okLight = answers(0x53) && (okLight || light.begin());
  if (!okBuzzer) okBuzzer = buzzer.begin();
  if (!okPixels) okPixels = pixels.begin();
  if (!okVibro) okVibro = vibro.begin();
}

// ---------------------------------------------------------------------- Sensors
void sampleSensors() {
  validT = validH = validL = validD = validM = false;  // missing until proven otherwise
  if (okThermo) {
    tC = thermo.getTemperature();
    rh = thermo.getHumidity();
    validT = !isnan(tC);
    validH = !isnan(rh);
  }
  if (okDistance && distance.available()) {
    distMm = distance.get();
    validD = distMm > 0;
  }
  if (okMovement && movement.update()) {
    float x = movement.getX(), y = movement.getY(), z = movement.getZ();
    float g = sqrt(x * x + y * y + z * z);
    moveG = fabs(g - 1.0);           // a still bus feels exactly 1 g
    validM = !isnan(g) && g > 0.2;  // all zeros means the sensor is not really answering
  }
  if (okLight) {
    light.update();
    float now = light.getAL();
    if (now > brightest) brightest = now;
    lightRel = brightest > 0 ? now / brightest : 0;
    validL = brightest > 0;
  }
  lastSampleMs = millis();
}

// ---------------------------------------------------------------------- Outputs
void fill(int r, int g, int b, int brightness) {
  if (!okPixels) return;
  for (int i = 0; i < 8; i++) pixels.set(i, ModulinoColor(r, g, b), brightness);
  pixels.show();
}

void beep(int hz, int ms) { if (okBuzzer) buzzer.tone(hz, ms); }
void buzz(int ms) { if (okVibro) vibro.on(ms); }

void showPattern(int p, unsigned long now) {
  static unsigned long lastSound = 0;
  bool fast = (now / 200) % 2, slow = (now / 600) % 2;
  bool soundDue = false;
  // One sound per period, so the I2C cable is not flooded with repeats.
  unsigned long period = p == P_URGENT ? 400 : p == P_URGENT_ESCALATED ? 300 : p == P_RECHECK ? 2000 : p == P_FAULT ? 1500 : 0;
  if (period && now - lastSound >= period) {
    soundDue = true;
    lastSound = now;
  }
  switch (p) {
    case P_READY:            fill(255, 255, 255, 5); break;
    case P_SCANNING:
      if (okPixels) {
        for (int i = 0; i < 8; i++) pixels.set(i, ModulinoColor(0, 80, 255), i == (int)((now / 120) % 8) ? 40 : 0);
        pixels.show();
      }
      break;
    case P_URGENT:           fill(255, 0, 0, fast ? 60 : 0); if (soundDue) { beep(2000, 200); buzz(200); } break;
    case P_URGENT_ESCALATED: fill(255, 0, 0, fast ? 100 : 20); if (soundDue) { beep(2600, 280); buzz(280); } break;
    case P_RECHECK:          fill(255, 150, 0, 40); if (soundDue) beep(900, 120); break;
    case P_CLEAR_CANDIDATE:  fill(0, 200, 180, slow ? 40 : 15); break;
    case P_FAULT:            fill(180, 0, 255, slow ? 60 : 10); if (soundDue) beep(600, 300); break;
    case P_CONFIRMED:        fill(0, 255, 0, 30); break;
    default:                 fill(0, 0, 0, 0); break;
  }
}

void showOutputTest(unsigned long t) {
  static int lastStep = -1;
  int step = t / 500;  // red, green, blue, red, green, blue
  int c = step % 3;
  fill(c == 0 ? 255 : 0, c == 1 ? 255 : 0, c == 2 ? 255 : 0, 40);
  if (step != lastStep) {
    beep(800 + 300 * step, 200);
    buzz(200);
    lastStep = step;
  }
}

// ------------------------------------------------------------------------- Main
void setup() {
  Modulino.begin();
  checkPlugs();
  Bridge.begin();
  Bridge.provide_safe("get_snapshot", get_snapshot);
  Bridge.provide_safe("get_parts", get_parts);
  Bridge.provide_safe("set_alert", set_alert);
  Bridge.provide_safe("test_outputs", test_outputs);
  Bridge.provide_safe("heartbeat", heartbeat);
}

void loop() {
  unsigned long now = millis();
  if (now - lastPlugCheckMs >= PLUG_CHECK_EVERY_MS) {
    checkPlugs();
    lastPlugCheckMs = now;
  }
  if (now - lastSampleMs >= SAMPLE_EVERY_MS) sampleSensors();
  if (now - lastDrawMs < 50) return;
  lastDrawMs = now;

  if (outputTestRunning && now - outputTestStartMs < OUTPUT_TEST_MS) {
    showOutputTest(now - outputTestStartMs);
    return;
  }
  outputTestRunning = false;

  int p = requestedPattern;
  // Fail safe: once Linux has spoken, silence during a trip means FAULT.
  if (heartbeatSeen && p != P_OFF && now - lastHeartbeatMs > HEARTBEAT_TIMEOUT_MS) p = P_FAULT;
  showPattern(p, now);
}

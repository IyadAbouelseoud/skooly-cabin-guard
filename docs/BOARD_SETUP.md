# Board setup: Arduino UNO Q 4GB

Do the "before the venue" part at home with internet. At the venue everything runs offline.

## Before the venue (internet needed)

1. **First boot.** Connect the UNO Q by USB-C to a laptop with Arduino App Lab installed. Follow App Lab's first-time setup (network, password, updates). Updating the board image is a human decision: do it at home, never during the event.
2. **Find the board on the network.** App Lab shows its IP. Test: `ssh arduino@<board-ip>`.
3. **Python packages for the Edge Impulse route** (only if you use `.eim`):
   ```bash
   pip install --no-cache-dir edge_impulse_linux opencv-python-headless
   ```
   If the system Python refuses installs, use a virtual environment in the app folder and note it in `ARCHITECTURE.md`.
4. **Get the code onto the board:**
   ```bash
   cd /home/arduino/ArduinoApps
   git clone https://github.com/iyadabouelseoud/skooly-cabin-guard.git cabinguard
   ```
5. **Open it in App Lab** (My Apps → cabinguard). If App Lab does not list it, create a blank app named `cabinguard` and copy our `python/`, `sketch/`, `assets/`, `config/` into it, keeping App Lab's generated `app.yaml` and `sketch.yaml` and adding our fields (OPEN_QUESTIONS Q5).
6. **Add libraries to the sketch** in App Lab: `Arduino_Modulino` and `Arduino_RouterBridge`. Note their versions in `sketch.yaml`.
7. **Download the detection model** (App Lab object-detection brick) or export your Edge Impulse model for "Arduino UNO Q", copy it to `models/`, `chmod +x models/*.eim`.
8. **Record versions:** `python3 scripts/benchmark.py --system-only`.

## Wiring (power off while connecting)

- Daisy-chain the Modulinos with Qwiic cables to the UNO Q Qwiic connector: Thermo, Distance, Movement, Light, Buzzer, Pixels, Vibro.
- USB camera through the USB-C hub; power the board from the 45 W supply through the hub.
- **Do not connect the smoke/gas sensor.**
- Mount: camera at the front, high, looking back down the aisle. Distance sensor aimed at seat 1A. Movement Modulino fixed to the "bus" base. Pixels and Buzzer where the driver sees and hears them.

## First run

1. App Lab → Run. Watch the console for `CabinGuard` lines and errors.
2. Phone or laptop on the same network: `http://<board-ip>:8080`.
3. Check the Sensors panel shows live values. Unplug one Modulino: its row must show missing, and a check must give RECHECK.
4. Point the camera at an empty wall, press End trip. "Good frames checked" must be above 8. If it stays at 0, the brick only reports detections (Q1): set `"detector": "eim"` in `config/policy.json`.
5. Fail-safe test: during a check, stop the app in App Lab. Within `heartbeat_timeout_ms` the Pixels must turn magenta (FAULT).

## Calibrate (write results into `policy.json` and `RESULTS.md`)

- `camera_index`: `v4l2-ctl --list-devices`.
- `light_min_relative` and `frame_luma_min`: note values with the lamp on, off and lens covered.
- `distance_near_mm`: empty seat 1A vs bag vs person-sized object.
- `movement_threshold_g`: table still vs gently pushed.
- `person_score_high` / `person_score_uncertain`: from the trial scores (VALIDATION_PLAN).

## Offline check

Disconnect the venue Wi-Fi uplink (or unplug the router's WAN). Run three checks. Everything must work; only
"Synced to Skooly" stays pending. Then `bash security/board_audit.sh > results/board_audit.txt`.

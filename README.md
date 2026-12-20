# Skooly Smart AI · CabinGuard

[![tests](https://github.com/iyadabouelseoud/skooly-cabin-guard/actions/workflows/tests.yml/badge.svg)](https://github.com/iyadabouelseoud/skooly-cabin-guard/actions/workflows/tests.yml)
![board](https://img.shields.io/badge/board-Arduino%20UNO%20Q%204GB-00878F)
![offline](https://img.shields.io/badge/runs-100%25%20offline-0f766e)
![license](https://img.shields.io/badge/license-MIT-blue)

**Skooly records who boarded. CabinGuard checks that nobody is left behind.**

CabinGuard is an offline, on-device end-of-trip cabin check for school buses, built on the Arduino UNO Q
for the KAUST Edge AI for Smart Cities Hackathon 2027 (theme: smart health and urban wellbeing).
When the driver ends a trip, the board waits for the bus to be still, sweeps the cabin with a camera and a
person detector, cross-checks light, motion, distance and temperature sensors, and gives one of four answers:

| Result | Meaning | What happens |
|---|---|---|
| 🔴 **URGENT** | A person was seen repeatedly | Red light, buzzer, vibration; escalates if nobody acknowledges |
| 🟠 **RECHECK** | The system is not sure (dark, blocked, hidden seat, motion, missing sensor, heat) | Driver walks the aisle |
| 🩵 **CLEAR CANDIDATE** | Every check passed | Driver still confirms the walk-through with a PIN |
| 🟣 **FAULT** | Camera, model or MCU link failed | Trip stays open; MCU shows FAULT on its own |

It never shows a green "all clear" by itself, and a trip can only close after a human confirms a physical inspection.

![CabinGuard digital twin: URGENT, a passenger left in seat 3B (synthetic render)](media/renders/cabin_person_3B.png)
<sub>Synthetic Blender render generated from `config/zones.json` by `blender/build_cabin.py`. Not a photo or a detection result.</sub>

## Why it is different

- **Refuses to guess.** 17 distinct reasons for RECHECK or FAULT. Missing data is never read as zero, and a dark or blocked camera can never produce a clear.
- **Edge-only by design.** Camera, inference, decision, alarm and logs all run on the UNO Q. No internet, no cloud, no video leaves the board.
- **Two brains, one fail-safe.** Linux (QRB2210) sees and decides; the STM32 MCU drives the alarm and switches to FAULT by itself if Linux stops sending heartbeats.
- **Proof, not promises.** Every result is written to a tamper-evident hash-chained log; trials export to a results card; real board runs are recorded as traces and replayed in CI.
- **Bilingual.** Dashboard and reasons in Arabic and English.
- **Privacy first.** No face recognition, no identities, no frames written to disk (there is a script that proves it).

## Quick start (laptop, no hardware, about 2 minutes)

```bash
git clone https://github.com/iyadabouelseoud/skooly-cabin-guard.git
cd skooly-cabin-guard
python3 sim/run_sim.py                 # open http://127.0.0.1:8000
```

Pick a scenario (for example *Passenger left in seat 3B* or *Camera lens covered*), press **End trip and check cabin** and watch the decision.
Everything in the simulator is labelled **SIMULATED**. Python 3.11+ and no extra packages.

Run the checks:

```bash
pip install pytest && python -m pytest -q          # 90+ tests: rules, 18 scenarios, trace replay, fuzzing, web API
python scripts/sim_trials.py && python scripts/make_results_card.py results/example_sim_trials.csv results/example_sim_results_card.svg
```

Optional mock Skooly server to show store-and-forward sync when the network returns:

```bash
python tools/mock_skooly.py &                       # http://127.0.0.1:8090
python3 sim/run_sim.py --sync-url http://127.0.0.1:8090/api/cabinguard/events
```

## On the Arduino UNO Q

See [docs/BOARD_SETUP.md](docs/BOARD_SETUP.md). In short: copy this repo into `/home/arduino/ArduinoApps/cabinguard`,
open it in Arduino App Lab, run it, and open `http://<board-ip>:8080`. The MCU sketch is in `sketch/`.

## How it works

```
USB camera ──► detector (YoloX Nano brick or Edge Impulse .eim, on the Cortex-A53 CPU)
                    │ person boxes + score + frame time + brightness
                    ▼
Modulinos ──► STM32 sketch ──Bridge──► scanner ──► policy.decide() ──► state machine ──► alerts (Bridge → MCU)
 thermo, light,        ▲  heartbeat        evidence     deterministic rules     human PIN gate      Pixels, Buzzer, Vibro
 distance, movement    └── FAULT on timeout                                         │
                                                                                   ▼
                                                       SQLite hash-chained log ──► outbox ──► Skooly (when online)
                                                       dashboard :8080 (AR/EN)
```

Full detail: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) · safety rules: [docs/SAFETY_CASE.md](docs/SAFETY_CASE.md).

## Repository map

| Path | What it is |
|---|---|
| `python/main.py` | App Lab entry point (board) |
| `python/cabinguard/` | Engine: contracts, policy, scanner, state machine, storage, service, web, adapters |
| `sketch/` | STM32 sketch: sensors, alarm patterns, heartbeat watchdog |
| `assets/` | Dashboard (HTML/CSS/JS, no external libraries, works offline) |
| `config/` | `policy.json` (every threshold) and `zones.json` (seat map) |
| `sim/`, `tools/` | Laptop simulator and mock Skooly server |
| `tests/` | pytest suite and `traces/` replayed in CI |
| `scripts/` | Benchmark, trace recorder, trials export, results card, log-chain verifier, repo hygiene |
| `security/` | Web probe, board audit, no-frames-on-disk proof |
| `blender/`, `media/` | Digital-twin renders |
| `docs/` | Architecture, safety case, validation, results, security, business model, model and data cards, demo and slides |

## Honest limits

One camera and one short-range distance sensor cannot see every part of a real bus. Temperature is context, not a diagnosis.
Simulator numbers prove the logic, not detection accuracy. Measured board results live in [docs/RESULTS.md](docs/RESULTS.md),
with what was and was not tested. This is a prototype, not a certified safety device.

## Team

Built for the KAUST Edge AI for Smart Cities Hackathon 2027 by the Skooly team. License: [MIT](LICENSE.txt).

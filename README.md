# Skooly Smart AI · CabinGuard

[![tests](https://github.com/iyadabouelseoud/skooly-cabin-guard/actions/workflows/tests.yml/badge.svg)](https://github.com/iyadabouelseoud/skooly-cabin-guard/actions/workflows/tests.yml)
![board](https://img.shields.io/badge/board-Arduino%20UNO%20Q%204GB-00878F)
![offline](https://img.shields.io/badge/runs-100%25%20offline-0f766e)
![license](https://img.shields.io/badge/license-MIT-blue)

**Skooly knows who got on the bus. CabinGuard checks that nobody is left on it.**

At the last stop the driver presses one button. A camera and an AI model on an Arduino UNO Q look at every
seat, and the lights, a buzzer and a screen give one of four answers. It works without internet, and a trip
never closes until a person has walked the bus.

![The CabinGuard idea: one passenger left in seat 3B](media/renders/cabin_person_3B.png)
<sub>Blender picture made by `blender/build_cabin.py`. It shows the idea. It is not a photo or a test result.</sub>

| Answer | When | What happens |
|---|---|---|
| 🔴 **URGENT** | A person was seen | Red lights, beeps, vibration. If nobody reacts, it gets louder and is logged for the school |
| 🟠 **NOT SURE** (`RECHECK`) | Too dark, camera covered, bag on a seat, bus moving, sensor missing, cabin hot | The driver looks |
| 🩵 **LOOKS EMPTY** (`CLEAR_CANDIDATE`) | Every check passed | The driver still walks the bus and types a PIN |
| 🟣 **FAULT** | Camera, AI or Arduino link failed | The trip stays open |

Built for the KAUST Edge AI for Smart Cities Hackathon 2027.

## Try it

**Pretend camera, nothing to install** (Python 3.11 or newer):

```bash
git clone https://github.com/iyadabouelseoud/skooly-cabin-guard.git
cd skooly-cabin-guard
python3 sim/run_sim.py                 # open http://127.0.0.1:8000 and choose a scenario
```

**Your webcam and the real AI, no Arduino:** on Windows, double-click `rehearsal/START_WINDOWS.bat`. Elsewhere:

```bash
pip install -r rehearsal/requirements.txt && python rehearsal/run.py
```

**On the Arduino UNO Q:** follow [docs/BOARD_SETUP.md](docs/BOARD_SETUP.md). You import two zip files in Arduino App Lab.

## How it works

```
USB camera ─► picture ─► AI (YoloX Nano) ─► "person, seat 3B" ─┐
                                                               ├─► fixed rules ─► answer ─► screen, log
4 sensors ─► STM32 chip ─► "still, light is fine, 27 °C" ──────┘                   │
                 ▲                                                                 ▼
                 └── raises FAULT by itself if Linux goes silent ◄── lights, buzzer, vibration
```

The UNO Q has two computers on one board. The Linux one sees and decides. The small STM32 chip reads the
sensors, runs the alarm and watches the big one.

- **It says "not sure".** A dark, covered or frozen camera can never lead to "looks empty".
- **No faces.** The screen shows outlines only. No picture is saved or sent.
- **A log you can trust.** Each entry is chained to the one before it, so an edited log is detected.
- **The AI does not decide.** It only reports what it sees. The rules are in one short file, `python/cabinguard/policy.py`.

## What is in the repo

| Folder | In plain words |
|---|---|
| `python/` | The brain on the Linux side. `main.py` starts it |
| `sketch/` | The Arduino code for the small chip: sensors, lights, sound |
| `parts-test/` | A small first app that only checks the plug-in parts |
| `assets/` | The driver screen and the setup page |
| `config/` | All the numbers you can tune, and the seat map |
| `rehearsal/` | The same demo on a laptop, with a webcam |
| `sim/` | The same demo with a pretend camera |
| `tests/` | Automatic checks, run on every change |
| `training/` | How we train our own AI in Edge Impulse, and the exam it must pass |
| `models/` | Our own AI, ready for the board |
| `blender/`, `media/` | The 3D bus and its pictures |
| `docs/` | Setup, safety, tests, results, demo script |
| `scripts/`, `security/`, `tools/` | Small helpers: packing, trials, log check, security check, pretend Skooly server |

## Honest limits

- One camera cannot see every corner of a real bus. That is why a person always confirms.
- Results from the laptop and the simulator say nothing about speed or accuracy on the Arduino. Board results go in
  [docs/RESULTS.md](docs/RESULTS.md).
- This is a prototype, not a certified safety device. The PIN in `config/policy.json` is a demo PIN. Change it.

License: [MIT](LICENSE.txt). AI model for the laptop: YoloX Nano by Megvii, Apache-2.0, downloaded on first use.

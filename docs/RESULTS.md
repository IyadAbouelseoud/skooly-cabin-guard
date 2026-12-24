# Results

Every number here says where it came from. **SIMULATED** numbers test logic only. **MEASURED** numbers come
from the Arduino UNO Q with the files named next to them.

## 1. Simulator (SIMULATED, logic only)

`python scripts/sim_trials.py --runs 3` → `results/example_sim_trials.csv`, card `results/example_sim_results_card.svg`.

| Item | Value |
|---|---|
| Scenarios | 18 (5 people, 13 empty with problems or clean) |
| Checks run | 54 |
| Ended in the expected state | 54 / 54 |
| Person trials ending CLEAR | 0 |
| Unit and scenario tests | 90+ passing in CI |

![simulated results card](../results/example_sim_results_card.svg)

## 2. Board trials (MEASURED, to fill at the venue)

Source: `results/trials_board.csv`, card `results/results_card.svg`, model `__________` (SHA-256 `______`).

| Metric | Value |
|---|---|
| Person trials ending URGENT | __ / __ |
| Person trials ending RECHECK | __ / __ |
| **Person trials ending CLEAR (must be 0)** | __ |
| Empty trials ending CLEAR CANDIDATE | __ / __ |
| Empty trials ending RECHECK (false recheck) | __ / __ |
| Empty trials ending URGENT (false alarm) | __ / __ |
| End trip → alert, p50 / p95 | __ ms / __ ms |
| Heartbeat-loss → MCU FAULT | __ / 3, within __ s |

## 3. AI time per picture on the board (MEASURED, from the driver screen)

| Model | Typical | Slow | Checks |
|---|---|---|---|
| Built-in YoloX Nano | __ ms | __ ms | |
| Our own model, if used | __ ms | __ ms | |

## 4. Privacy and security (MEASURED)

| Check | Result | Source |
|---|---|---|
| No frames written during 3 checks | | `security/no_frames_on_disk.sh` |
| Web probe | __ / 22 | `results/security_probe.md` |
| Offline: checks work with WAN unplugged | | manual, BOARD_SETUP.md |
| Log chain intact, tamper detected | | `scripts/verify_log_chain.py --tamper-demo` |

## 5. Not tested on hardware

List anything that was only simulated (for example: escalation timing, outbox sync to a real Skooly server).

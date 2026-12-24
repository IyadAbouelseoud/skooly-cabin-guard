# AGENTS.md: how AI coding agents work in this repo

This file is the operating manual for any AI agent (Claude Code, Codex, Cursor, Copilot) and for humans
pairing with one. `CLAUDE.md` holds the non-negotiable product rules; `MASTER_BUILD_SPEC.md` is the source
of truth for scope. If this file and those two disagree, they win.

## 1. Mission in one line

Offline end-of-trip cabin check on an Arduino UNO Q that never forces a green result and always needs a
human to confirm the walk-through.

## 2. Hard rules (stop and ask a human before breaking any)

| # | Rule | Why |
|---|---|---|
| R1 | No LLM, network call or randomness in the safety path (`policy.py`, `scanner.py`, `state_machine.py`, `service.py`). | Decisions must be deterministic and testable. |
| R2 | Never add a path to `CLEAR_CANDIDATE` that skips any check in `policy.decide()`; never auto-close a trip. | Safety case. |
| R3 | Missing, stale, NaN or out-of-range data is never treated as zero or as "clear". | Missing is not safe. |
| R4 | Every threshold lives in `config/policy.json`. No magic numbers in code. | One place to tune and audit. |
| R5 | No face recognition, identity, emotion, raw frames on disk, or video upload. | Privacy. |
| R6 | Never open `/dev/ttyHS1` or `Serial1`; use the Bridge. Sketch replies stay under 256 bytes. | Board constraints. |
| R7 | Never commit `references/`, PDFs, databases, real photos of children, secrets or personal contact details. CI enforces this (`scripts/check_repo_hygiene.py`). | The repo is public. |
| R8 | Ask before: firmware/OS updates, system-wide installs, cloud uploads, publishing, releases, wiring unknown parts (the smoke sensor stays disconnected). | Irreversible or unsafe. |
| R9 | Label simulated numbers SIMULATED. Never claim accuracy, whole-cabin coverage or Skooly API integration without a measured result in `docs/RESULTS.md`. | Honesty with judges. |

## 3. Repo map

```
python/main.py                 App Lab entry point (board only)
python/cabinguard/
  contracts.py                 States, reasons, data classes (the shared language)
  policy.py                    decide(): evidence -> decision. Pure function. Most tested file.
  scanner.py                   wait_for_stop(), run_scan(): gathers evidence, never decides
  state_machine.py             Allowed transitions; illegal ones raise
  service.py                   Wires everything; human gates (PIN, hazard resolved), escalation, heartbeat
  storage.py                   SQLite, SHA-256 hash chain, outbox table
  outbox.py                    Store-and-forward sync (optional HMAC signature from env)
  web.py                       Stdlib HTTP server for the dashboard and API
  alerts.py                    State -> MCU alarm pattern numbers (must match sketch.ino)
  reasons.py                   Arabic + English text for every state and reason
  board.py                     Builds the board detector from policy.json
  vision/camera_ai.py          Camera loop shared by all detectors: every picture gives an answer
  vision/brick.py laptop.py    App Lab object_detection brick; webcam + YoloX Nano for the laptop
  vision/view.py               Outline-only picture for the screen (no faces)
  hardware/bridge.py           Bridge adapter + snapshot CSV parser
  sim/                         Scenarios, mocks, trace replay (laptop only)
sketch/sketch.ino              STM32: Modulinos, alarm patterns, heartbeat watchdog
assets/                        Dashboard (no CDN, no inline scripts: CSP-safe)
config/policy.json zones.json  Thresholds and seat map (PROVISIONAL until calibrated)
sim/run_sim.py                 Laptop simulator server
tools/mock_skooly.py           Mock Skooly backend for the sync demo
tests/                         pytest; tests/traces/*.json are replayed in CI
training/                      Builds the pictures, trains in Edge Impulse, compares both AIs
rehearsal/                     Webcam + real AI + pretend sensors on a laptop
parts-test/                    Small first app: Modulinos only (same sketch, a test checks this)
scripts/                       make_app_zips, record_trace, sim_trials, export_events, make_results_card,
                               verify_log_chain, check_repo_hygiene
security/                      web_probe.py, board_audit.sh, no_frames_on_disk.sh
blender/build_cabin.py         Digital-twin renders from zones.json
docs/                          Architecture, safety, validation, results, security, business, cards, demo
.claude/agents/                Focused sub-agents (see section 7)
```

## 4. Commands

| Task | Command |
|---|---|
| Run simulator | `python3 sim/run_sim.py` then open http://127.0.0.1:8000 |
| All tests | `python -m pytest -q` |
| One test file | `python -m pytest -q tests/test_policy.py` |
| Lint | `ruff check python sim scripts security tools tests blender rehearsal parts-test` |
| Repo hygiene | `python scripts/check_repo_hygiene.py` |
| Simulated trials + card | `python scripts/sim_trials.py && python scripts/make_results_card.py results/example_sim_trials.csv results/example_sim_results_card.svg` |
| Log tamper demo | `python scripts/verify_log_chain.py data/sim_events.db --tamper-demo` |
| Security probe | `python security/web_probe.py http://127.0.0.1:8000` |
| Blender render | `blender -b -P blender/build_cabin.py -- --scenario person_3B` |
| Rehearse with a webcam | `pip install -r rehearsal/requirements.txt && python rehearsal/run.py` |
| Pack for App Lab | `python scripts/make_app_zips.py` |
| Training photos (optional Route B) | `python scripts/capture_images.py --session chairs_lamp_on` (saves to `datasets/raw/`, never committed) |
| Record a board trace | `python3 scripts/record_trace.py --expected URGENT --name seat3B_lamp_on` (on the UNO Q) |

## 5. Workflow for every change

1. **Plan.** Read the files you will touch and `docs/OPEN_QUESTIONS.md`. On hardware, record board, App Lab, brick and model versions first.
2. **Test first for rules.** A new rule or reason gets a failing test in `tests/test_policy.py` (and a scenario in `sim/scenarios.py` if it is demo-worthy) before the code.
3. **Smallest coherent change.** Keep adapters thin; logic belongs in `policy.py` or `service.py`.
4. **Run** pytest, ruff and the hygiene check. All must pass.
5. **Review** against section 2 and `docs/SAFETY_CASE.md`.
6. **Report:** files changed, commands run with pass/fail, what was NOT tested on hardware, manual steps, next action.

## 6. Recipes

**Add a new RECHECK reason.** Add it to `Reason` in `contracts.py`, text in both languages in `reasons.py`
(a test fails if you forget), the rule in `policy.decide()` step 3, a threshold in `policy.json` if needed, a
test row in `tests/test_policy.py`, and a scenario if it should appear in the demo.

**Add a sensor.** Extend the CSV in `sketch.ino` `get_snapshot()` (keep it under 256 bytes) and `FLAG_BITS` /
`parse_snapshot()` in `hardware/bridge.py`, add a field to `SensorSnapshot`, add it to `required_sensors` only
after it is verified on the board, and add the missing/stale handling test.

**Swap the model.** Choose it in App Lab for the `object_detection` brick. No code changes. Fill `docs/MODEL_CARD.md`.

**Turn a board run into a regression test.** `scripts/record_trace.py`, commit the JSON in `tests/traces/`, CI replays it.

## 7. Sub-agents (`.claude/agents/`)

| Agent | Use it for |
|---|---|
| requirements-auditor | Checking a change or the submission against the spec and KAUST rules |
| hardware-safety-reviewer | Wiring, power, Bridge, sketch and fail-safe behaviour |
| vision-data-engineer | Dataset, labelling, Edge Impulse training, benchmark and model card |
| qa-red-team | Breaking the safety logic: try to get a false CLEAR |
| demo-communication-designer | Video, slides, Project Hub page, pitch |
| security-tester | Pen-testing the dashboard/API and board, filling the security report |
| blender-artist | Digital-twin renders and turntable for slides and video |

Each returns evidence, risks, assumptions and tests. The lead agent reconciles. Do not enable experimental agent teams.

## 8. Definition of done

- [ ] Tests, lint and hygiene pass locally and in CI.
- [ ] No new path to a green result without every check; human confirmation still required.
- [ ] New thresholds in `policy.json`; new text in both languages.
- [ ] Docs updated where behaviour changed (`ARCHITECTURE`, `SAFETY_CASE`, `OPEN_QUESTIONS`).
- [ ] Hardware claims backed by a row in `docs/RESULTS.md`, or clearly marked untested.

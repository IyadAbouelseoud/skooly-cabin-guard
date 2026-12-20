# Claude Code Project Instructions — Skooly Smart AI / CabinGuard

Read `MASTER_BUILD_SPEC.md` before making changes. It is the source of truth for scope, architecture, constraints, validation and submission requirements.

## Product
Build **Skooly Smart AI — CabinGuard**, an offline-first end-of-trip cabin-clearance verifier for school transport. Skooly records who boarded; CabinGuard checks whether the visible cabin is physically clear.

## Architecture rules
- Target Arduino UNO Q 4GB.
- Use Arduino App Lab's generated app structure. Required app entry point is `python/main.py`; optional MCU sketch is `sketch/sketch.ino`; use the current generated `app.yaml` / `sketch.yaml` schema.
- Linux MPU: camera, AI Brick, Python state engine, local UI and local storage.
- STM32U585 MCU: Modulino sampling, Buzzer/Pixels/Vibro, Bridge and heartbeat/fail-safe output.
- Use official Arduino Bridge APIs. Never open `/dev/ttyHS1` or `Serial1` directly; keep sketch-originating Bridge messages below the documented 256-byte limit.
- Use Edge Impulse through the documented App Lab integration as the primary custom-model route. Start with an UNO Q-compatible built-in detector. Qualcomm AI Hub is optional and must pass an exact QRB2210/runtime compatibility gate.
- Keep the decision engine deterministic and model-agnostic. No LLM in the safety path.

## Safety and privacy rules
- Never force a green result. Person/validated critical hazard = `URGENT`; uncertainty, poor visibility, blind zones, stale data, movement, model/Bridge failure = `RECHECK` or `FAULT`.
- Only repeated no-person results with a valid measured view can create `CLEAR CANDIDATE`.
- Never auto-close a trip from AI output alone. Require a human physical-inspection confirmation.
- One camera and one short-range ToF sensor cannot guarantee whole-cabin coverage.
- Temperature/humidity is environmental context, not medical/WBGT/CO2 diagnosis and not proof of occupant presence.
- The optional smoke sensor stays disconnected until exact model, supply, signal range, current draw and safe interface are verified. Never feed an unverified 5V signal into a 3.3V input.
- No face recognition, identity inference, emotion analysis, student PII or raw-video upload/storage at runtime.
- Use synthetic demo trip data. Training samples must be consented/de-identified and license-checked before cloud upload.

## Engineering workflow
1. PLAN: inspect relevant files and actual board/App Lab version before changes.
2. IMPLEMENT: make the smallest coherent change; preserve current generated templates and Brick APIs.
3. TEST: run unit tests, static checks and App Lab build when available.
4. REVIEW: check safety/failure behavior, offline operation, privacy and docs.
5. REPORT: state files changed, commands/tests, pass/fail, what was not tested on physical hardware, manual steps and next action.

## Agent delegation
Use focused subagents from `.claude/agents/` for independent requirements, hardware, vision/data and red-team work. Have each return evidence, risks, assumptions and tests. The lead agent reconciles findings. Do not enable experimental Agent Teams by default.

## Human approvals required
Ask before firmware/system updates, system-wide installs, physical wiring/powering unknown components, destructive file operations, cloud uploads, public repo publishing, releases, or using credentials. Never place secrets in source, docs, screenshots or Git.

## Quality gates
- Build in simulation before hardware exists.
- All state transitions and decision rules need unit tests.
- Every sensor must have validity/freshness handling; missing is not zero.
- Camera/model stale or unavailable must block `CLEAR CANDIDATE`.
- MCU must fail safe if Linux heartbeat or Bridge is lost.
- Offline means no WAN requirement; preserve a local UI connection or use board monitor.
- Record actual board, model, Brick, runtime, app and dependency versions.
- Do not claim model accuracy, safety, whole-cabin coverage or Skooly API integration unless verified.

Begin by creating the repo scaffold, writing `docs/OPEN_QUESTIONS.md`, inspecting current App Lab/CLI/Brick/model support, and implementing the simulation-first state machine. Do not begin smoke-sensor wiring or cloud uploads without explicit human approval.

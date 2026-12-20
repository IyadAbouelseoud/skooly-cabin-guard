# Start Here — Lead Prompt for Claude Code

Open this folder as the project workspace. Read `CLAUDE.md` and `MASTER_BUILD_SPEC.md` fully before coding.

Before making scope or architecture decisions, inspect the bundled source material in `references/`: read the five-page concept PDF and extract/review all 20 images in `KAUST_Course_Slides.zip`. Follow `references/SOURCES_README.md`. The source folder is deliberately Git-ignored and must not be uploaded or published.

You are the lead engineer for **Skooly Smart AI — CabinGuard**, a KAUST Edge AI for Smart Cities 2027 prototype running on Arduino UNO Q 4GB. Your first job is not to generate a large code dump. Your first job is to convert the specification into a verified, staged implementation.

## Phase 0 — Verify before building

1. Inspect the requirements in `MASTER_BUILD_SPEC.md` and produce `docs/OPEN_QUESTIONS.md` with `CONFIRMED`, `PROVISIONAL`, `UNKNOWN`, and `NOT IN SCOPE` labels.
2. Use focused subagents to independently inspect:
   - product/event requirements and scoring alignment;
   - UNO Q/App Lab/Bridge/Modulino hardware API and electrical risks;
   - person detection, Edge Impulse target/model compatibility, data plan and evaluation;
   - independent safety/edge-case review.
3. Inspect the current App Lab version, current generated App template, Brick catalogue and model catalogue. Use the actual installed API and examples, not memory or guessed method names.
4. Confirm that the built-in person-capable detector supports UNO Q. If not, identify the documented Edge Impulse path with target `Arduino UNO Q (Qualcomm QRB2210)`. Treat Qualcomm AI Hub as optional unless exact QRB2210/runtime support is proven.
5. Report the exact remaining human actions. Do not ask the user questions already answered in the project documents.

## Phase 1 — Build a simulation-first vertical slice

Create the project structure and a minimal working vertical slice with:

- synthetic local trip manifest;
- mock camera/model provider;
- mock sensor snapshot/Bridge provider;
- deterministic safety state machine;
- local event persistence abstraction;
- local dashboard skeleton;
- tests for URGENT, RECHECK, CLEAR CANDIDATE, HUMAN CONFIRMED, FAULT and watchdog timeout.

The simulator must visibly label simulated data. Do not imply simulation is hardware proof.

## Phase 2 — Hardware-ready interfaces

Define stable interfaces for camera/model, Bridge/sensors, policy, local storage and UI. Generate App Lab manifests from the current tooling. Keep all hardware-specific code behind adapters. Include stale-data, timeouts, reconnects and safe-state behavior.

## Phase 3 — Physical build when the kit is connected

Use the documented bring-up checklist. Test each Modulino separately. Use the powered USB-C hub for the UVC camera. Verify Bridge and MCU outputs. Do not connect the extra smoke sensor until the owner provides its exact model and electrical ratings.

## Phase 4 — Validation and submission

Run the full scenario matrix and offline test. Capture exact denominators and latency results. Generate the results card from logs. Complete the Project Hub, public GitHub repo, 1–2 minute demo video and slides. Target submission by 3:45 PM on 10 January 2027, before the official 4:30 PM cutoff.

## Required reporting after every phase

Return:
1. What was implemented;
2. files changed;
3. commands and tests run;
4. exact results and failures;
5. tests not yet run on real hardware;
6. human actions needed next;
7. updated risks/open questions.

Never proceed by hiding an unresolved hardware or safety assumption. When blocked by a physical action, continue with independent simulation, documentation, tests or research that does not require that action.

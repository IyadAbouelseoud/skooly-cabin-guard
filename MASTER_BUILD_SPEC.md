# SKOOLY SMART AI — CABINGUARD
## Claude Code Master Build Specification

**Document status:** Build-ready planning baseline; hardware verification still required  
**Prepared:** 20 December 2026  
**Target event:** KAUST Edge AI for Smart Cities Hackathon, 8–10 January 2027  
**Primary device:** Arduino UNO Q 4GB (ABX00173)  
**Product framing:** Skooly Smart AI — CabinGuard  
**Core promise:** *Skooly records who boarded. CabinGuard checks whether the visible cabin is physically clear.*

---

## 0. Read this first — instructions to the lead agent

You are the lead engineering agent for the Skooly Smart AI — CabinGuard hackathon prototype. Your job is to turn this specification into a working, testable Arduino App Lab project and its submission assets. Do not treat this document as permission to invent hardware capabilities, claim unverified performance, or bypass physical safety checks.

### Non-negotiable rules

1. **Use the Arduino UNO Q 4GB as the target.** The Linux MPU handles camera, AI inference, local app logic, local UI, and persistence. The STM32U585 MCU handles deterministic sensor sampling and local actuators.
2. **Use Arduino App Lab as the application/deployment environment.** Follow its current generated project structure and installed Brick APIs. Do not invent `app.yaml` keys, Brick method names, or package versions.
3. **Use Edge Impulse as the primary custom-model route.** App Lab currently documents the exact Edge Impulse target `Arduino UNO Q (Qualcomm QRB2210)` and compatible vision Bricks. Start with the built-in UNO Q-compatible person-capable detector to get a baseline before spending time training a custom model.
4. **Treat Qualcomm AI Hub as optional.** Do not assume that every Qualcomm model/runtime/NPU optimization supports QRB2210 merely because the UNO Q uses a Qualcomm MPU. Use it only after the exact target, runtime, operator support, and installation path are verified on the actual UNO Q.
5. **No cloud dependency at inference or alarm time.** Download/update packages, model assets, containers, and Brick dependencies before the offline demo. During the offline proof, disable WAN access but preserve a local connection between the board and the laptop/UI, or use a directly connected monitor.
6. **Never force a green result.** A detected person or verified high-risk hazard means `URGENT`. Poor visibility, an occluded/uncovered zone, stale/missing sensor data, disagreement, movement, model failure, or bridge loss means `RECHECK` or `FAULT`. Only repeated no-person results with a valid view may produce `CLEAR CANDIDATE`.
7. **Do not autonomously close the transport trip.** `CLEAR CANDIDATE` is a machine assessment, not proof that every seat is empty. Require a responsible human to complete the physical inspection and explicitly confirm closure. Preserve the human duty.
8. **No face recognition, identity inference, student identification, emotion analysis, or video upload from the running device.** Do not save raw video frames in the normal event log. Use synthetic demo manifest data only; no real student information.
9. **The extra smoke/gas sensor is not approved for connection yet.** Its exact model, supply voltage, output voltage/type, current draw, calibration/warm-up behavior, and board interface are unknown. Keep it out of the core path until a human verifies its datasheet and measures its outputs. Never connect a possible 5V signal directly to a 3.3V input.
10. **No unsupported claims.** This is a hackathon demonstrator, not a certified bus safety system, fire alarm, medical device, or regulatory compliance certification. A single camera cannot guarantee full-cabin visibility.
11. **Keep all assumptions visible.** Add unresolved items to `docs/OPEN_QUESTIONS.md`; make no silent assumption. Record every hardware/software decision in `docs/decisions/`.
12. **Verify every meaningful change.** Run tests, compile/build where possible, inspect logs, and record what was tested on a real board versus a simulator. Never report a hardware test as passed if no physical kit was connected.

### First assignment

Before writing production code:

- Read this file and `CLAUDE.md` completely.
- Read the original source concept PDF (five pages) and compare its requirements with this specification.
- Create the repository structure in Section 18.
- Spawn focused subagents for requirements verification, hardware/sensor research, vision/data strategy, and independent red-team QA. Ask each agent to return evidence, risks, and proposed tests—not generic summaries.
- Inspect the current Arduino App Lab installation/docs and the actual generated App template/Brick configuration. Inspect `arduino-app-cli --help`, `brick list`, and `model list` on the board when available.
- Create a simulation-first skeleton that can be run and tested on the laptop without the physical board. Then implement board-specific code only after the official APIs are verified.
- Produce a concise manual-action list for the human operator. Never wait for a physical action that is not needed to complete the next software task.

---

## 1. Source hierarchy and confidence labels

When sources disagree, use this order:

1. **KAUST live event page** for the event schedule, official kit, submission requirements, and judging categories.
2. **Current Arduino official documentation** for UNO Q, App Lab, Bridge, camera, Modulino hardware, App CLI, and Brick APIs.
3. **Current Edge Impulse official documentation** for UNO Q project targeting and App Lab integration.
4. **Current Qualcomm official documentation** for AI Hub target/runtime support.
5. **The uploaded Skooly CabinGuard concept PDF** for product framing, safety boundary, expected workflow, and presentation story.
6. **The supplied KAUST course screenshots** for learning lifecycle and edge-deployment principles.
7. Other sources only when they are reputable, current, license-clear, and clearly marked as external research.

Use these labels in docs and issues:

- `CONFIRMED`: directly stated in an official source or observed on the physical device.
- `RECOMMENDED`: engineering choice proposed in this plan but not mandated by the event.
- `PROVISIONAL`: starting value or hypothesis that must be measured/calibrated.
- `UNKNOWN`: cannot be safely decided without additional information or physical inspection.
- `NOT IN SCOPE`: explicitly deferred.

Do not convert `PROVISIONAL` or `UNKNOWN` into `CONFIRMED` in slides or README.

### Key source inputs already reviewed

- `references/Skooly_CabinGuard_Hackathon_Concept.pdf` (the uploaded 5-page concept; preserved in this package). Page 1 defines the gap and product promise. Page 2 shows the UNO Q two-processor architecture, trip-end workflow, and official kit mapping. Page 3 gives the live demo sequence, safety metrics, and limits. Page 4 gives the pitch framing and six-slide sequence. Page 5 contains the 150-word submission description and warns against quoting inconsistent historic accuracy claims.
- `references/KAUST_Course_Slides.zip` (the uploaded 20 workshop slide images; preserved in this package). Extract and inspect all images. The course material emphasizes the ML lifecycle, data quality and splits, device selection, model quantization/runtime compatibility, profiling, memory, latency, operator support, and hardware-aware deployment. The Qualcomm AI Hub slides explain optimize → target → runtime → test/validate → deploy; these are a workflow, not proof of UNO Q compatibility.
- `references/SOURCES_README.md` explains source contents and handling restrictions. Keep the entire `references/` directory out of public Git unless the owner explicitly approves it.
- The memory of the prior hackathon-idea discussion establishes that Skooly Smart AI is the existing product foundation being extended; CabinGuard is the concrete hackathon module. Do not re-pitch the entire Skooly platform.

---

## 2. Product definition

### 2.1 Product name and relationship

Use **Skooly Smart AI — CabinGuard** in the repository and submission materials. `Skooly Smart AI` is the parent product identity; `CabinGuard` is the focused hackathon product/module. Do not create a second unrelated product name.

### 2.2 Problem

A digital boarding/alighting record is not an independent physical check that the cabin is empty. A passenger may remain on board after the route ends, and an occupied cabin may become unsafe as temperature rises. CabinGuard adds a local, event-triggered second check at trip end.

### 2.3 What the prototype does

1. A driver/supervisor requests `End Trip` in a local dashboard using a synthetic local trip manifest.
2. The device confirms the bus is stationary before starting a short cabin sweep.
3. The USB camera runs person detection locally. Light, motion, distance, and temperature/humidity provide context and validity checks.
4. A deterministic local state machine selects `URGENT`, `RECHECK`, or `CLEAR CANDIDATE`.
5. Buzzer, Pixels, and Vibro communicate the result locally. A timestamped event and sensor/model snapshot are stored locally.
6. A human physically inspects the cabin and confirms trip closure. Future Skooly synchronization is an adapter/interface only, not a live API integration in this hackathon.

### 2.4 Innovation boundary

Do not claim this is the first child-presence or child-left-behind system. Existing commercial systems use radar, camera, infrared, or other methods. CabinGuard's contribution is the Skooly trip-end integration concept, an offline edge-AI demonstrator using the supplied UNO Q kit, independent local signals, event evidence, and fail-safe uncertainty handling.

### 2.5 Explicit non-goals

- No live connection to Skooly/Firebase/cloud during the prototype.
- No child/student identity recognition or face matching.
- No continuous video recording or cloud streaming.
- No medical heat-stress, WBGT, CO₂, or health diagnosis.
- No whole-cabin occupancy guarantee from one camera or one short-range distance sensor.
- No certified fire/smoke alarm claim.
- No deployment in a real operating bus before electrical, mechanical, thermal, privacy, reliability, and authority/operator validation.
- No LLM/chatbot/voice assistant in the safety decision path. A deterministic state machine is more appropriate and explainable here.

---

## 3. KAUST constraints and submission targets

### 3.1 Confirmed event facts

As checked against the KAUST Information Science Lab event page on 20 December 2026:

- Event dates: **8–10 January 2027**, on-site at KAUST.
- Early kit pickup: Friday, 8 January, for teams arriving early.
- Main kickoff: Saturday, 9 January at 9:00 AM.
- Team size: maximum four people.
- Required board: Arduino UNO Q 4GB.
- Official submissions due **Sunday, 10 January 2027 at 4:30 PM sharp**.
- Finale/judging: 5:00–9:00 PM.
- Parallel UNO Q workshops: 10:00 AM–12:00 PM and 2:00–4:00 PM on 10 January.
- The event requires local data capture, on-device AI inference, autonomous local action, and alignment to a smart-city theme.
- Required deliverables: public GitHub repository, Arduino Project Hub page, 1–2 minute demo video, concise pitch deck, and final submission form.
- Judging categories: relevance/impact, technical execution, demo/documentation, and creativity/originality. No published numerical weighting was found; do not invent percentages.
- The kit is loaned and must be returned.

### 3.2 Official 12-item kit

| Item | SKU | Role in CabinGuard |
|---|---|---|
| Arduino UNO Q 4GB | ABX00173 | Linux MPU + STM32U585 MCU; inference, orchestration, sensors and local outputs |
| Arduino USB Camera | TPX00246 | Local visible-person detection |
| Modulino Thermo | ABX00103 | Air temperature/humidity trend |
| Modulino Distance | ABX00102 | One short-range corroboration zone; not whole-cabin occupancy |
| Modulino Movement | ABX00101 | Motion/stationary-stop signal |
| Modulino Light | ABX00111 | Visibility context; use calibrated relative readings |
| Modulino Buzzer | ABX00108 | Audible local alert |
| Modulino Pixels | ABX00109 | Visual local alert |
| Modulino Vibro | ABX00130 | Tactile local alert |
| Arduino USB-C Hub | TPX00241 | Camera/USB connectivity and power delivery path |
| USB-C Cable | TPX00243 | Board connection |
| USB-C Power Supply 45W | TPX00242 | Kit power source |

The extra gas/smoke sensor is **team-owned optional hardware**, not part of the 12-item official kit.

### 3.3 Mandatory completion gates

- Public repository includes App Lab application files, YAML configuration, model files as permitted, README with setup/hardware/run steps, and an open-source license.
- Project Hub page uses the official KAUST submission tag and includes project overview, hardware, AI model/edge logic, high-quality photos/video, and GitHub link.
- Demo video is 1–2 minutes and shows the real prototype working.
- Slides cover problem, architecture, and live demo.
- Submit the final form with the URLs before 4:30 PM on 10 January.

### 3.4 Schedule risk

The KAUST workshops overlap the final build window on 10 January. Do not plan core coding, hardware integration, or first-time software installation for either workshop slot. If a workshop is useful, one member may attend while another remains responsible for the working device; prefer the morning slot only if the software is already stable. Freeze code and assets early and aim to submit by **3:45 PM**, not 4:29 PM.

---

## 4. Recommended system architecture

### 4.1 Core division of work

```mermaid
flowchart LR
  subgraph L[UNO Q Linux MPU — Debian]
    CAM[USB UVC Camera]
    VISION[Video Object Detection Brick / Model]
    POLICY[Deterministic Safety State Machine]
    UI[Local Web UI]
    DB[(Local SQLite Event Store)]
    MAN[Local Demo Trip Manifest]
  end
  subgraph M[UNO Q STM32U585 MCU — Zephyr / Arduino Core]
    MOD[Modulino Sensors over Qwiic / I2C]
    ACT[Buzzer + Pixels + Vibro]
    WDG[Heartbeat / Fail-safe Output Watchdog]
  end
  MOD -->|small sensor snapshots| BRIDGE[Arduino Bridge RPC]
  BRIDGE --> POLICY
  CAM --> VISION --> POLICY
  MAN --> POLICY
  POLICY -->|status + reason code| BRIDGE
  BRIDGE --> ACT
  WDG --> ACT
  POLICY --> UI
  POLICY --> DB
  UI -->|End trip / human confirm| POLICY
```

### 4.2 Linux MPU responsibilities

- Python entry point at `python/main.py`.
- Start/stop and coordinate the trip-end workflow.
- Consume camera frames through the verified App Lab Video Object Detection Brick interface.
- Receive detection events and measured inference latency.
- Call the deterministic safety policy engine.
- Talk to the MCU through the supported Bridge API; never open the Bridge serial devices directly.
- Serve a local dashboard using the installed `web_ui` Brick (or the smallest verified local UI alternative).
- Persist event summaries and sensor snapshots to SQLite locally.
- Export a sanitized JSON/CSV test report and event summary.
- Run without internet after all dependencies and models are installed.

### 4.3 MCU responsibilities

- Initialize and sample the Qwiic Modulino devices through the installed `Arduino_Modulino` library.
- Drive Buzzer, Pixels, and Vibro outputs.
- Maintain a watchdog/heartbeat timer. If the Linux app or Bridge stops communicating during an active check, do not leave a green state on; switch to a clear `FAULT/RECHECK` alert pattern.
- Expose compact sensor-read and output-setting functions over Bridge.
- Never run camera inference or heavy AI on the MCU.
- Do not put blocking AI/network/file operations on the MCU.

### 4.4 Bridge constraints

The official Bridge uses MessagePack-RPC through the Arduino Router. Current documentation specifies a maximum 256-byte message for calls sent from the sketch. Do not attempt to open `/dev/ttyHS1` on Linux or `Serial1` on the MCU; the router owns those interfaces. Keep calls small: send scalars, compact status codes, and short arrays only. Do not send images or video through Bridge.

Use the actual Bridge API examples and current App Lab runtime. In particular:

- Keep `Bridge.provide()` callbacks short and thread-safe.
- Use the documented safe callback path where standard Arduino APIs or output changes need main-loop context.
- Do not make nested Bridge calls or print to Monitor from a high-priority provide callback.
- Implement timeout/reconnect handling on the Python side.

### 4.6 Course material translated into engineering decisions

The supplied KAUST course screenshots are not just background reading; they inform the actual build choices:

- **Device selection criteria:** evaluate use case, interfaces, operating environment, form factor, power constraints, code portability, and buy-versus-build. For this project, the camera and local vision workload belong on the UNO Q Linux MPU; deterministic sensor polling and actuator control belong on the STM32 MCU. The board is selected because it combines both roles in one target.
- **Hardware-class fit:** the course comparison separates low/high-end MCUs, MPUs, GPUs and NPUs. CabinGuard needs camera handling, a local dashboard, storage, and object detection, so an MCU-only architecture is insufficient. An external GPU/NPU is not required for the first prototype; profile the UNO Q's supported CPU/GPU/runtime path before trying specialized acceleration.
- **Edge AI benefits:** prioritize immediate local response, reliability when connectivity is absent, privacy, and lower network dependence. These benefits are visible in the offline demo, not merely asserted in the deck.
- **Hybrid edge/cloud split:** cloud may be used during model training, experiment tracking, and optional later analysis; the final capture → inference → policy → buzzer/pixels/vibro path stays on-device. Any later sync is optional and must never be required for a safety action.
- **ML lifecycle:** formalize problem definition → data source/collection → cleaning/labeling → grouped train/validation/test split → feature/model selection → training/tuning → held-out testing → target deployment → maintenance/versioning. Maintain a data card and model card so the lifecycle is reproducible.
- **Deployment risks:** explicitly test unsupported operators, incompatible runtimes, high latency, memory/storage pressure, quantization changes, app crashes, and incorrect model outputs. Model conversion/quantization is not accepted merely because a conversion tool completed; compare numerical behavior and run the result on the actual target device.
- **Qualcomm AI Hub workflow:** if the optional experiment is attempted, follow optimize for a target → select runtime → execute/profile on real target hardware → validate numerical outputs → deploy. A model profile from another Qualcomm device is not evidence of performance on QRB2210.

### 4.5 Suggested Bridge contract

These are **logical names**, not claims about exact API signatures. The implementation agent must verify the installed current API before coding.

| Logical message | Direction | Payload | Purpose |
|---|---|---|---|
| `get_sensor_snapshot` | Linux → MCU | request id | Read most recent valid values and freshness flags |
| `sensor_snapshot` | MCU → Linux | compact scalars + age/valid flags | Movement, distance, light, temp, humidity |
| `set_alert_state` | Linux → MCU | small enum + pattern id | `IDLE`, `URGENT`, `RECHECK`, `CLEAR_CANDIDATE`, `FAULT` |
| `heartbeat` | Linux → MCU | counter / timestamp | Keep MCU watchdog alive |
| `hardware_status` | MCU → Linux | node init flags + watchdog state | Expose disconnected/failed modules |
| `manual_ack` | Linux → MCU | short acknowledgement code | Stop/acknowledge local alert after a human action |

Do not serialize verbose JSON in a 256-byte Bridge call. Use compact values and map them to labels on the Linux side.

---

## 5. Hardware bring-up and sensor plan

### 5.1 USB camera and hub

The official Arduino USB Camera is a UVC device based on the Sony IMX376, supports up to 4K/30fps, autofocus from about 20 cm to infinity, and an 80° diagonal field of view. On UNO Q, it connects through a USB-C hub with Power Delivery; the camera is powered by USB bus power. Do not connect it directly to the UNO Q port or add separate power to the camera itself. The hub must provide sufficient current for the camera and any other USB devices.

**Bring-up sequence:**

1. Confirm the exact kit hub and 45W supply are present.
2. Connect the hub to UNO Q; connect the camera to the hub.
3. Confirm Linux enumerates a UVC camera and record the device path and supported formats.
4. Capture a local preview without recording it to disk.
5. Test focus, exposure, ring light behavior, frame age, disconnect/reconnect, and low-light response.
6. Select an inference input size and frame cadence only after measuring the model's latency and the apparent person size in the cabin view. The sensor's 4K capability does not mean the AI model processes 4K frames.
7. Lock a camera mount and map exactly which seats/zones are visible. Any blind or repeatedly occluded zone means `RECHECK`.

Never stretch frames non-uniformly. Preserve aspect ratio and use the model's documented resize/letterbox preprocessing.

### 5.2 Modulino sensor table

| Sensor | Verified role / technology | Use in policy | Important limit |
|---|---|---|---|
| Thermo | HS3003-family temperature/humidity sensor | Environmental trend and heat warning | Air temperature/humidity only; not WBGT, CO₂, occupant temperature, or medical diagnosis |
| Movement | LSM6DSOX 6-axis IMU | Confirm a stable stop and detect movement during scan | Must be rigidly mounted; engine vibration/poor mounting can distort readings |
| Distance | Time-of-flight ranging; current hardware guide identifies VL53L4CD family and up to 1300 mm range | One selected near-field corroboration zone | Cannot scan the whole cabin; use as a proximity clue, not proof of a person |
| Light | Ambient/IR/color-related light measurement | Visibility-quality gate using calibrated relative values | Do not assume a lux value or camera visibility without calibration |
| Buzzer | Local audible output | Alert pattern | Test audible level and pattern in venue conditions |
| Pixels | 8 RGB LEDs | State display | Keep colors consistent and readable in bright rooms |
| Vibro | Vibration output | Tactile acknowledgement/alert | Test duration and power behavior |

**Documentation/version caution:** one Arduino Modulino library summary page contains older Distance-chip wording that differs from the current specific ABX00102 hardware guide. Follow the exact current ABX00102 datasheet and the installed library/device version, not an old summary sentence. Ask the hardware subagent to record the exact part identity and check the library implementation before using any chip-specific assumptions.

### 5.3 Qwiic/I2C plan

- Use the Qwiic chain and 3.3V bus as documented for compatible Modulino nodes.
- Bring up each node individually first; only then daisy-chain them.
- Verify all I2C addresses and detect duplicate-address conflicts.
- The current general Modulino guide lists distinct default addresses for the kit devices (for example Thermo 0x44, Distance 0x29, Movement 0x6A, Light 0x53, Buzzer 0x1E, Pixels 0x36, Vibro 0x38). Confirm actual device responses at boot; do not rely on address tables as a substitute for scanning the real bus.
- Use short, secure Qwiic cables; avoid routing sensor cables alongside noisy power wiring.
- Add per-node `present`, `initialised`, `last_success_ms`, and `reading_valid` flags.
- A missing or stale required sensor must never be interpreted as a safe zero reading.

### 5.4 Temperature policy

Do not hardcode a “safe temperature” as if it were a medical or regulatory threshold. Expose a configurable `cabin_temp_warning_c` and optional rise-rate value in local config, mark both `PROVISIONAL`, and choose them only after reviewing a relevant operator policy and measured sensor behavior. If temperature is high but no person is detected, display an environmental warning and require a human check; it does not prove that a person is inside. If a person is detected and the cabin temperature is elevated/rising, escalate the alert severity.

### 5.5 Optional gas/smoke sensor — mandatory electrical gate

The exact sensor model is currently `UNKNOWN`. Do not connect, power, or code against it until a human supplies a model number/photo and the agent verifies:

- Exact module and sensing element part number.
- Required supply voltage and heater/current draw (if applicable).
- Analog output range and digital output logic voltage.
- Whether output is open-collector, comparator output, or analog voltage.
- Required warm-up/burn-in and baseline calibration.
- Environmental cross-sensitivity and allowed test method.
- UNO Q/MCU input voltage tolerance and available ADC resolution/pin mapping.
- Whether safe signal conditioning can be done with components already available.

If any signal can exceed 3.3V, never wire it directly to a 3.3V input. Use a properly calculated divider/level shifter/ADC only when the component and power budget are verified. If safe conditioning is not possible with available parts, **leave the smoke sensor disconnected** and document it as a future extension. Do not generate real smoke or expose people to fumes as a demo. Do not call the prototype a certified fire alarm.

If successfully integrated, add a separately named `GAS_SMOKE_ANOMALY` hazard signal, calibrate it using the manufacturer's safe procedure, and test with an approved safe test stimulus only. It must not be used to claim fire detection performance from an unvalidated bench trial.

---

## 6. AI and data strategy

### 6.1 Model decision

**Primary baseline:** use the current Arduino App Lab `Video Object Detection` Brick with the built-in UNO Q-compatible general-purpose object detector that includes the `person` class (the current catalog describes a YOLOX-Nano option for UNO Q). Confirm the exact model row, runtime, size, input resolution, class labels, and installed version in the actual App Lab model catalogue before selection.

**Custom-model fallback:** if the built-in detector misses the cabin scenarios, create a custom Edge Impulse object-detection project. Set the target to **Arduino UNO Q (Qualcomm QRB2210)**. Use App Lab's documented Edge Impulse integration to train and install the project into a compatible `Video Object Detection` or related vision Brick. Start with the tutorial-compatible input size and model family (for example 320×320 and a supported SSD object detector) only as a baseline; benchmark real cabin coverage before deciding that it is adequate.

**Qualcomm AI Hub:** optional only. AI Hub Workbench can optimize/quantize and profile models for selected Qualcomm platforms and return inference, layer mapping, and memory metrics. However, the team must verify QRB2210 target support, the compatible runtime (QNN/QAIRT, TFLite/LiteRT, or ONNX Runtime), model operators, model packaging, and the actual UNO Q execution route. If any link is uncertain, do not spend critical build time here.

**Do not add an LLM/VLM.** A lightweight person detector plus transparent deterministic policy is the right fit for this safety workflow. An LLM is not required by the judging criteria and would add latency, memory and safety ambiguity.

### 6.2 Vision abstraction

Create a stable interface such as:

```python
class PersonDetector:
    def start(self) -> None: ...
    def infer_next(self) -> "DetectionFrame": ...
    def health(self) -> "DetectorHealth": ...
    def close(self) -> None: ...
```

Implement a Brick-backed adapter first. Keep the safety engine independent of the specific model/Brick so a future Edge Impulse model can replace the baseline without rewriting the policy engine. The actual Brick interface must be copied from current Arduino documentation or a generated official example; the illustrative interface above is not an official API.

Every inference result must include:

- `frame_sequence` and `captured_monotonic_ms`.
- `inference_ms` and `frame_age_ms`.
- Detection class label and raw model score.
- Bounding box if the Brick exposes it.
- Camera/model health status.

Call the score a **model score**, not a calibrated probability, unless calibration is demonstrated.

### 6.3 Data collection principles

**First, prove the installed pre-trained detector.** Do not delay the first hardware demo while collecting a large custom dataset. Custom data is a second phase triggered by measured failure cases.

If custom data is needed:

1. Capture staged samples in a controlled mock cabin with adult team volunteers only. Obtain consent. Do not use real school children or real student data.
2. Include multiple seat positions, aisle/floor positions, sitting/slumped/reclined postures, partial occlusion, different clothing, body sizes, distances, camera angles, and illumination. Include empty-cabin backgrounds and confusing objects such as bags, coats, and seat-shaped objects.
3. Capture at different times/scenes. Do not take many adjacent frames from one video and scatter them randomly across train/test; that creates leakage.
4. Annotate `person` bounding boxes using a consistent policy. Add negative/background images with no person.
5. Create train/validation/test groups by session or scene, not by adjacent frame. Keep the final test split untouched until model/threshold selection is complete.
6. Keep a `data_card.md` with source, consent, license, class definitions, capture setup, split rules, preprocessing, and SHA-256 checksums.
7. Keep raw data out of Git. Add `data/raw/`, `data/processed/`, and local recordings to `.gitignore`. Commit only small approved manifests, test metadata, and license-cleared assets.
8. If using Edge Impulse cloud training, upload only consented, de-identified, non-sensitive samples. State clearly that training may use a cloud service while runtime inference and alarms remain local.
9. Do not scrape random web images or use data without a verifiable license/permission. A model trained on public COCO-style data is a baseline, not validation for a specific bus layout.

**Practical target (PROVISIONAL):** aim for 300–600 distinct, manually reviewed images across the key scenarios if a custom model is required. More important than raw count: diverse independent scenes, correct labels, no data leakage, and a valid holdout test. The concept brief already requires at least 20 visible-person test trials; increase the holdout trials if time allows.

**Child-specific validation boundary:** adult team volunteers are acceptable for safe prototype testing but do not establish detection performance for children. Smaller body size, seating posture, clothing, and partial visibility can change detector behavior. Do not claim validated child detection from adult-only trials. A production evaluation would need an ethically approved, consented protocol and representative validation under the relevant operator's governance.

### 6.4 Data collection assistant tasks

A Claude subagent may:

- Find candidate datasets and document their official source, class labels, license, image count, and known limitations.
- Build a local metadata inventory and deduplication/checksum script.
- Generate annotation QA reports and class distributions.
- Generate a capture checklist, file naming convention, and split manifest.
- Prepare Edge Impulse upload commands where officially supported.

A Claude subagent must **not**:

- Download arbitrary data from social-media accounts or private sources.
- scrape images of identifiable children.
- bypass license/access restrictions.
- silently upload raw user/student video to a cloud training service.
- claim a dataset is license-clear without verifying the dataset's official license terms.

### 6.5 Model evaluation

Report at least:

- Person recall / miss rate on the holdout test set.
- False-clear count and denominator for person-present tests.
- False urgent and false recheck counts for empty-cabin tests.
- Results by scenario: seat/aisle/floor, distance, pose, light, occlusion, camera angle.
- Median and p95 inference time and end-trip-to-alert latency on the actual UNO Q.
- Peak RAM, CPU usage, disk use, and any throttling/crash observed during a soak test.

The concept brief's target is zero false `CLEAR CANDIDATE` events in the controlled person-present test set. Report exactly `0 / N` if achieved. Do not say this proves zero real-world risk; a small controlled test set cannot establish field reliability.

---

## 7. Safety decision model

### 7.1 States

Use a deterministic state machine, unit-tested independently from hardware:

```mermaid
stateDiagram-v2
  [*] --> IDLE
  IDLE --> TRIP_ACTIVE: local trip loaded
  TRIP_ACTIVE --> STOP_CHECK: End Trip requested
  STOP_CHECK --> WAIT_FOR_STOP: movement detected
  STOP_CHECK --> SELF_TEST: stationary for configured dwell
  WAIT_FOR_STOP --> SELF_TEST: stationary for configured dwell
  SELF_TEST --> SCANNING: camera + required sensors healthy
  SELF_TEST --> RECHECK: poor visibility / invalid or stale readings
  SCANNING --> URGENT: person or validated critical hazard
  SCANNING --> RECHECK: uncertain view / occlusion / disagreement / timeout
  SCANNING --> CLEAR_CANDIDATE: repeated no-person results + valid coverage
  CLEAR_CANDIDATE --> HUMAN_CONFIRMED: physical inspection acknowledged
  RECHECK --> SCANNING: supervisor requests another sweep after correction
  RECHECK --> HUMAN_CONFIRMED: human performs and records manual clearance
  URGENT --> HUMAN_CONFIRMED: hazard resolved + human inspection
  HUMAN_CONFIRMED --> TRIP_CLOSED: authorized human closes trip
  TRIP_CLOSED --> IDLE: next trip
  SELF_TEST --> FAULT: hardware/model/Bridge fault
  SCANNING --> FAULT: critical component failure
  FAULT --> RECHECK: fault cleared and human review
```

### 7.2 Decision table

| Evidence | Decision | Rationale |
|---|---|---|
| Valid person detection above empirically selected high threshold | `URGENT` | A visible person remains; do not clear |
| Borderline/unstable person detection | `RECHECK` | Uncertain vision is not proof of absence |
| Repeated no-person detections; camera healthy; coverage map valid; light acceptable; bus stationary; data fresh | `CLEAR CANDIDATE` | Machine candidate only; human confirmation still required |
| Low light / poor camera exposure / blocked lens | `RECHECK` | A dark or blocked view cannot prove emptiness |
| Known blind/uncovered seat zone or persistent occlusion | `RECHECK` | One camera cannot inspect a hidden seat |
| Movement during scan | Abort/pause; then `RECHECK` or restart after stable stop | Prevent a moving vehicle or vibration from producing a false clear |
| Distance sensor indicates nearby object in its one monitored zone | `RECHECK` unless the camera corroborates person, then `URGENT` | ToF is not a person classifier |
| Distance sensor has no object | No independent clear decision | It only sees one short-range zone |
| Elevated temperature alone | Environmental warning + `RECHECK`/human review | Temperature does not prove occupancy |
| Person detected + elevated/rising temperature | `URGENT` with heat-risk escalation | Person plus environmental concern increases urgency |
| Smoke/gas signal above verified calibrated threshold | `URGENT` hazard label, only if sensor gate has passed | Do not call it certified fire detection |
| Missing/stale/invalid required sensor reading | `RECHECK` or `FAULT` | Missing is not zero and must not be interpreted as safe |
| Camera disconnected, model unavailable, invalid output | `FAULT` and hold trip open | No inference means no clear result |
| Bridge heartbeat timeout / Python app crash | MCU outputs fault alert; trip remains open | No stale green state |
| No internet but local board operation is healthy | Continue normally | Internet is not part of the runtime decision path |
| Human manually confirms physical inspection | `HUMAN_CONFIRMED` then `TRIP_CLOSED` | Preserve human responsibility and audit trail |

### 7.3 Threshold policy

All thresholds live in a single versioned config file. Do not scatter thresholds across code. Mark unknown thresholds `PROVISIONAL`; derive final values from measured data. At minimum configure:

- Person high/uncertain model-score thresholds.
- Number and temporal spacing of no-person frames required for a candidate.
- Minimum scan duration and maximum scan duration.
- Camera frame-age timeout.
- Movement/stationary dwell thresholds.
- Light/visibility validity threshold.
- Distance near-zone threshold and validity window.
- Temperature warning level and optional rate-of-rise rule.
- Bridge heartbeat timeout.
- Sensor stale-data timeout per node.

Use separate high and uncertain thresholds/hysteresis so one borderline result cannot oscillate the UI between safe and unsafe states. Tune thresholds on validation data; evaluate once on the held-out test set.

### 7.4 Human-in-the-loop interaction

The UI must distinguish:

- `CLEAR CANDIDATE`: model's repeated local scan supports no visible person; inspect and confirm.
- `MANUAL RECHECK REQUIRED`: view/data/coverage uncertain; a person must inspect or rerun.
- `URGENT`: person or verified hazard signal detected; keep trip open and act.
- `FAULT`: the system cannot safely complete its check.
- `HUMAN CONFIRMED`: responsible person physically inspected and acknowledged.

Do not use a single green `CLEAR` state without the word `CANDIDATE` and without a human confirmation step.

---

## 8. Local UI and event storage

### 8.1 Dashboard requirements

Create a board-hosted, LAN-only dashboard with:

- Product header: `Skooly Smart AI — CabinGuard`.
- `OFFLINE / LOCAL MODE` indicator showing no internet is required for inference.
- Synthetic trip ID, route label, expected/alighted counts (clearly labelled demo data), and trip status.
- Large status badge/text for `URGENT`, `RECHECK`, `CLEAR CANDIDATE`, `FAULT`, or `HUMAN CONFIRMED`.
- `End Trip`, `Run Recheck`, and `Confirm Physical Inspection` controls with confirmation prompts.
- Camera/model health (not a face or identity view by default).
- Live sensor values with freshness and health indicators: movement, light, distance, temperature, humidity, optional verified smoke input.
- Current detection count/model score (never call score a probability) and inference latency.
- Reason codes explaining why a state was selected, e.g. `PERSON_DETECTED`, `LOW_LIGHT`, `CAMERA_STALE`, `MOTION_DURING_SCAN`, `COVERAGE_UNKNOWN`, `SENSOR_MISSING`.
- Timestamped state/event timeline.
- A small metrics panel for measured latency and test counters.

The dashboard must be usable from a browser on the same local network. The web UI is a local operational interface, not an external cloud dashboard.

### 8.2 Privacy defaults

- Process camera frames in memory and discard them after inference.
- Do not record or persist video by default.
- Do not send frames or images to the dashboard's external host; keep all UI assets locally.
- Do not identify faces, infer names, or run emotion/behavior analysis.
- Do not include real student names or identifiers in demo manifests or logs.
- Event logs store only summarized detections, health flags, sensor snapshots, state transitions, model version/hash, and human acknowledgement.
- If a local camera preview is necessary for judging, make it opt-in, local-LAN-only, and visibly indicate that it is a live preview; it must not be recorded.

### 8.3 Event storage schema

Use SQLite (Python standard library) or an equivalent local-only store. A minimal event row should include:

- `event_id`, `trip_id`, `event_type`, `state`, `reason_codes`.
- `wall_time_iso`, `wall_time_valid`, `monotonic_ms`.
- `model_id`, `model_version`, `model_hash`.
- `scan_frame_count`, `person_detection_count`, `max_model_score`, `median_inference_ms`.
- `camera_ok`, `camera_frame_age_ms`, `coverage_profile_id`.
- `movement_summary`, `light_raw_or_relative`, `distance_mm`, `thermo_temp_c`, `thermo_rh`.
- `sensor_validity_json`, `bridge_ok`, `mcu_health`.
- `alert_latency_ms`, `human_ack`, `human_ack_time`.

Do not store image bytes or full frames in this table. Add bounded log rotation and disk-space monitoring.

### 8.4 Clock behavior

The board may not have a correct wall clock when offline. Before the demo, synchronize the clock while the board has network access if possible. Store both wall-clock time and monotonic elapsed time. If the clock is not verified, display `TIME NOT SYNCED` and avoid claiming an accurate real-world timestamp. Monotonic durations and measured latency remain usable.

---

## 9. Offline and deployment architecture

### 9.1 What “offline” means in the demo

The device must not need an internet connection for capture, inference, state decisions, outputs, or event logging. However, a laptop browser still needs a local communication path to the board if the local dashboard is displayed. Therefore, the proof should disconnect the **WAN/internet uplink** while preserving the local LAN/Wi-Fi/Ethernet link between the laptop and UNO Q. If no local LAN is available, use the board's local monitor/UI.

### 9.2 Pre-download before the venue

Before disconnecting from the internet:

- Install App Lab and confirm board firmware/app compatibility.
- Install or confirm required Bricks and their container images.
- Download the chosen model and confirm it is installed locally.
- Download all Python wheels/dependencies required by the app.
- Build the app once and run it after a board reboot.
- Confirm the SQLite store and local web UI start without an internet connection.
- Save a local copy of all required installers, app release, README, demo assets and slide deck.

The first app launch may download Brick containers and AI models; do not make that first launch happen during the offline demo.

### 9.2.1 Local network ports and exposure

Arduino's current App Lab network guide lists (among others) UDP 5353 for mDNS discovery, TCP 22 for SSH/network mode, TCP 7000 as the default WebUI Brick port, and TCP 4912 for video preview/streaming. Confirm the actual ports with `arduino-app-cli app ports <app>`. Expose only what the demo needs on a trusted local network; never port-forward these services to the public internet. If no live camera preview is needed, do not open/use the video stream port.

### 9.3 Deployment path

- App Lab project is the source of truth.
- Use `arduino-app-cli` on the board to create, list, inspect, start, stop, monitor, and build the application.
- Use App Lab's ADB/USB or SSH/network mode to reach the board. The CLI is preinstalled on UNO Q.
- Record the exact board firmware, App Lab, App CLI, Brick, model, and Python dependency versions.
- Build a release artifact (`.ard`) after the final smoke test, but keep editable source in Git.
- Set the app to run at boot only after the app is proven stable.

Do not directly access the MCU serial interface or reconfigure system services unless official documentation or a mentor confirms the need.

---

## 10. Claude toolchain and automation strategy

### 10.1 Primary working environment

Use **Claude Code** as the lead coding agent, from the repository root. The Claude Desktop Code tab is also acceptable if it opens the same local project and provides the same local tool access; the CLI is preferred for reproducible shell commands and Git integration.

On Windows, use the official native PowerShell installer documented by Anthropic; after installation, open a new terminal and verify `claude --version` and `claude doctor`. Install Git for Windows so Claude Code can use its Bash tool, or use WSL2 if that is already the team's preferred development environment. Do not assume a working login/plan simply because the executable is installed.

At research time, Arduino App Lab release 0.13.0 (published 17 December 2026) was the latest release surfaced in official release notes. Re-check before installation, record the exact App Lab/App CLI/board firmware versions, then freeze the tested combination for the event. The release notes mention Brick/model catalogue and agent/editor changes, so do not copy older screenshots or assume an older sidebar/API layout.

### 10.2 What the agent can automate

| Platform/tool | Recommended connection | What Claude can do | Human gate / limitation |
|---|---|---|---|
| Local repository | Claude Code file + shell tools | Create files, code, tests, docs, scripts, Git operations | Review diffs; approve destructive changes/pushes |
| Arduino App Lab | Edit App Lab files + `arduino-app-cli` on board via ADB/SSH | Prepare app, inspect CLI, start/stop/log/build once board is connected | User performs physical USB/hub/power/camera/node connection and initial trust/auth prompts |
| Arduino Bridge | Official Python/C++ Bridge APIs in app source | Implement message protocol and test it with a simulator | Physical verification requires the kit |
| Edge Impulse | App Lab's built-in account pairing + Edge Impulse Studio; optional EI CLI for dataset upload | Prepare dataset manifests, annotation QA, scripts and training configuration; upload through documented tools after auth | User authorizes account pairing, checks consent/licensing, and verifies cloud training result |
| Qualcomm AI Hub | Official Workbench website and/or supported Python SDK | Research targets, run a bounded model experiment if QRB2210 is confirmed | Not a core dependency; exact target/runtime support must be checked |
| GitHub | `gh` CLI first; official GitHub MCP optional | Initialize repo, branch, commit, release, generate PR/repo documentation | User reviews before making repository public or publishing; never expose tokens |
| Blender | Blender installed locally; Python automation/headless render | Generate a 3D bus/camera/sensor cutaway and render deck assets | User reviews visual accuracy; do not depict unverified hardware placement as fact |

Do not promise that every platform has an official MCP server. No dedicated official MCP endpoint is assumed for Arduino App Lab, Edge Impulse Studio, or Qualcomm AI Hub in this plan. Prefer documented CLIs, SDKs, and the supported App Lab integration. Add a custom MCP adapter only if a stable documented API and a concrete need justify the maintenance cost.

### 10.3 Claude subagents

Use focused **subagents** for parallel research/review and then have the lead agent reconcile their findings. Suggested agents are included in `.claude/agents/`. Do not enable experimental Agent Teams by default: the task is largely sequential after initial research, and Agent Teams add token/coordination overhead. Use them only if the team later needs independent multi-file workstreams and accepts their experimental limitations.

### 10.4 MCP and secrets

- Start with built-in filesystem/shell/Git capability; add GitHub MCP only if it provides needed functionality beyond `gh`.
- Keep tokens and passwords in OS environment variables or a local ignored secrets file, never in `CLAUDE.md`, committed config, source code, screenshots, logs, or README.
- Do not let Claude paste API keys into the repository or print them to logs.
- Do not give any external MCP server write access unless necessary.
- Confirm every connected MCP server with Claude Code's `/mcp` command and use minimum privileges.
- Do not share one person's account password across the team. Each platform's auth flow must be performed by the account owner.

### 10.5 Permission and safety rules for Claude

Claude may autonomously edit project files, add tests, run local checks, and execute non-destructive project commands. It must request approval before:

- Installing system-wide software or drivers.
- Flashing/updating board firmware or changing system settings.
- Connecting unknown electrical hardware or switching power rails.
- Deleting files or changing partitions.
- Publishing the repository or Project Hub page.
- Uploading any data to a third-party cloud.
- Pushing tags/releases or using credentials.

Use a `PLAN → IMPLEMENT → TEST → REVIEW` loop. Every phase ends with a short report: files changed, commands run, tests passed/failed, what was not tested, manual actions required, and the next safe step.

---

## 11. Proposed repository structure

Create the App Lab project using the current official App CLI/App Lab template first; do not invent manifest structure. Keep the App Lab-required paths intact.

```text
skooly-cabinguard/
├── CLAUDE.md
├── README.md
├── LICENSE.txt
├── app.yaml                         # Generate/validate with current App Lab tooling
├── python/
│   ├── main.py                      # Required App Lab Python entry point
│   ├── requirements.txt             # Only verified dependencies
│   └── cabinguard/
│       ├── config.py
│       ├── state_machine.py
│       ├── decision_policy.py
│       ├── contracts.py
│       ├── vision/
│       │   ├── base.py
│       │   ├── brick_adapter.py
│       │   └── model_metadata.py
│       ├── hardware/
│       │   ├── bridge_client.py
│       │   └── sensor_snapshot.py
│       ├── storage/
│       │   ├── database.py
│       │   └── event_repository.py
│       ├── ui/
│       │   └── dashboard_adapter.py
│       └── diagnostics.py
├── sketch/
│   ├── sketch.ino                  # Optional App Lab MCU sketch
│   └── sketch.yaml                 # Required if sketch exists; generate/verify
├── tests/
│   ├── unit/
│   ├── integration/
│   ├── scenarios/
│   └── fixtures/
├── data/
│   ├── README.md
│   ├── data_card.md
│   ├── manifests/
│   ├── annotations/                # Ignored unless explicitly approved
│   ├── raw/                        # Always ignored
│   └── processed/                  # Always ignored
├── models/
│   ├── MODEL_CARD.md
│   └── model_manifest.json
├── docs/
│   ├── ARCHITECTURE.md
│   ├── HARDWARE_BRINGUP.md
│   ├── SAFETY_CASE.md
│   ├── VALIDATION_PLAN.md
│   ├── RESULTS.md
│   ├── OPEN_QUESTIONS.md
│   ├── DEMO_SCRIPT.md
│   ├── SLIDE_OUTLINE.md
│   └── decisions/
├── scripts/
│   ├── host_setup_check.ps1
│   ├── board_diagnostics.sh
│   ├── offline_check.sh
│   ├── export_events.py
│   └── generate_test_report.py
├── media/
│   ├── blender/
│   ├── renders/
│   ├── photos/
│   └── demo/
└── .gitignore
```

The test and docs folders can sit beside the App Lab project files. Ensure App Lab's actual app builder does not try to package large raw datasets or video files; add only required files to its data bundle.

---

## 12. Implementation work packages and acceptance gates

### WP0 — Verify requirements, toolchain and board support

**Tasks**

- Read and index the concept PDF and course screenshots in the project docs.
- Verify live event page constraints and capture page date/URL in `docs/OPEN_QUESTIONS.md`.
- Verify current App Lab version, `arduino-app-cli`, Brick catalogue, model catalogue, Edge Impulse target and model mapping.
- Verify whether the actual Edge Impulse Video Object Detection Brick is available for UNO Q.
- Verify if any Qualcomm AI Hub model lists QRB2210 as its exact target; otherwise mark the workstream optional/not in scope.
- Verify Windows host setup and Claude Code access.

**Acceptance**

- A machine-readable environment report exists.
- All unknowns are listed and no unsupported runtime is assumed.
- A current App Lab-generated app template can be created and built or the blocker is documented.

### WP1 — Simulation-first app scaffold

**Tasks**

- Generate the app with `arduino-app-cli app new` or App Lab UI and keep the generated schema.
- Implement config, contracts, logging, state machine and mock adapters.
- Add fake camera detections and fake sensor snapshots for desktop tests.
- Add a small synthetic demo trip manifest.
- Add unit tests for every decision-table row.

**Acceptance**

- Unit tests run on the laptop without a physical board.
- Simulator can execute `End Trip → URGENT`, `End Trip → RECHECK`, and `End Trip → CLEAR CANDIDATE → HUMAN CONFIRMED` flows.
- UI clearly labels mock/simulated data and never presents it as real sensor/AI output.

### WP2 — Hardware sensor and actuator bring-up

**Tasks**

- Connect UNO Q, power, hub, camera and each Modulino one at a time.
- Confirm all required modules by I2C address and expected readings.
- Verify sensor units/ranges, data freshness and boot behavior.
- Implement MCU health flags and fail-safe heartbeat.
- Test Buzzer, Pixels and Vibro patterns.

**Acceptance**

- `board_diagnostics` report lists each connected node and health state.
- Disconnecting a required node causes `RECHECK`/`FAULT`, not a safe reading.
- Killing Linux-side app causes MCU fault alert within measured watchdog timeout.
- No 5V signal is connected to a 3.3V pin.

### WP3 — Camera and local vision baseline

**Tasks**

- Verify UVC camera enumeration and powered-hub operation.
- Add current Video Object Detection Brick via App Lab and inspect the actual Python API.
- Install the UNO Q-compatible person-capable baseline model.
- Test the model with a person, an empty seat, bag/coat, partial occlusion, varying distance, backlight and low light.
- Record model score, latency, frame age and missed detections.

**Acceptance**

- Person class is present in actual model outputs.
- Inference runs on the UNO Q with the WAN disconnected after setup.
- Camera disconnect or stale frames never result in `CLEAR CANDIDATE`.
- Actual board inference timing is recorded.

### WP4 — Safety policy and sensor fusion

**Tasks**

- Integrate Bridge sensor snapshot with vision outputs.
- Implement the state machine and explicit reason codes.
- Add stop verification, camera/light validity, zone coverage, temperature context, and optional smoke adapter behind a disabled feature flag until approved.
- Enforce human confirmation before trip closure.
- Add a local trip-closure lock whenever status is `URGENT`, `RECHECK`, or `FAULT`.

**Acceptance**

- All decision rows pass unit and hardware-in-loop tests.
- No unverified/invalid value can produce `CLEAR CANDIDATE`.
- The local output state and UI status always agree.
- No trip auto-closes from model output alone.

### WP5 — Local dashboard and event log

**Tasks**

- Implement local dashboard using verified `web_ui` Brick/current APIs.
- Display status, sensor health, model version, latency, event timeline and human acknowledgement.
- Add SQLite event records and export.
- Add time-sync validity and disk-usage check.

**Acceptance**

- Works from browser over local network with WAN disabled.
- Events survive app restart and board reboot.
- No raw frame/video is saved in default mode.
- UI exposes reason codes for each state.

### WP6 — Test dataset, evaluation and model tuning

**Tasks**

- Create test matrix and controlled capture protocol.
- If custom training is warranted, label and version the dataset, train in Edge Impulse, install through App Lab and compare against baseline.
- Do not tune thresholds on the sealed holdout test data.
- Run person-present and empty-cabin trials; measure false clears, false alerts, recall and latency.

**Acceptance**

- `docs/RESULTS.md` contains exact trial denominators and scenario breakdown.
- False-clear target is 0 in the controlled person-present test set; any miss is reported and fixed or the limitation is shown as `RECHECK`.
- Median and p95 latency on real hardware are reported.
- Model card lists model source, target, runtime, input size, labels, hash/version, data provenance and limitations.

### WP7 — Offline, reliability and red-team pass

**Tasks**

- Disconnect WAN while preserving local LAN and test the complete flow.
- Cold boot and warm reboot.
- Run a 30-minute soak test.
- Inject missing camera, missing sensor, stale data, movement during scan, model load failure, Bridge disconnect, bad system clock, low disk, low light, obstructed lens and app crash.
- Confirm all failures lead to alert/hold states.

**Acceptance**

- No injected fault produces a green candidate.
- The app restarts cleanly and logs the previous failure.
- No stale UI state remains after reconnection.
- All results distinguish simulator from physical-board tests.

### WP8 — Submission, demo and visual polish

**Tasks**

- Freeze app, model, configuration and dependencies.
- Build `.ard` release and retain source files.
- Create public GitHub repo with source, README, license and results.
- Create Arduino Project Hub page with official KAUST tag.
- Produce 1–2 minute video and slides.
- Generate Blender camera/sensor cutaway only after actual placement/coverage is known.
- Rehearse the exact live sequence and prepare a backup recorded demo.

**Acceptance**

- All required URLs are submitted before 4:30 PM.
- Repo builds from clean checkout using README steps.
- Video shows physical board and real local outputs, not just simulator.
- Claims on slides match logs and test results.

---

## 13. Test plan and edge-case catalogue

### 13.1 Core safety scenarios

| ID | Setup | Expected result |
|---|---|---|
| T01 | Person visible in a seat during sweep | `URGENT`; buzzer/red pixels/vibro |
| T02 | Person visible in aisle/floor | `URGENT` |
| T03 | Person partially occluded but still detected | `URGENT` |
| T04 | Person at farthest visible seat | Detection or `RECHECK`; never silently clear on a miss |
| T05 | Empty visible cabin, adequate light, stable stop, fresh sensors, repeated no-person frames | `CLEAR CANDIDATE` only |
| T06 | Camera lens covered | `RECHECK` |
| T07 | Low light/dark cabin | `RECHECK` |
| T08 | Strong backlight/window glare | `RECHECK` if model/view quality is uncertain |
| T09 | Camera unplugged during scan | `FAULT` |
| T10 | Camera frames stop updating but stream handle remains open | `FAULT`/`RECHECK` due stale frame age |
| T11 | Bus moves during scan | Abort, `RECHECK`, require stable stop before restarting |
| T12 | Distance sensor detects nearby bag | `RECHECK` unless camera confirms person |
| T13 | Distance sensor reports no object | Must not independently produce clear |
| T14 | Light sensor missing/stale | `RECHECK` |
| T15 | Movement node missing or not initialized | `RECHECK`/`FAULT` |
| T16 | Thermo missing/stale | Environmental input unavailable; `RECHECK` if required by configured policy |
| T17 | Elevated temperature, no person detection | Environmental warning + human review; never infer occupant from temperature |
| T18 | Person + elevated/rising temperature | `URGENT` with heat-risk reason |
| T19 | Optional smoke sensor unknown/unverified | Sensor remains disabled/disconnected; core system unaffected |
| T20 | Verified smoke anomaly after safe integration | `URGENT` with explicit un-certified anomaly label |
| T21 | Bridge connection lost | MCU watchdog signals `FAULT`; trip stays open |
| T22 | Python app crashes during scan | MCU watchdog prevents stale green and alerts |
| T23 | Device boots with no internet | App, model, sensors and local UI start from cached assets |
| T24 | WAN disabled but local LAN remains | Local dashboard works; inference and alarms work |
| T25 | Board wall clock incorrect/offline | UI marks time unverified; monotonic latency still measured |
| T26 | Local storage full / write fails | Warning/fault, no green state if required event cannot be recorded |
| T27 | Model missing/incompatible/wrong labels | Startup fault; no scan/clear |
| T28 | Unsupported operator or model runtime failure | Fallback to supported model or `FAULT`; do not silently downgrade |
| T29 | Repeated high false detections from an object | `RECHECK`/URGENT according to threshold; document false-alert rate |
| T30 | Human tries to close trip while status is `URGENT`/`FAULT` | Prevent normal close; require hazard resolution and explicit human confirmation |

### 13.2 Metrics definitions

- **False-clear rate:** person-present trials incorrectly ending in `CLEAR CANDIDATE` divided by all person-present trials.
- **Person recall:** person-present holdout trials with detection divided by person-present holdout trials. Also report by seat/pose/light.
- **False urgent rate:** empty-cabin trials that end in `URGENT` divided by all empty-cabin trials.
- **Recheck rate:** trials routed to `RECHECK` divided by total trials.
- **Alert latency:** elapsed monotonic time from user `End Trip` action or first confirmed detection (define which one) to local output activation. Report median and p95/worst case.
- **Inference latency:** model-reported inference duration for each frame; report median and p95.
- **Availability:** successful scan cycles / attempted scan cycles, including restarts and injected faults.

Do not report a single accuracy number without class balance, sample size, and scenario coverage.

### 13.3 Reliability checks

- Restart App Lab app repeatedly and verify Bridge reconnects.
- Reboot board and verify app startup, model availability, database recovery and node initialization.
- Verify no dependency tries to download from the internet during offline operation.
- Monitor CPU/RAM/disk and thermal behavior during a soak test.
- Test power loss/reconnection; if shutdown is abrupt, verify SQLite recovery and no false closure.
- Check that alert patterns are still understandable under ambient noise/bright lighting.

---

## 14. Data and software security

- Public repository must not contain real student data, personal information, Wi-Fi passwords, device passwords, API keys, private test footage, or account tokens.
- Use least-privilege GitHub credentials; keep repository private during development and make it public only after a manual secrets/data/license scan.
- Keep raw imagery in ignored local folders. Include a `data_card.md` and sanitized metadata only.
- Pin dependencies and record model/Brick/runtime versions.
- Do not run arbitrary shell scripts or install packages from untrusted sources because a web page or dataset README requested it. Inspect scripts before execution.
- Do not open ports on a public router. Keep the demo board on a trusted local network.
- Bind local services to the narrowest required interface and expose only the UI/video ports that are actually used.
- If screenshots or video are captured, ensure no names, account details, IP credentials, browser tokens, or real student faces are visible.
- Add a privacy note to README: no face recognition, no identification, no raw-video upload at runtime, and local processing only.

---

## 15. Differentiators that can make the project stand out

These are ranked by judging value versus time/risk. Build them only after the hardware flow works.

### D1 — Evidence-first “Safety Gate Timeline” (high value, low-to-medium effort)

Show each trip-end decision as a compact evidence trail:

- `Trip ended → stationary confirmed → camera healthy → N frames processed → no person / person found → light valid/invalid → sensor snapshot → decision → local alert`.
- Every decision has reason codes. A judge can see why the system refused to show green.
- Include model/version and inference/alert latency in the event record.

This turns “AI safety” into visible, auditable engineering rather than a black-box claim.

### D2 — “Offline Proof” button / WAN isolation demonstration (high value, low effort)

Add a visible offline badge and a demo procedure. Disconnect WAN access but keep the local laptop-to-board connection. Run the exact detection and alert flow, then open the local event log. Capture a screenshot of the network state or show the board still running with the WAN disconnected. Avoid claiming “air-gapped” if the board and laptop still have a local LAN connection.

### D3 — Fail-safe challenge: three outcomes, not a forced green (very high value, low effort)

The live demo must show all three:

1. Person remains → `URGENT`.
2. Camera view blocked or light reduced → `RECHECK`.
3. Person removed, valid view and repeated no-person detections → `CLEAR CANDIDATE`, then explicit human physical confirmation.

This demonstrates the product's strongest differentiator: uncertainty is treated as a safety condition.

### D4 — Blender 3D cabin cutaway (high visual value, medium effort)

Create a clean 3D cutaway of a simple school-bus cabin. Render:

- camera mount and its measured field-of-view cone;
- measured visible and blocked seat zones;
- exact sensor positions (only after hardware layout is confirmed);
- UNO Q and actuator placement;
- signal flow from camera/sensors → local decision → buzzer/pixels/vibro.

Use a restrained technical aesthetic, labels, a top-down cabin map, and one exploded/transparent view. Do not render fictitious 360° coverage or unverified part placements. Use the camera's documented 80° diagonal FOV only as a starting visual cue; validate actual framing and seat coverage physically.

Deliver: `.blend`, one transparent PNG, one 16:9 hero render, and one architecture overlay. If Blender work threatens software reliability, use a simple SVG/diagram instead.

### D5 — Skooly journey integration mock (high narrative value, low effort)

Show a polished but clearly labelled **local demo manifest** with a synthetic route/trip record, expected passengers, and simulated boarding/alighting totals. Explain that Skooly already knows the expected journey and CabinGuard adds the physical cabin check. Do not claim live Skooly API integration.

### D6 — Real measurement card (high judging value, medium effort)

Create one results graphic with exact trial denominators: false-clear, recall, p50/p95 inference latency, p50/p95 alert latency, CPU/RAM and offline status. Do not invent numbers in advance. Generate the graphic automatically from the test log so slides cannot drift from results.

### Do not spend time on

- A local LLM or chatbot that does not change the safety decision.
- Face recognition or child identity.
- Cloud dashboards or remote notifications as the demo core.
- A complicated backend/database server; local SQLite is sufficient.
- A custom Qualcomm AI Hub pipeline unless the exact target/runtime is proven and it provides a measured improvement.
- A full Skooly product brochure or business-financial pitch.

---

## 16. Pitch, video and Project Hub plan

### 16.1 Six-slide pitch structure

Keep 20–30% of the pitch on Skooly credibility and 70–80% on the new edge capability and live evidence. Use this sequence from the concept brief:

1. **The gap:** the trip record says everyone got off, but the cabin still needs a physical check. Name the transport supervisor as the user.
2. **Why Skooly can solve it:** one Skooly product image, one boarding/alighting/dashboard screen, and the team's verified INJAZ first-place proof if the original award artifact is available. Use no unsupported historic accuracy number.
3. **The new module:** `Skooly Smart AI — CabinGuard`; “Skooly records who boarded. CabinGuard checks whether the visible cabin is clear.” Show the trip hold and three-state decision.
4. **Edge architecture:** UNO Q MPU/MCU split, camera, Modulinos, Bridge, local model, local state machine, no cloud inference/video upload.
5. **Live demo + numbers:** show person → urgent, uncertainty → recheck, empty valid view → clear candidate, followed by human confirmation. Include measured metrics only.
6. **Impact + honest limits:** supports required human inspection; one-camera coverage limits, temperature limitations, prototype-only status, next validation needs.

### 16.2 1–2 minute video storyboard (target 90–110 seconds)

| Time | Visual | Narration/message |
|---|---|---|
| 0–10s | Bus/cabin problem and Skooly trip screen | “A digital trip record cannot physically prove that the cabin is empty.” |
| 10–22s | UNO Q board and sensor labels | “CabinGuard adds an offline edge-AI second check at trip end.” |
| 22–42s | Person in mock cabin; press End Trip; red alert | “A visible person triggers an urgent local alert.” |
| 42–58s | Block lens/reduce light; amber recheck | “When the view is uncertain, the system refuses to issue a green result.” |
| 58–76s | Remove person; repeat scan; green candidate | “Only repeated no-person results with valid visibility create a clear candidate.” |
| 76–90s | Human presses physical-inspection confirmation | “The person responsible still confirms the actual cabin inspection.” |
| 90–105s | Offline badge + local event log + measured result card | “The check runs locally, records evidence, and keeps working without internet.” |

Record a real board run. Do not use simulator output as proof of hardware operation. A backup video is still valuable, but it must not replace the live demo where one is expected.

### 16.3 Project Hub page

Prepare these sections in advance:

- Overview: one-paragraph problem/solution and smart-health/urban-wellbeing alignment.
- Hardware: exact 12-item kit mapping and photos from the actual build.
- AI model and edge logic: model source/target/runtime, inference location, decision state machine, and uncertainty behavior.
- Local privacy/offline behavior.
- Results: exact metrics and limitations.
- Demo video and photo gallery.
- Direct public GitHub repo link.

Use the official KAUST submission tag from the event page. Check the actual page's current tag spelling before publishing; do not invent a tag.

---

## 17. Team ownership and calendar

The original four-week plan in the concept brief no longer fits the current date. Use this compressed calendar: three weeks of pre-work followed by the event's 1.5-day build/submission window. Team size is at most four.

| Owner | Primary ownership | Secondary ownership |
|---|---|---|
| Iyad | Technical lead; Claude Code orchestration; App Lab skeleton; Bridge contract; local UI/storage; integration and release | Final technical validation and README |
| Rayyan | Camera/sensor bring-up plan; tabletop mock-cabin rig; sensor mounting; optional smoke-sensor identification/electrical checks | Hardware photos and final wiring documentation |
| Mohammed | Vision Brick/model; Edge Impulse data/model; person-detection trials; state-machine integration and model evaluation | Inference/latency measurement and failure tests |
| Baraa | Transport-user validation; Skooly story; pitch; demo/video; Project Hub and submission checklist | Test coordination and results narrative |

### Calendar

| Date | Focus | Must be true by end of day |
|---|---|---|
| Dec 20–21 | Requirements lock, official docs check, repo initialization, toolchain setup | Claude Code works; App Lab installed; all unknowns recorded; repo scaffold exists |
| Dec 22–24 | App Lab skeleton, Bridge simulation, UI mock, unit tests | Demo flows run in simulator; no board required |
| Dec 25–28 | Vision baseline research, Edge Impulse account/pairing, data capture protocol, model selection | Model route decided and verified on documentation/catalog; data rights documented |
| Dec 29–Jan 1 | State machine, logging, UI and failure simulation | Full simulated flow, all decision-table unit tests pass |
| Jan 2–4 | Validation scripts, test matrix, Blender cutaway draft, slides/video outline | All test scripts/docs ready; visual asset uses no unverified placement |
| Jan 5–6 | Independent red-team review, dependency/model pre-download plan, GitHub docs | Blockers resolved or explicitly deferred; host setup repeatable |
| Jan 7 | Release-candidate freeze; dry-run using simulator and any available physical hardware | Backup app/model/video/slides on laptop; no last-minute dependency risk |
| Jan 8 | Early kit pickup if arriving; board and sensor bring-up | Actual hardware inventory and first camera/sensor smoke tests recorded |
| Jan 9 | Main integration day | Working physical demo, local UI, logging, three states and offline run |
| Jan 10 morning | Reliability, metrics, video, docs; workshop only if useful and not disruptive | Feature freeze; video and submission assets substantially complete before afternoon |
| Jan 10 by 3:45 PM target | Upload/publish and final form | All submission links checked and form submitted with buffer before 4:30 PM |

### Event-day time protection

- Treat 4:30 PM as a hard cutoff; target submission at 3:45 PM.
- Have at least two people know how to restart the board app and run the demo.
- Do not rely on the 2–4 PM workshop to complete a required part of the product.
- Freeze UI polish before the afternoon workshop. Fix only critical bugs after freeze.
- Keep a printed/phone checklist for cables, power, model, startup order, offline switch, demo sequence, and backup video.

---

## 18. Human preparation checklist — do before Claude starts hardware integration

### Laptop and accounts

- [ ] Install current Arduino App Lab for Windows/macOS/Linux; on Windows use 64-bit supported version.
- [ ] Open App Lab, sign into Arduino account and verify the app editor opens.
- [ ] Install Git and Git for Windows (recommended for Claude Code's Bash tooling on native Windows).
- [ ] Install Claude Code using Anthropic's official installer; open a new terminal and verify `claude --version` and `claude doctor`.
- [ ] Confirm the account/console has Claude Code access; executable installation alone does not guarantee service entitlement.
- [ ] Install GitHub CLI (`gh`) and authenticate with minimum required repo permissions, or decide to use GitHub MCP.
- [ ] Create/sign into Edge Impulse Studio and authorize App Lab pairing when prompted.
- [ ] Qualcomm AI Hub account is optional; do not block the project on it.
- [ ] Install Blender only if there is enough time for the 3D cutaway; otherwise use generated vector diagrams.

### Project and data

- [ ] Create a private working GitHub repository first; make it public only after a secrets/data/license review.
- [ ] Gather the real Skooly logo/product images and a single existing boarding/alighting/workflow screen suitable for the pitch. Remove any real student PII.
- [ ] Gather the original INJAZ award artifact and only original Skooly test logs that can be independently shown. The concept PDF explicitly warns that the historical emergency-test accuracy values are inconsistent; do not repeat 92% or 89% until raw data are reconciled.
- [ ] Prepare adult volunteer consent and a controlled mock-cabin capture area if a custom dataset is needed.
- [ ] Identify the exact optional smoke sensor part number and photograph both sides of its module; do not connect it yet.

### Before travelling / before offline testing

- [ ] Download the official event-required tools and verify they launch.
- [ ] Download the selected AI model, Brick assets, container images and Python dependencies.
- [ ] Run the app at least once while online so first-run assets are cached.
- [ ] Save installers, source repo, model metadata, release `.ard`, slide deck and demo video locally.
- [ ] Bring a laptop charger, USB cable, a powered hub if a backup is available, and any safe test/mounting materials allowed by the event.
- [ ] Do not bring unknown mains-powered or vehicle-power wiring into the demo setup.

---

## 19. Open questions / gates that cannot be honestly pre-resolved

1. **Smoke sensor exact identity:** model, board, output voltage/type and power draw unknown. This is the only extra hardware item that cannot be specified safely from the information supplied.
2. **Actual camera mounting and coverage:** must be measured on the physical mock cabin. One camera's field of view does not guarantee all seats are visible.
3. **Actual UNO Q/firmware/App Lab versions at kit handover:** verify before deploying; the event may supply a kit with a different image than the one current online docs describe.
4. **Exact built-in detector catalog row and Brick methods:** inspect App Lab's current model catalogue and Brick API at the moment of implementation; do not copy a method name from an old example.
5. **Optional Qualcomm AI Hub support:** verify exact QRB2210 target and deployment runtime in Workbench/App Lab before attempting it.
6. **Human trip-confirmation interface:** the demo can implement a local acknowledgement button; any production Skooly roles/permissions/API integration is future work.
7. **Temperature escalation values:** require documented operator/authority policy and physical calibration; no universal threshold is supplied by the concept.
8. **Final Skooly visual assets and award/test evidence:** use only original artifacts the team can verify.

---

## 20. Final validation pass — plan challenged against blind spots

This validation pass was performed after drafting the architecture and work plan. The checks below are deliberate corrections to the first-pass assumptions.

| Blind spot found | Correction built into this specification |
|---|---|
| Original concept schedule says four weeks, but only ~3 weeks remain before Jan 8 | Compressed calendar with pre-event software/simulation and on-site hardware integration only |
| Workshops overlap the 4:30 PM submission deadline on Jan 10 | Core work is finished before the afternoon; target upload 3:45 PM |
| “Offline” could be misinterpreted as disconnecting every network interface and losing the dashboard | Define offline as no WAN/internet while retaining a local LAN, or use board monitor |
| App Lab first launch may download Brick containers/models | Explicit pre-download, first-run and cold-boot tests before the event |
| Qualcomm silicon could be mistaken for automatic Qualcomm AI Hub/NPU support | AI Hub gated on exact QRB2210 target/runtime support; Edge Impulse is the primary custom path |
| A model's no-person output could be treated as proof every seat is empty | Require valid measured coverage, repeated frames, conservative `RECHECK`, and human inspection confirmation |
| Camera could be 4K but model input much smaller | Require input size/latency/coverage benchmark and correct aspect-preserving preprocessing |
| Light sensor alone might not represent usable camera visibility | Combine calibrated light reading with camera/frame quality; low confidence or poor view means `RECHECK` |
| Distance sensor could be oversold as a cabin occupancy sensor | Restrict to one near-field corroboration zone; absence of a range hit cannot clear the cabin |
| Movement sensor could be mounted loosely or measure engine vibration | Rigid mounting, measured stationary dwell and movement-during-scan abort |
| Temperature might be treated as proof of a person or medical heat stress | Separate environmental warning from person detection; no WBGT/medical claim |
| Unknown smoke sensor could damage UNO Q input or create false fire claims | Hard electrical gate; keep disconnected if voltage/model are unverified; never call it certified |
| App/Bridge failure could leave a stale green indicator | MCU watchdog and fault output; stale data/Bridge loss blocks candidate state |
| Event log timestamp might be wrong with internet off | Keep wall-clock validity and monotonic time; show `TIME NOT SYNCED` when needed |
| Camera images collected for training might leak real student data to cloud | Adult-only consented sample set, de-identification, data card, upload gate and no runtime video storage |
| Adjacent video frames might leak into both train and test | Split by capture session/scene and seal holdout test data |
| A small test count could be presented as proof of safety | Report exact `0/N` denominators and scenario coverage; explicitly disclaim field reliability |
| App manifest or Brick APIs might change | Generate app from current App Lab CLI/template and inspect installed Brick interfaces; don't invent schema |
| A future Skooly API might be implied by the demo | Use synthetic local manifest; clearly label live API integration as future work |
| Claude might modify hardware, publish data or expose credentials without permission | Explicit manual gates, least-privilege tokens, no secrets in repo, human approval before external publishing |

### Validation verdict

**The plan is ready for Claude to begin repository setup, requirements verification, toolchain preparation, simulation, documentation, unit tests, model-catalog verification, and data-protocol preparation.** It is not yet safe to finalize smoke-sensor wiring or claim full physical-cabin coverage; those require exact hardware inspection and physical tests. The first hardware session should validate camera, sensors, Bridge and watchdog before any optional feature is added.

---

## 21. Official references checked on 20 December 2026

### KAUST event

- KAUST ISL — Edge AI for Smart Cities Hackathon 2027: https://isl.kaust.edu.sa/events/by-type/competition/2027/01/09/edge-ai-smart-cities-hackathon

### Arduino / UNO Q / App Lab

- UNO Q hardware and architecture: https://docs.arduino.cc/hardware/uno-q
- UNO Q User Manual: https://docs.arduino.cc/tutorials/uno-q/user-manual
- Arduino App Lab app structure (`app.yaml`, `python/main.py`, `sketch/sketch.ino`): https://docs.arduino.cc/software/app-lab/apps/about-apps
- Arduino App CLI: https://docs.arduino.cc/software/app-lab/cli/cli
- Bridge API and constraints: https://docs.arduino.cc/software/app-lab/bridge/bridge-api
- AI Models in App Lab / Edge Impulse target mapping: https://docs.arduino.cc/software/app-lab/integrations/models
- Custom AI Models for Arduino App Lab: https://docs.arduino.cc/tutorials/uno-q/custom-ai-models
- Arduino USB Camera: https://docs.arduino.cc/hardware/usb-camera
- USB Camera connection guide: https://docs.arduino.cc/tutorials/usb-camera/user-manual
- Modulino Thermo: https://docs.arduino.cc/hardware/modulino-thermo
- Modulino Movement guide: https://docs.arduino.cc/tutorials/modulino-movement/how-movement
- Modulino Distance guide: https://docs.arduino.cc/tutorials/modulino-distance/how-distance
- Modulino Light: https://docs.arduino.cc/hardware/modulino-light
- General Modulino wiring guide: https://docs.arduino.cc/tutorials/modulino-vibro/how-general
- Arduino Modulino library: https://docs.arduino.cc/libraries/arduino_modulino
- App Lab release notes (0.13.0, 17 Dec 2026): https://docs.arduino.cc/software/app-lab/release-notes/release-0-13

### Edge Impulse / Qualcomm

- Edge Impulse CLI: https://docs.edgeimpulse.com/tools/clis/edge-impulse-cli
- Qualcomm AI Hub Workbench overview: https://workbench.aihub.qualcomm.com/docs/hub/overview.html
- Qualcomm QRB2210 product page: https://www.qualcomm.com/internet-of-things/products/q2-series/qrb2210

### Claude Code

- Claude Code overview / Windows installation: https://code.claude.com/docs/en/overview
- Claude Code subagents: https://code.claude.com/docs/en/sub-agents
- Claude Code agent teams and limitations: https://code.claude.com/docs/en/agent-teams
- Claude Code hooks: https://code.claude.com/docs/en/hooks

---

## 22. Definition of done

The project is ready for submission only when all of the following are true:

- [ ] Physical UNO Q runs the selected model locally with WAN disconnected.
- [ ] Camera and required sensors are healthy and their measurements are recorded.
- [ ] Person-present scenario results in local `URGENT`.
- [ ] Poor visibility/occlusion/sensor fault/movement results in `RECHECK`/`FAULT`, never false clear.
- [ ] Empty valid-view scenario produces `CLEAR CANDIDATE`, then waits for human inspection acknowledgement.
- [ ] Buzzer, Pixels, and Vibro produce distinguishable states.
- [ ] Local event log records state, reasons, sensors, model version and measured latency.
- [ ] Offline test passes with no internet access and local UI path preserved.
- [ ] Failure-injection matrix has been run and recorded.
- [ ] README, license, hardware setup, model card, results and limitations are complete.
- [ ] Public GitHub repo and Arduino Project Hub page are live and cross-linked.
- [ ] 1–2 minute demo video and slide deck are ready.
- [ ] Final submission form is submitted before 4:30 PM on 10 January 2027.

**Final message expected from the lead agent:** a concise release report listing exact tested device/model/software versions, measured metrics, limitations, outstanding risks, all submission URLs, and any claims intentionally excluded.

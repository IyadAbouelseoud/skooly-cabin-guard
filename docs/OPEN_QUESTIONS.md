# Open questions

Nothing here has run on a real UNO Q yet. This is what the first hour with the board must answer.

| # | Question | How to check | Status |
|---|---|---|---|
| 1 | How long does the AI take per picture on the board? | "Numbers and proof" on the driver screen, after five checks | OPEN |
| 2 | Does the sketch build with the library versions in `sketch.yaml`? | Run `1-parts-test` | OPEN. Type-checked against Modulino 0.7.0 with stand-ins for the sensor chips, not with Arduino's compiler |
| 3 | Can the phone reach port 8080 on the venue Wi-Fi? | Open the driver screen on a phone. If blocked, use a phone hotspot | OPEN |
| 4 | Does the AI see a doll or a child-size person in our seats? | 10 checks per seat | OPEN |
| 5 | Which thresholds fit the real table and light? | `docs/VALIDATION_PLAN.md` | OPEN |
| 6 | Is code written before the event allowed? | Ask the organisers | OPEN |
| 7 | What is the exact KAUST tag for Arduino Project Hub? | Ask the organisers | OPEN |
| 8 | Smoke sensor voltage and current | Datasheet and a meter | BLOCKED: do not connect |

## Answered from Arduino's own source code (24 Dec 2026)

| Question | Answer |
|---|---|
| Does the video detection brick report empty pictures? | No. `VideoObjectDetection` calls back only when it finds something (app-bricks-py). We use the image brick `arduino:object_detection`, which always answers |
| Bridge calls | `Bridge.call(name, *args, timeout=)` in Python, `Bridge.provide_safe(name, fn)` in the sketch |
| `app.yaml` and `sketch.yaml` format | Same as Arduino's examples; library versions are required |
| Camera number | `Camera(0)` is the first USB camera, whatever its `/dev/video` number |
| Can our own web page run next to the brick? | Yes, any port listed under `ports:` in `app.yaml` |
| Custom Edge Impulse model | Chosen in the brick's AI models tab; the image brick reads it from `EI_OBJ_DETECTION_MODEL` |

## Decided

- App at the repo root: `decisions/0002-app-at-repo-root.md`
- Own web server: `decisions/0003-own-dashboard-server.md`
- Image brick with our own camera loop: `decisions/0004-image-brick-and-camera-loop.md`

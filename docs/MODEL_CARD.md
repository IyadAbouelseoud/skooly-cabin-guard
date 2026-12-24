# Model card

Fill one column per model you benchmark. The policy does not change when the model changes.

| Field | Ready AI (default) | Our own AI |
|---|---|---|
| Name / source | App Lab object-detection brick, YoloX Nano | Edge Impulse project 1200227, block YOLO-Pro (nano, attention + SiLU), trained 24 December 2026 |
| Classes used | `person`, plus `backpack`, `handbag`, `suitcase`, `teddy bear` | `person`, `bag` |
| Input size | 416 x 416 in our laptop test | 320 x 320, whole picture with black borders |
| Precision | chosen by App Lab | float32 |
| File / SHA-256 | installed by App Lab | `models/model.eim`, `79a92d770368c130c8761ae43d32387af39ea870afec8f6721db0a27176646e8` |
| Runs on | QRB2210 CPU | QRB2210 CPU (Linux AARCH64 build) |
| Latency on the board | not measured yet | not measured yet |
| Training data | COCO | See `DATA_CARD.md`: 3,118 pictures, 20 rounds, Tesla T4 |
| Score limits in `config/policy.json` | `person_score_uncertain` 0.30, `item_score_min` 0.40 | `own_ai`: 0.25 and 0.80 |

## The exam (24 December 2026, on a computer, not on the board)

Both AIs looked at the same 812 pictures. Neither was trained on them. `python training/compare.py` prints this table.

| | Ready AI | Our own AI |
|---|---|---|
| People found, normal pictures | 199 of 211 | 201 of 211 |
| Of these, people lying down | 45 of 49 | 48 of 49 |
| People found, half hidden | 54 of 92 | **75 of 92** |
| People found, picture on its side | 145 of 211 | **195 of 211** |
| False alarms, no person there | 14 of 298 | **2 of 298** |
| Bags found | 30 of 90 | **81 of 90** |
| Bags seen on empty seats | **2 of 208** | 4 of 208 |

How to read it, honestly:

- **Normal pictures are a tie.** Two people more or less in 211 is luck.
- **The score limits of our AI were set on other pictures:** 595 extra photos that are not in the exam and not in
  the training. We did this after a first look at the exam with the ready AI's limit (0.30), where ours found 198 of
  211 people and would have missed our own rule by one person. In the extra photos, which had no blurred faces and no
  covers, ours found 293 of 300 sitting people and the ready AI 297, with 7 against 14 false alarms.
- **The half-hidden pictures are made by the computer** the same way in training and exam. Real hidden people may be harder.
- **Our AI likes to call a big leather chair a bag.** That is why its bag limit is high.
- The pictures are internet photos of adults. No bus, no children, no board. This is a comparison, not a safety promise.

## How our own AI gets onto the board

In App Lab, signed in with the same Arduino account: Object Detection brick → **AI models** → download
`skooly-cabin-guard` → **Brick Configuration** → choose it → **Save** → **Run**
([Edge Impulse guide](https://docs.edgeimpulse.com/hardware/deployments/run-arduino-app-lab)).
App Lab writes the choice into `app.yaml`, and `python/main.py` then uses the `own_ai` score limits by itself.
To make a new version, see [`training/`](../training/README.md).

## Intended use

Detect visible people in a small cabin as one input to a deterministic decision policy. Never used alone to
declare a cabin empty.

## Out of scope

Face recognition, identity, age estimation, emotion, counting students against a roster, medical state.

## Known failure modes

- Small, curled-up or mostly hidden children; children under blankets.
- Strong backlight from windows; very low light.
- Posters or printed images of people (false positives → URGENT; acceptable direction of error).
- Mannequins and plush toys may score differently from real children: our trial results are a proxy.

## Quantization note

int8 stores each weight in 1 byte instead of 4 (float32): about 4× smaller and usually faster on a CPU without
an NPU, sometimes with lower accuracy on small objects. We choose between them using board-measured latency
**and** the person-trial miss count, never latency alone.

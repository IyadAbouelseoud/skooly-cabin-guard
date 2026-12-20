# Model card

Fill one column per model you benchmark. The policy does not change when the model changes.

| Field | Model A (baseline) | Model B (custom) |
|---|---|---|
| Name / source | App Lab object-detection brick, YoloX Nano (default) | Edge Impulse project `________` |
| Task | Person detection (bounding boxes) | Person detection |
| Classes used | `person` only (others ignored) | `person` |
| Input size | | |
| Precision | | int8 / float32 |
| File / SHA-256 | | |
| Runs on | QRB2210 CPU (Cortex-A53) | CPU or Adreno GPU target |
| Latency p50 / p95 (board) | | |
| Peak RAM | | |
| Training data | Provider's dataset (see their licence) | See `DATA_CARD.md` |
| Thresholds used | high `person_score_high`, uncertain `person_score_uncertain` | same keys, recalibrated |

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

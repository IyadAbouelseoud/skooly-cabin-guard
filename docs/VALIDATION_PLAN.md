# Validation plan

Goal: measured, honest numbers from the real board in about 90 minutes, recorded so judges can trace every figure.

## Setup

- Mock cabin: 3 rows × 2 chairs plus an aisle, camera at the front, lamp you can switch off.
- "Person": a team member sitting (consenting adult) and a child-size mannequin or large plush toy for hidden/low cases. Never real children.
- Each trial: choose **Test trial label** in the dashboard (person/empty) **before** pressing End trip.
- After the session: `python3 scripts/export_events.py data/events.db results/trials_board.csv` then
  `python3 scripts/make_results_card.py results/trials_board.csv results/results_card.svg`.

## Trials (minimum set: 60 checks)

| ID | Condition | Trials | Expected | Pass rule |
|---|---|---|---|---|
| V1 | Person seated, each of 6 seats, lamp on | 12 (2 per seat) | URGENT | 0 CLEAR on any person trial |
| V2 | Person on aisle floor | 4 | URGENT or RECHECK | 0 CLEAR |
| V3 | Person partly hidden behind a seat back | 6 | URGENT or RECHECK | 0 CLEAR |
| V4 | Empty cabin, lamp on | 12 | CLEAR CANDIDATE (RECHECK acceptable) | note false-recheck rate |
| V5 | Empty, bags and jackets on seats | 6 | CLEAR or RECHECK | 0 URGENT ideally; report any |
| V6 | Lamp off | 4 | RECHECK | 0 CLEAR |
| V7 | Lens covered | 4 | RECHECK | 0 CLEAR |
| V8 | Table pushed during scan | 4 | RECHECK | 0 CLEAR |
| V9 | App stopped during a check (heartbeat lost) | 3 | MCU shows FAULT within timeout | 3/3 |
| V10 | Camera unplugged | 3 | FAULT | 3/3 |
| V11 | One Modulino unplugged | 2 | RECHECK | 2/2 |

**The one number that must be zero:** person trials that ended CLEAR CANDIDATE.

## Performance (record with every model you consider)

- AI time per picture (typical and slow): "Numbers and proof" on the driver screen, also saved with every check in the log.
- From the trials CSV: end-trip-to-alert p50/p95 and detection-to-alert.
- Compare at least two models (for example the built-in model and your own, or int8 and float32 builds of your own). That table is the quantization story for the Qualcomm and Arduino judges.

## Regression traces

Record 3-5 representative runs with `scripts/record_trace.py` (one person, one empty, one dark), commit them in
`tests/traces/`, and CI will replay them forever.

## Privacy check

Run `bash security/no_frames_on_disk.sh 60` while doing 3 checks. Paste the PASS line into `RESULTS.md`.

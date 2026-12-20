# Safety case

**Claim:** CabinGuard never tells a driver the cabin is clear on its own, and it raises an alarm or asks for a
recheck whenever it cannot be sure. It is a second pair of eyes, never a replacement for the walk-through.

## Hazards and how each is handled

| # | Hazard | Control in the design | Evidence |
|---|---|---|---|
| H1 | A child is visible but missed | Separate high and uncertain score thresholds; a single uncertain or single high hit gives RECHECK, not clear; `person_min_hits` repeated hits give URGENT | `test_policy.py::test_single_hit_is_not_enough_for_urgent_or_clear`, scenario `person_faint` |
| H2 | A child is hidden from the camera | Seat map with visibility; a hidden zone forces RECHECK (`ZONE_NOT_VISIBLE`); the claim "whole cabin" is never made | `test_hidden_zone_blocks_clear`, scenario `hidden_seat` |
| H3 | Dark cabin or covered lens | Frame brightness (luma) and Light Modulino; either low gives RECHECK | scenarios `dark`, `lens_blocked` |
| H4 | Camera frozen, unplugged or model crashed | Frame sequence and age tracked; stale ratio, insufficient frames, health check → RECHECK or FAULT | scenarios `camera_frozen`, `camera_unplugged`, `model_fault` |
| H5 | Bus still moving / bumped during scan | Stationary dwell before scan; motion during scan aborts | scenarios `bus_moving`, `bumped` |
| H6 | Sensor unplugged or returning junk | Validity flags, freshness, NaN/inf rejected; missing is never zero | `test_fuzz.py`, scenario `light_missing` |
| H7 | Linux app crashes after showing a result | MCU heartbeat watchdog switches to FAULT pattern by itself | `sketch.ino` loop(); to be verified on the board (VALIDATION_PLAN V9) |
| H8 | Result cannot be recorded | Log before display; storage failure turns clear into RECHECK | `test_storage_failure_blocks_green` |
| H9 | Alarm ignored | Unacknowledged URGENT escalates after `urgent_ack_escalate_s` | `test_urgent_alert_and_escalation` |
| H10 | Trip closed without anyone looking | State machine has no path to TRIP_CLOSED except through HUMAN_CONFIRMED; PIN with lockout; URGENT also needs "person helped off" | `test_state_machine.py`, `test_clear_requires_pin_then_close`, `test_pin_lockout_after_repeated_failures` |
| H11 | Someone edits the log to hide a missed alarm | SHA-256 hash chain; any edit or delete is detected | `test_tampering_is_detected`, `scripts/verify_log_chain.py --tamper-demo` |
| H12 | Heat misread as proof of a child | Temperature never creates URGENT alone; with a person it escalates; without one it is RECHECK context | `test_any_doubt_is_recheck[TEMP_HIGH]` |
| H13 | Smoke sensor damages the board | Not connected. Stays out until the electrical gate in the master spec passes | OPEN_QUESTIONS Q12 |

## Decision precedence (`policy.decide`)

1. Repeated high-confidence person → **URGENT** (with heat escalation if rising or high). A person beats every fault.
2. Camera, model or Bridge failure → **FAULT**.
3. Any doubt → **RECHECK**, with every reason listed.
4. Only if nothing above applies → **CLEAR CANDIDATE**. Still needs a human.

## What we do NOT claim

- Whole-cabin coverage. One camera and one short-range ToF sensor cannot see under seats or behind backs.
- Detection accuracy beyond the measured trials in `RESULTS.md`, on our small mock cabin.
- Medical or heat-stroke diagnosis. Temperature and humidity are environmental context.
- Certified safety-device status. This is a hackathon prototype.

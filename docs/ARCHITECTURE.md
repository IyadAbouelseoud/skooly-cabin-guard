# Architecture

## Split across the two processors

| Arduino UNO Q part | Runs | Our code |
|---|---|---|
| Qualcomm QRB2210 (Debian Linux, 4× Cortex-A53, Adreno 702 GPU, **no NPU**) | Camera, detector, scanner, decision policy, state machine, SQLite log, dashboard, outbox | `python/` |
| STM32U585 MCU (Zephyr) | Modulino sampling (Thermo, Distance, Movement, Light), alarm outputs (Pixels, Buzzer, Vibro), heartbeat watchdog | `sketch/sketch.ino` |
| Bridge (RPC between them) | `get_snapshot()`, `set_alert(pattern)`, `heartbeat(counter)` | `hardware/bridge.py` |

Why this split: the MPU has the memory and the Linux camera stack for vision; the MCU is real-time and
keeps working if Linux crashes, so it owns the alarm and the fail-safe.

## Data flow of one trip-end check

1. Driver presses **End trip and check cabin** (dashboard, phone on the same network).
2. `STOP_CHECK` / `WAIT_FOR_STOP`: movement must stay under `movement_threshold_g` for `stationary_dwell_s`. A missing movement reading never counts as still. Timeout gives RECHECK (`NOT_STATIONARY`); a lost Bridge gives FAULT.
3. `SELF_TEST`: detector health and one MCU snapshot. Camera or model down, or no Bridge: FAULT.
4. `SCANNING` (3-12 s): every new frame is counted, aged and checked for brightness; every person box is mapped to a seat zone by its centre; sensors are read each loop. Stops early on a confirmed person (fast alert), a fault or motion.
5. `policy.decide(evidence)` returns URGENT, FAULT, RECHECK or CLEAR_CANDIDATE plus the reasons and per-seat statuses.
6. The result is written to the log **before** it is shown. If the write fails, a clear result becomes RECHECK (`STORAGE_FAULT`).
7. The MCU gets the alarm pattern. URGENT not acknowledged within `urgent_ack_escalate_s` escalates (stronger pattern, `ESCALATED_TO_SCHOOL` event for Skooly).
8. A human confirms with the PIN (and, for URGENT, ticks "person helped off the bus"). Only then can the trip close.

## Modules

```
contracts.py  ← shared types; no logic
config.py     ← loads policy.json / zones.json; ZoneMap.zone_for_box()
scanner.py    ← evidence only
policy.py     ← decision only (pure, deterministic)
state_machine.py ← allowed transitions
service.py    ← orchestration, human gates, escalation, heartbeat, status read model
storage.py    ← hash-chained events + outbox
outbox.py     ← sync thread
web.py        ← HTTP API + static dashboard
alerts.py     ← state → pattern numbers (contract with sketch.ino)
vision/*, hardware/*, sim/* ← adapters (swap without touching the logic)
```

The same `CabinGuardService` runs in the simulator (mock adapters, real or fake clock) and on the board
(brick or `.eim` detector, Bridge link). Only adapters differ, which is why the simulator results are a
meaningful test of the logic.

## Alarm pattern contract (`alerts.py` ↔ `sketch.ino`)

| # | Pattern | Used for |
|---|---|---|
| 0 | off | idle |
| 1 | dim white | trip active |
| 2 | blue sweep | stop check / scanning |
| 3 | red flash, fast beep, vibration | URGENT |
| 4 | red strobe, continuous tone, long vibration | URGENT escalated |
| 5 | amber, slow beep | RECHECK |
| 6 | cyan pulse, silent | CLEAR CANDIDATE (deliberately not green) |
| 7 | magenta, triple beep | FAULT (also the MCU's own watchdog pattern) |
| 8 | solid green | HUMAN CONFIRMED (the only green) |

## Bridge snapshot format

`"t_c,rh,light_rel,dist_mm,move_g,flags,age_ms"`, about 40 bytes. `flags` bits: 0 thermo, 1 light,
2 distance, 3 movement, 4 humidity. A bit at 0 means missing. NaN or infinite values are treated as missing.
A malformed string makes the whole snapshot a Bridge fault.

## Storage

SQLite (`data/events.db`, WAL). Table `events(id, trip_id, event_type, state, reasons, payload, wall_time,
monotonic_ms, prev_hash, hash)`, where `hash = SHA-256(prev_hash + canonical JSON of the event)`.
Table `outbox` tracks which events still need to reach Skooly. `scripts/verify_log_chain.py` checks the chain.

## Network and ports

| Port | Service | Exposure |
|---|---|---|
| 8080 | CabinGuard dashboard + API (board) | Local network only; POSTs need header `X-CabinGuard: 1` (blocks cross-site form posts); PIN with lockout |
| 8000 | Simulator (laptop) | 127.0.0.1 unless `--lan` |
| 8090 | Mock Skooly (laptop) | 127.0.0.1 unless `--lan` |
| 7000 | App Lab WebUI (board, App Lab's own) | Not used by us |

No internet is needed at any point of a check. The outbox only syncs when a URL is configured and reachable.

## Version record (fill on the board)

| Item | Version / value | Date checked |
|---|---|---|
| Board image (Debian) | | |
| Arduino App Lab | | |
| Object detection brick / model | | |
| Edge Impulse SDK / `.eim` file + SHA-256 | | |
| Arduino_RouterBridge / Arduino_Modulino library | | |
| Python | | |

`python3 scripts/benchmark.py --system-only` writes most of this to `results/system_info.json`.

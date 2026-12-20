# Demo script (video 1:45, live pitch 3 min)

## Video, 1 min 45 s

| Time | Picture | Voice-over (EN; Arabic subtitles) |
|---|---|---|
| 0:00-0:10 | Empty bus at dusk, then the Blender twin turntable | "Every year children are forgotten in vehicles. The last check is one tired person walking the aisle." |
| 0:10-0:20 | Skooly app: student boarded / alighted | "Skooly already knows who boarded. CabinGuard checks who is still on board." |
| 0:20-0:45 | Real mock cabin: driver taps End trip; blue sweep on Pixels; person in seat 3B → red, buzzer | "On-device AI on the Arduino UNO Q. No internet. In about two seconds: someone is in seat 3B." |
| 0:45-1:05 | Cover the lens → amber RECHECK with reason in Arabic and English | "If it cannot see, it says so. It never fakes a green light." |
| 1:05-1:20 | Stop the app → MCU turns magenta on its own | "If the Linux side crashes, the microcontroller raises a fault by itself." |
| 1:20-1:35 | PIN confirm, trip closes; log chain "intact"; mock Skooly receives the event when Wi-Fi returns | "A human always confirms. Every result is in a tamper-evident log, synced to Skooly when online." |
| 1:35-1:45 | Results card + logo | "Skooly CabinGuard. Nobody left behind." |

## Live pitch, 3 minutes

1. **Hook (20 s):** the forgotten-child problem, one sentence, one number with its source.
2. **Demo (90 s):** judge sits in a seat → URGENT. Judge covers the lens → RECHECK. Hand them the Judge Challenge card.
3. **How (40 s):** two-brain architecture slide; model benchmark table (int8 vs float32 on the board).
4. **Proof (20 s):** results card: person trials, zero missed, latency p50/p95. Security probe 22/22.
5. **Business (10 s):** Skooly add-on per bus; pilot plan.

## Backup plan

- Board fails: run `python3 sim/run_sim.py --lan` on the laptop and show it on the phone (clearly say "simulator").
- Venue Wi-Fi fails: phone on the laptop's hotspot, or USB networking.
- Pre-recorded video on the laptop and a USB stick.

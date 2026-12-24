# Judge challenge: try to break CabinGuard

A one-page card for the judging table. Each challenge takes under a minute on the live board.

| # | Try this | What you should see | Why it matters |
|---|---|---|---|
| 1 | Cover the camera with your hand, press **End trip** | RECHECK: "Camera view too dark or covered" | A blocked camera can never say "clear" |
| 2 | Switch off the lamp | RECHECK: low light | Darkness is not emptiness |
| 3 | Sit in any seat | URGENT, the seat turns red, buzzer and vibration | The core job |
| 3b | Leave a backpack on a seat | RECHECK: "backpack" on that seat | A bag can hide a child |
| 4 | Push the table during the scan | RECHECK: movement during scan | A moving bus is not checked |
| 5 | Unplug the Light or Thermo Modulino | RECHECK: sensor missing | Missing data is never read as zero |
| 6 | Unplug the camera | FAULT, trip stays locked | No eyes, no answer |
| 7 | Stop the app in App Lab mid-check | The MCU turns magenta by itself | Fail-safe without Linux |
| 8 | Press **Close trip** after a clear result | Refused: a human must confirm first | No auto-close |
| 9 | Enter a wrong PIN 5 times | Locked out for 60 s | No brute force |
| 10 | Ignore an URGENT alarm for 60 s | Alarm escalates, event logged for the school | Nobody can sleep through it |
| 11 | Ask us to edit the log | `scripts/verify_log_chain.py --tamper-demo` shows the exact broken event | Evidence you can trust |
| 12 | Unplug the internet | Everything keeps working; only "sync" waits | True edge AI |

If any of these does not behave as written, we want to know: that is how the system gets safer.

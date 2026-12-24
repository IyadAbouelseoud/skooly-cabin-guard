# Board setup: Arduino UNO Q

What each step should show is in **bold**. If you do not see it, stop there and fix that step first.

## 1. Pack the apps (on any computer)

```bash
python scripts/make_app_zips.py      # makes dist/1-parts-test.zip and dist/2-cabinguard.zip
```

## 2. Connect and update the board

1. Connect the UNO Q to the laptop with USB-C, without the hub. Wait about a minute.
2. Open Arduino App Lab, choose the board, join it to Wi-Fi and accept the updates it offers.
3. Run the ready-made **Blink** example. **The light blinks.**

## 3. Plug in the Modulinos and run `1-parts-test`

1. Switch the board off. Chain the seven Modulinos with their small cables, in any order.
2. Switch on. In App Lab: My Apps → import `1-parts-test.zip` → Run.
3. Open the Python console. **Seven lines say OK, the lights go red, green, blue, and sensor numbers appear.**

A part that says MISSING has a loose cable. Push it in; it is tried again every three seconds.

## 4. Add the camera and run `2-cabinguard`

1. Switch off. Connect the hub to the board, then the power supply and the USB camera to the hub.
2. In App Lab, pick the board from the network list (laptop and board on the same Wi-Fi).
3. Import `2-cabinguard.zip` → Run. The first start is slow because the AI has to load.
4. On the laptop or a phone, open `http://<board address>:8080/setup.html`. **All nine parts say OK.**
5. Drag one box onto each seat, type the PIN (`confirm_pin` in `config/policy.json`) and save.
6. Open `http://<board address>:8080` and press **End trip**.

Turn on "Run at startup" in App Lab when it works, so a power cut is not a problem.
**Never connect the smoke sensor.** Its voltage has not been checked.

## 5. Five checks before showing anyone

| Do this | You should see |
|---|---|
| Empty seats, press End trip | LOOKS EMPTY |
| Someone sits down | URGENT, red lights, beeps |
| Put a backpack on a seat | NOT SURE, "backpack" on that seat |
| Cover the camera | NOT SURE, too dark or covered |
| Press Stop in App Lab during a trip | Purple lights within about 3 seconds |

## Tuning

Every number is in `config/policy.json`. The useful ones: `person_score_high` (lower it if people are missed),
`item_score_min` (raise it if bags are seen where there are none), `movement_threshold_g`, `frame_luma_min`,
`frame_max_age_ms` (raise it only if the setup is healthy but pictures count as too old).

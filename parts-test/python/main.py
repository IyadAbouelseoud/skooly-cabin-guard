"""Run this app first. It lists every Modulino, tests the outputs and prints the sensors.

Open the Python tab of the App Lab console to read it.
"""
import time

from arduino.app_utils import App, Bridge

PARTS = ("Thermo", "Distance", "Movement", "Light", "Buzzer", "Pixels", "Vibro")
last_bits = None


def loop():
    global last_bits
    try:
        Bridge.call("heartbeat", 1, timeout=2)
        bits = Bridge.call("get_parts", timeout=2)
        t, rh, light, dist, move, _flags, _age = Bridge.call("get_snapshot", timeout=2).split(",")
    except Exception as exc:  # the sketch needs two or three seconds to wake up
        print(f"Waiting for the sketch ... ({exc})", flush=True)
        time.sleep(1)
        return
    if bits != last_bits:
        print("", *[f"  {'OK     ' if bits >> i & 1 else 'MISSING'}  {p}" for i, p in enumerate(PARTS)], sep="\n")
        print("Testing now: red, green, blue, beeps and buzzes.\n", flush=True)
        Bridge.call("test_outputs", timeout=2)
        last_bits = bits
    print(f"{t} C | humidity {rh} % | light {light} | distance {dist} mm | movement {move} g", flush=True)
    time.sleep(1)


App.run(user_loop=loop)

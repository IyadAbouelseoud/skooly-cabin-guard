"""Cheap fuzzing of untrusted inputs: the MCU snapshot string and the zone map.

Rule: bad input may raise ValueError (the adapter turns that into a FAULT),
but must never crash with anything else or produce a 'valid' reading from junk.
"""
import random
import string

from cabinguard.hardware.bridge import parse_snapshot


def junk(rng):
    alphabet = string.printable + "\x00\xff,,,,----...."
    return "".join(rng.choice(alphabet) for _ in range(rng.randint(0, 120)))


def test_parse_snapshot_never_crashes_unexpectedly():
    rng = random.Random(2027)
    for _ in range(5000):
        text = junk(rng)
        try:
            snap = parse_snapshot(text, 1000)
        except ValueError:
            continue
        for name in ("thermo_c", "humidity", "light_rel", "distance_mm", "movement_g"):
            r = getattr(snap, name)
            assert not r.valid or isinstance(r.value, float)


def test_nan_and_inf_are_not_valid():
    for bad in ("nan", "inf", "-inf"):
        snap = parse_snapshot(f"{bad},{bad},{bad},{bad},{bad},31,10", 1000)
        assert not snap.thermo_c.valid and not snap.movement_g.valid

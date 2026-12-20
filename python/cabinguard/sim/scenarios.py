"""Named simulator scenarios. Every value here is SIMULATED, never a measurement."""
from __future__ import annotations

from dataclasses import dataclass, field, replace
from typing import Optional


@dataclass(frozen=True)
class Scenario:
    name: str
    title: str
    expected: str  # the state the scenario should end in
    people: dict[str, float] = field(default_factory=dict)  # zone id -> model score
    objects: tuple[str, ...] = ()  # non-person labels in view (bag, backpack)
    luma: float = 0.6
    light_rel: Optional[float] = 0.8
    temp_c: float = 27.0
    temp_rise_c_per_min: float = 0.0
    humidity: float = 45.0
    distance_mm: Optional[float] = 1200.0
    moving: bool = False
    moving_during_scan: bool = False
    camera_unplugged: bool = False
    camera_freezes: bool = False
    model_fault: bool = False
    missing_sensors: tuple[str, ...] = ()
    bridge_lost: bool = False
    hidden_zones: tuple[str, ...] = ()
    fps: float = 5.0
    inference_ms: float = 120.0


SCENARIOS: dict[str, Scenario] = {
    s.name: s
    for s in [
        Scenario("empty", "Empty cabin, good light", "CLEAR_CANDIDATE"),
        Scenario("empty_with_bag", "Empty seats, bag and jacket on 2A", "CLEAR_CANDIDATE", objects=("backpack", "handbag")),
        Scenario("person_3B", "Passenger left in seat 3B", "URGENT", people={"3B": 0.82}),
        Scenario("person_aisle", "Passenger on the aisle floor", "URGENT", people={"AISLE": 0.71}),
        Scenario("person_heat", "Passenger in 2A, cabin heating up", "URGENT", people={"2A": 0.77}, temp_c=36.5, temp_rise_c_per_min=1.2),
        Scenario("person_faint", "Half-hidden passenger, low model score", "RECHECK", people={"3A": 0.38}),
        Scenario("dark", "Lamp off, cabin dark", "RECHECK", luma=0.08, light_rel=0.05),
        Scenario("lens_blocked", "Camera lens covered", "RECHECK", luma=0.02, light_rel=0.8),
        Scenario("hidden_seat", "Seat 3B not visible from camera", "RECHECK", hidden_zones=("3B",)),
        Scenario("bus_moving", "Bus still moving at trip end", "RECHECK", moving=True),
        Scenario("bumped", "Table bumped during the scan", "RECHECK", moving_during_scan=True),
        Scenario("near_object", "Distance sensor sees an object near 1A", "RECHECK", distance_mm=350.0),
        Scenario("hot_empty", "Hot cabin, nobody seen", "RECHECK", temp_c=38.0, temp_rise_c_per_min=0.8),
        Scenario("light_missing", "Light Modulino unplugged", "RECHECK", missing_sensors=("light",)),
        Scenario("camera_unplugged", "Camera unplugged", "FAULT", camera_unplugged=True),
        Scenario("camera_frozen", "Camera stream frozen", "RECHECK", camera_freezes=True),
        Scenario("model_fault", "Model failed to load", "FAULT", model_fault=True),
        Scenario("bridge_lost", "Linux to MCU bridge lost", "FAULT", bridge_lost=True),
    ]
}


def get(name: str) -> Scenario:
    if name not in SCENARIOS:
        raise KeyError(f"unknown scenario {name!r}; choose from {sorted(SCENARIOS)}")
    return SCENARIOS[name]


def with_changes(scenario: Scenario, **changes) -> Scenario:
    return replace(scenario, **changes)

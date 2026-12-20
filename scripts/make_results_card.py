"""Turn a trials CSV into a one-glance results card (SVG, no dependencies).

    python scripts/make_results_card.py results/trials_board.csv results/results_card.svg

Counts only labelled trials. A person trial is a MISS if it ended in CLEAR_CANDIDATE:
that is the one outcome that must be zero. RECHECK on an empty cabin is a false alarm,
which costs the driver a walk down the aisle but never hides a child.
"""
from __future__ import annotations

import argparse
import csv
import statistics
import sys
from html import escape
from pathlib import Path


def pct(values: list[float], q: float) -> float | None:
    if not values:
        return None
    v = sorted(values)
    return v[max(0, int(round(q * len(v))) - 1)]


def summarise(rows: list[dict]) -> dict:
    person = [r for r in rows if r.get("truth") == "person"]
    empty = [r for r in rows if r.get("truth") == "empty"]
    lat = [float(r["end_trip_to_alert_ms"]) for r in person if r.get("end_trip_to_alert_ms") and r["state"] == "URGENT"]
    inf = [float(r["inference_ms_p50"]) for r in rows if r.get("inference_ms_p50")]
    return {
        "simulated": any(str(r.get("simulated")).lower() == "true" for r in rows),
        "person_trials": len(person),
        "person_urgent": sum(r["state"] == "URGENT" for r in person),
        "person_recheck": sum(r["state"] == "RECHECK" for r in person),
        "person_missed": sum(r["state"] == "CLEAR_CANDIDATE" for r in person),
        "empty_trials": len(empty),
        "empty_clear": sum(r["state"] == "CLEAR_CANDIDATE" for r in empty),
        "empty_recheck": sum(r["state"] in ("RECHECK", "FAULT") for r in empty),
        "empty_urgent": sum(r["state"] == "URGENT" for r in empty),
        "alert_p50_ms": statistics.median(lat) if lat else None,
        "alert_p95_ms": pct(lat, 0.95),
        "inference_p50_ms": statistics.median(inf) if inf else None,
        "models": sorted({r.get("model_id") or "?" for r in rows}),
        "total": len(rows),
    }


def fmt(v, unit=""):
    return "n/a" if v is None else (f"{v:.0f}{unit}" if isinstance(v, float) else f"{v}{unit}")


def svg(s: dict, title: str) -> str:
    tag = "SIMULATED: logic test, not camera accuracy" if s["simulated"] else "MEASURED on Arduino UNO Q"
    tag_col = "#b45309" if s["simulated"] else "#047857"
    miss_col = "#047857" if s["person_missed"] == 0 else "#b91c1c"
    tiles = [
        ("Person trials", f'{s["person_urgent"]}/{s["person_trials"]} URGENT', f'{s["person_recheck"]} recheck', "#1d4ed8"),
        ("Missed people", f'{s["person_missed"]}', "must be 0", miss_col),
        ("Empty trials", f'{s["empty_clear"]}/{s["empty_trials"]} clear', f'{s["empty_recheck"]} recheck, {s["empty_urgent"]} false urgent', "#0f766e"),
        ("End trip to alert", fmt(s["alert_p50_ms"], " ms"), f'p95 {fmt(s["alert_p95_ms"], " ms")}', "#7c3aed"),
    ]
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="960" height="300" viewBox="0 0 960 300" font-family="Inter,Segoe UI,Arial,sans-serif">',
             '<rect width="960" height="300" rx="18" fill="#0b1220"/>',
             f'<text x="32" y="50" fill="#fff" font-size="26" font-weight="700">{escape(title)}</text>',
             f'<rect x="32" y="66" width="{14 + 7.4 * len(tag):.0f}" height="26" rx="13" fill="{tag_col}"/>',
             f'<text x="46" y="84" fill="#fff" font-size="14" font-weight="600">{escape(tag)}</text>']
    for i, (label, big, small, col) in enumerate(tiles):
        x = 32 + i * 228
        parts += [f'<rect x="{x}" y="112" width="212" height="128" rx="14" fill="#111a2e" stroke="{col}" stroke-width="2"/>',
                  f'<text x="{x + 16}" y="140" fill="#9fb0cc" font-size="14">{escape(label)}</text>',
                  f'<text x="{x + 16}" y="188" fill="#fff" font-size="30" font-weight="700">{escape(big)}</text>',
                  f'<text x="{x + 16}" y="220" fill="#9fb0cc" font-size="13">{escape(small)}</text>']
    foot = f'{s["total"]} checks · model(s): {", ".join(s["models"])[:70]} · inference p50 {fmt(s["inference_p50_ms"], " ms")}'
    parts += [f'<text x="32" y="276" fill="#6b7a99" font-size="13">{escape(foot)}</text>', "</svg>"]
    return "\n".join(parts)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("csv", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--title", default="Skooly CabinGuard: trip-end trials")
    args = ap.parse_args()
    with args.csv.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    s = summarise(rows)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(svg(s, args.title), encoding="utf-8")
    print({k: v for k, v in s.items() if k != "models"})
    return 0


if __name__ == "__main__":
    sys.exit(main())

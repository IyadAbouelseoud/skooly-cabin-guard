#!/usr/bin/env python3
"""The exam: how well does an AI do on pictures it has never seen?

    python training/make_pictures.py                 # once
    python training/compare.py                       # the ready AI (YoloX Nano)
    python training/compare.py --answers ours.json   # our own AI (made by training/edge_impulse.py)

Rule, fixed before our own AI was trained: ours replaces the ready AI only if it
  1. finds at least as many people in the normal pictures,
  2. gives no more false alarms on pictures without people, and
  3. finds more of the half-hidden people.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "python"))
sys.path.insert(0, str(HERE.parent))

BAGS = {"bag", "backpack", "handbag", "suitcase"}
NORMAL = ("lying", "sitting", "in_a_seat", "with_a_bag")
EMPTY = ("empty_seats", "covered_seats", "only_bags")


def ready_ai(folder: Path, names: list[str]) -> dict:
    """Answers of the ready AI: {picture: [[label, score], ...]}."""
    import cv2
    from cabinguard.vision.laptop import LaptopDetector

    from rehearsal.run import get_model
    ai = LaptopDetector(str(get_model()), 0, 0.05)
    ai._open_model()
    return {n: [[d.label, round(d.score, 3)] for d in ai._infer(cv2.imread(str(folder / f"{n}.jpg")))] for n in names}


def marks(answers: dict, kinds: dict, person_min: float, bag_min: float) -> dict:
    def seen(name: str, labels: set, least: float) -> bool:
        return any(label in labels and score >= least for label, score in answers[name])

    def count(groups, labels, least):
        names = [n for g in groups for n in kinds.get(g, [])]
        return sum(seen(n, labels, least) for n in names), len(names)

    return {
        "people found, normal pictures": count(NORMAL, {"person"}, person_min),
        "  of these, people lying down": count(("lying",), {"person"}, person_min),
        "people found, half hidden": count(("half_hidden",), {"person"}, person_min),
        "people found, picture on its side": count(("on_its_side",), {"person"}, person_min),
        "false alarms, no person there": count(EMPTY, {"person"}, person_min),
        "bags found": count(("only_bags",), BAGS, bag_min),
        "bags seen on empty seats": count(("empty_seats", "covered_seats"), BAGS, bag_min),
    }


def ours_wins(ready: dict, ours: dict) -> bool:
    normal, hidden, false = ("people found, normal pictures", "people found, half hidden",
                             "false alarms, no person there")
    return (ours[normal][0] >= ready[normal][0] and ours[false][0] <= ready[false][0]
            and ours[hidden][0] > ready[hidden][0])


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pictures", type=Path, default=HERE / "out")
    ap.add_argument("--answers", type=Path, help="answers of our own AI")
    args = ap.parse_args()
    policy = json.loads((HERE.parent / "config" / "policy.json").read_text(encoding="utf-8"))
    least = policy["person_score_uncertain"], policy["item_score_min"]  # below this the app sees nothing
    kinds = json.loads((args.pictures / "kinds.json").read_text(encoding="utf-8"))["testing"]
    names = [n for group in kinds.values() for n in group]
    saved = args.pictures / "ready_ai.json"
    if not saved.exists():
        saved.write_text(json.dumps(ready_ai(args.pictures / "testing", names)), encoding="utf-8")
    ready = marks(json.loads(saved.read_text(encoding="utf-8")), kinds, *least)
    own = {**policy, **policy["own_ai"]}
    ours = marks(json.loads(args.answers.read_text(encoding="utf-8")), kinds, own["person_score_uncertain"],
                 own["item_score_min"]) if args.answers else None
    print(f"{'':36}{'ready AI':>16}{'our AI' if ours else '':>16}")
    for line, (hit, total) in ready.items():
        mine = f"{ours[line][0]} of {total}" if ours else ""
        print(f"{line:36}{f'{hit} of {total}':>16}{mine:>16}")
    if ours:
        print("\nOurs wins." if ours_wins(ready, ours) else "\nThe ready AI stays.")


if __name__ == "__main__":
    main()

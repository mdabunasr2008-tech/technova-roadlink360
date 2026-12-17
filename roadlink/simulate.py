"""Hardware-free simulation of one roadside unit.

Generates synthetic vehicles and pedestrians approaching the crossing, runs the same
pipeline used on the real unit, and writes events to a database. The traffic mix and
speeds are ASSUMPTIONS for demonstration; they are not measured Indian road data.

    python -m roadlink.simulate --vehicles 200 --seed 7 --db data/demo.db
"""
import argparse
import os
import random
from typing import Dict, List

from .config import Config, load_config
from .events import EventStore
from .pipeline import Pipeline
from .risk import Level, Observation
from .warning import RecordingOutput

# (class, share of traffic, mean speed km/h, std dev) - illustrative assumptions only.
TRAFFIC_MIX = [
    ("motorcycle", 0.40, 38.0, 10.0),
    ("car", 0.30, 42.0, 11.0),
    ("tractor", 0.10, 22.0, 6.0),
    ("truck", 0.10, 32.0, 8.0),
    ("bus", 0.10, 35.0, 8.0),
]
TICK_S = 0.25
START_DISTANCE_M = 80.0


def _pick_class(rng: random.Random):
    r, acc = rng.random(), 0.0
    for entry in TRAFFIC_MIX:
        acc += entry[1]
        if r <= acc:
            return entry
    return TRAFFIC_MIX[-1]


def run(cfg: Config, vehicles: int, seed: int, ped_probability: float = 0.3,
        store: EventStore = None) -> Dict:
    rng = random.Random(seed)
    own_store = store is None
    store = store or EventStore(cfg.db_path)
    output = RecordingOutput()
    pipe = Pipeline(cfg, store, output)

    clock = 1_700_000_000.0  # fixed start so runs with the same seed are identical
    peak: List[Level] = []
    for _ in range(vehicles):
        cls, _, mean, sd = _pick_class(rng)
        speed = max(8.0, rng.gauss(mean, sd))
        ped_present = rng.random() < ped_probability
        distance = START_DISTANCE_M
        worst = Level.NONE
        while distance > 0:
            obs = Observation(ts=clock, speed_kmh=speed, approaching=True,
                              distance_m=distance, pedestrian_in_zone=ped_present,
                              vehicle_class=cls)
            worst = max(worst, pipe.process(obs).level)
            distance -= (speed / 3.6) * TICK_S
            clock += TICK_S
        peak.append(worst)
        # Quiet gap: lets the warning hold time expire and clears the output.
        for _ in range(int(cfg.hold_s / TICK_S) + 1):
            pipe.process(Observation(ts=clock, speed_kmh=0.0, approaching=False))
            clock += TICK_S
        clock += rng.uniform(15, 60)

    summary = {
        "vehicles": vehicles,
        "events_by_type": store.counts_by_type(),
        "vehicles_with_speeding_advisory_or_higher": sum(1 for p in peak if p >= Level.ADVISORY),
        "vehicles_with_pedestrian_warning": sum(1 for p in peak if p >= Level.WARNING),
        "vehicles_with_critical_warning": sum(1 for p in peak if p == Level.CRITICAL),
        "warning_display_activations": sum(1 for c in output.calls if c[0] == "show"),
    }
    if own_store:
        store.close()
    return summary


def main() -> None:
    ap = argparse.ArgumentParser(description="RoadLink 360 simulation")
    ap.add_argument("--vehicles", type=int, default=200)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--pedestrian-probability", type=float, default=0.3)
    ap.add_argument("--config", default=None)
    ap.add_argument("--db", default="data/demo.db")
    ap.add_argument("--csv", default=None, help="also export events to this CSV file")
    args = ap.parse_args()

    cfg = load_config(args.config)
    cfg.db_path = args.db
    os.makedirs(os.path.dirname(args.db) or ".", exist_ok=True)
    if os.path.exists(args.db):
        os.remove(args.db)  # fresh demo database each run
    store = EventStore(args.db)
    summary = run(cfg, args.vehicles, args.seed, args.pedestrian_probability, store)
    if args.csv:
        store.export_csv(args.csv)
    store.close()

    print("RoadLink 360 simulation (synthetic traffic, seed=%d)" % args.seed)
    print("  vehicles simulated                    : %d" % summary["vehicles"])
    print("  vehicles with advisory or higher      : %d" % summary["vehicles_with_speeding_advisory_or_higher"])
    print("  vehicles with pedestrian warning      : %d" % summary["vehicles_with_pedestrian_warning"])
    print("  vehicles with critical warning        : %d" % summary["vehicles_with_critical_warning"])
    print("  LED warning activations               : %d" % summary["warning_display_activations"])
    print("  logged events by type                 : %s" % summary["events_by_type"])
    print("  database                              : %s" % args.db)


if __name__ == "__main__":
    main()

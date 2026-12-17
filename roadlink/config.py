"""Configuration for one RoadLink 360 roadside unit.

All numeric thresholds are PROTOTYPE DEFAULTS. They are not approved standards.
Calibrate them from field measurements and the road authority's requirements.
"""
import json
from dataclasses import dataclass, field, fields
from typing import List, Optional


@dataclass
class Config:
    unit_id: str = "RL360-JGL-DEMO-01"
    # Demo coordinates (approximate Jagtial town). Replace with surveyed site coordinates.
    latitude: float = 18.7946
    longitude: float = 78.9120

    # Speed threshold for the zone. Must come from the road authority, not from us.
    speed_limit_kmh: float = 40.0
    # Speeding advisories are only shown when the vehicle is within this range.
    advisory_range_m: float = 80.0
    # Used when the sensor gives speed only (no range): the fixed trigger-line distance
    # from the radar measurement point to the crossing.
    assumed_distance_m: float = 40.0
    # Ignore targets slower than this (m/s): noise or stationary objects.
    min_speed_ms: float = 0.8

    # Stopping-distance model: d = v * t_reaction + v^2 / (2 * a)
    reaction_time_s: float = 1.5
    deceleration_ms2: float = 3.4
    stopping_margin: float = 1.2
    # Time-to-crossing thresholds for a pedestrian-in-zone conflict.
    warn_eta_s: float = 5.0
    critical_eta_s: float = 2.0

    # A shown warning stays on at least this long, to avoid flicker.
    hold_s: float = 3.0
    # Do not log the same event type again inside this window.
    event_cooldown_s: float = 6.0

    # Pedestrian crossing zone as a polygon in normalised image coordinates (x, y in 0..1).
    crossing_zone: List[List[float]] = field(
        default_factory=lambda: [[0.30, 0.55], [0.70, 0.55], [0.78, 0.95], [0.22, 0.95]]
    )

    db_path: str = "data/roadlink_events.db"
    # Cloud mode: URL of the ingest endpoint. Empty = stay fully local.
    sync_url: str = ""
    sync_interval_s: float = 30.0


def load_config(path: Optional[str] = None) -> Config:
    """Load a JSON config file. Unknown keys are rejected so typos are caught early."""
    if path is None:
        return Config()
    with open(path, "r", encoding="utf-8") as fh:
        data = json.load(fh)
    known = {f.name for f in fields(Config)}
    unknown = sorted(set(data) - known)
    if unknown:
        raise ValueError("Unknown config keys: " + ", ".join(unknown))
    return Config(**data)

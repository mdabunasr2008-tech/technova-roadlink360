"""Risk assessment: should the roadside unit warn, and how urgently?

The calculation is deliberately simple and explainable:
    ETA = distance / speed
    stopping distance = v * t_reaction + v^2 / (2 * a)
A pedestrian in the crossing zone plus a vehicle that cannot comfortably stop before
the crossing raises a warning. A speeding vehicle alone raises an advisory.

This is a supplementary warning aid. It never controls traffic signals.
"""
from dataclasses import dataclass
from enum import IntEnum
from typing import Optional

from .config import Config

KMH_PER_MS = 3.6


class Level(IntEnum):
    NONE = 0
    ADVISORY = 1
    WARNING = 2
    CRITICAL = 3


@dataclass(frozen=True)
class Observation:
    ts: float                          # seconds (wall clock or simulated clock)
    speed_kmh: float                   # measured vehicle speed
    approaching: bool = True           # True if moving toward the crossing
    distance_m: Optional[float] = None  # range to crossing; None = use config trigger distance
    pedestrian_in_zone: bool = False
    vehicle_class: str = "unknown"


@dataclass(frozen=True)
class Assessment:
    level: Level
    code: str                          # NONE, SPEEDING, PED_WARNING, PED_CRITICAL
    text: str                          # message for the LED display
    speeding: bool
    eta_s: Optional[float]
    stopping_distance_m: Optional[float]


NO_RISK = Assessment(Level.NONE, "NONE", "", False, None, None)


def stopping_distance_m(speed_ms: float, reaction_time_s: float, deceleration_ms2: float) -> float:
    if deceleration_ms2 <= 0:
        raise ValueError("deceleration must be positive")
    return speed_ms * reaction_time_s + speed_ms ** 2 / (2.0 * deceleration_ms2)


def evaluate(obs: Observation, cfg: Config) -> Assessment:
    speed_ms = obs.speed_kmh / KMH_PER_MS
    if not obs.approaching or speed_ms < cfg.min_speed_ms:
        return NO_RISK

    distance = obs.distance_m if obs.distance_m is not None else cfg.assumed_distance_m
    distance = max(distance, 0.0)
    eta = distance / speed_ms
    need = stopping_distance_m(speed_ms, cfg.reaction_time_s, cfg.deceleration_ms2) * cfg.stopping_margin
    speeding = obs.speed_kmh > cfg.speed_limit_kmh

    if obs.pedestrian_in_zone:
        if distance <= need or eta <= cfg.critical_eta_s:
            return Assessment(Level.CRITICAL, "PED_CRITICAL", "SLOW - PEDESTRIAN CROSSING",
                              speeding, eta, need)
        if eta <= cfg.warn_eta_s:
            return Assessment(Level.WARNING, "PED_WARNING", "PEDESTRIAN AHEAD",
                              speeding, eta, need)

    if speeding and distance <= cfg.advisory_range_m:
        return Assessment(Level.ADVISORY, "SPEEDING", "SLOW DOWN", True, eta, need)

    return Assessment(Level.NONE, "NONE", "", speeding, eta, need)

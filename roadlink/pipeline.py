"""Ties risk assessment, warning output and event logging together."""
from typing import Dict, Optional

from .config import Config
from .events import EventStore
from .risk import Assessment, Level, Observation, evaluate
from .warning import WarningOutput


class Pipeline:
    def __init__(self, cfg: Config, store: EventStore, output: WarningOutput):
        self.cfg = cfg
        self.store = store
        self.output = output
        self._shown: Optional[Assessment] = None
        self._hold_until = 0.0
        self._last_logged: Dict[str, float] = {}

    def process(self, obs: Observation) -> Assessment:
        a = evaluate(obs, self.cfg)
        self._update_output(a, obs.ts)
        self._log(a, obs)
        return a

    def _update_output(self, a: Assessment, ts: float) -> None:
        if a.level > Level.NONE:
            # Do not downgrade a stronger warning that is still inside its hold time.
            if self._shown and a.level < self._shown.level and ts < self._hold_until:
                return
            if self._shown is None or a.code != self._shown.code:
                self.output.show(a)
            self._shown = a
            self._hold_until = ts + self.cfg.hold_s
        elif self._shown is not None and ts >= self._hold_until:
            self._shown = None
            self.output.clear()

    def _log(self, a: Assessment, obs: Observation) -> None:
        if a.level == Level.NONE:
            return
        last = self._last_logged.get(a.code)
        if last is not None and obs.ts - last < self.cfg.event_cooldown_s:
            return
        self._last_logged[a.code] = obs.ts
        self.store.add({
            "ts": obs.ts,
            "unit_id": self.cfg.unit_id,
            "event_type": a.code,
            "level": int(a.level),
            "vehicle_class": obs.vehicle_class,
            "speed_kmh": round(obs.speed_kmh, 1),
            "distance_m": None if obs.distance_m is None else round(obs.distance_m, 1),
            "eta_s": None if a.eta_s is None else round(a.eta_s, 2),
            "pedestrian": obs.pedestrian_in_zone,
            "warning_text": a.text,
            "latitude": self.cfg.latitude,
            "longitude": self.cfg.longitude,
        })

"""Speed-radar input.

Radar modules use vendor-specific serial protocols. Write the parser for your module
from its datasheet and pass it to SerialRadar. The default parser reads a simple text
line so the rest of the pipeline can be tested on a bench:

    "<speed_kmh>,<A|R>[,<distance_m>]"      e.g.  "42.5,A"  or  "36,A,40"
A = approaching, R = receding.
"""
import time
from dataclasses import dataclass
from typing import Callable, Optional


@dataclass(frozen=True)
class SpeedSample:
    speed_kmh: float
    approaching: bool
    distance_m: Optional[float] = None
    ts: float = 0.0


def parse_line(line: str) -> Optional[SpeedSample]:
    """Parse the bench text format. Returns None for anything malformed."""
    parts = [p.strip() for p in line.strip().split(",")]
    if len(parts) < 2 or parts[1] not in ("A", "R"):
        return None
    try:
        speed = float(parts[0])
        distance = float(parts[2]) if len(parts) > 2 and parts[2] else None
    except ValueError:
        return None
    if speed < 0 or speed > 300:
        return None
    return SpeedSample(speed, parts[1] == "A", distance, time.time())


class SerialRadar:
    def __init__(self, port: str, baud: int = 9600,
                 parser: Callable[[str], Optional[SpeedSample]] = parse_line):
        try:
            import serial  # pyserial
        except ImportError as exc:
            raise RuntimeError("Install pyserial: pip install pyserial") from exc
        self._ser = serial.Serial(port, baud, timeout=0.1)
        self._parser = parser

    def read(self) -> Optional[SpeedSample]:
        """Return the latest valid sample, or None if nothing arrived."""
        latest = None
        while True:
            raw = self._ser.readline()
            if not raw:
                return latest
            sample = self._parser(raw.decode("ascii", errors="ignore"))
            if sample is not None:
                latest = sample

"""Warning outputs. The pipeline talks to these; hardware details stay here."""
import time
from typing import List, Tuple

from .risk import Assessment


class WarningOutput:
    def show(self, assessment: Assessment) -> None: ...
    def clear(self) -> None: ...
    def heartbeat(self) -> None: ...


class ConsoleOutput(WarningOutput):
    def show(self, assessment: Assessment) -> None:
        print("[WARNING] %s: %s" % (assessment.level.name, assessment.text))

    def clear(self) -> None:
        print("[WARNING] cleared")


class RecordingOutput(WarningOutput):
    """Keeps calls in memory. Used by tests and the simulator."""

    def __init__(self) -> None:
        self.calls: List[Tuple[str, str]] = []

    def show(self, assessment: Assessment) -> None:
        self.calls.append(("show", assessment.code))

    def clear(self) -> None:
        self.calls.append(("clear", ""))


class SerialOutput(WarningOutput):
    """Sends warning state to the ESP32 warning unit over USB serial.

    Protocol (one ASCII line each):  W,<level 0-3>,<CODE>   and   H (heartbeat).
    The current state is re-sent on every heartbeat so the ESP32 can expire stale warnings.
    """

    def __init__(self, port: str, baud: int = 115200):
        try:
            import serial
        except ImportError as exc:
            raise RuntimeError("Install pyserial: pip install pyserial") from exc
        self._ser = serial.Serial(port, baud, timeout=0)
        self._state = "W,0,NONE\n"
        self._last_beat = 0.0

    def _send(self, line: str) -> None:
        self._ser.write(line.encode("ascii"))

    def show(self, assessment: Assessment) -> None:
        self._state = "W,%d,%s\n" % (int(assessment.level), assessment.code)
        self._send(self._state)

    def clear(self) -> None:
        self._state = "W,0,NONE\n"
        self._send(self._state)

    def heartbeat(self) -> None:
        now = time.time()
        if now - self._last_beat >= 1.0:
            self._last_beat = now
            self._send("H\n")
            if not self._state.startswith("W,0"):
                self._send(self._state)

"""Local event storage (SQLite). Works with no internet: this is the offline-first core."""
import csv
import sqlite3
from typing import Dict, List, Optional

COLUMNS = ["id", "ts", "unit_id", "event_type", "level", "vehicle_class", "speed_kmh",
           "distance_m", "eta_s", "pedestrian", "warning_text", "latitude", "longitude",
           "synced", "source_id"]

SCHEMA = """
CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts REAL NOT NULL,
    unit_id TEXT NOT NULL,
    event_type TEXT NOT NULL,
    level INTEGER NOT NULL,
    vehicle_class TEXT,
    speed_kmh REAL,
    distance_m REAL,
    eta_s REAL,
    pedestrian INTEGER NOT NULL DEFAULT 0,
    warning_text TEXT,
    latitude REAL,
    longitude REAL,
    synced INTEGER NOT NULL DEFAULT 0,
    source_id INTEGER,
    UNIQUE(unit_id, source_id)
);
CREATE INDEX IF NOT EXISTS idx_events_ts ON events(ts);
"""

_INSERT_FIELDS = ["ts", "unit_id", "event_type", "level", "vehicle_class", "speed_kmh",
                  "distance_m", "eta_s", "pedestrian", "warning_text", "latitude", "longitude"]


class EventStore:
    def __init__(self, path: str = ":memory:"):
        self.path = path
        self.conn = sqlite3.connect(path)
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(SCHEMA)
        self.conn.commit()

    def add(self, event: Dict, source_id: Optional[int] = None) -> Optional[int]:
        """Insert an event. Returns the new row id, or None if it was a duplicate."""
        values = [event.get(k) for k in _INSERT_FIELDS]
        values[_INSERT_FIELDS.index("pedestrian")] = int(bool(event.get("pedestrian", 0)))
        cur = self.conn.execute(
            "INSERT OR IGNORE INTO events (%s, source_id) VALUES (%s)"
            % (", ".join(_INSERT_FIELDS), ", ".join("?" * (len(_INSERT_FIELDS) + 1))),
            values + [source_id],
        )
        self.conn.commit()
        return cur.lastrowid if cur.rowcount else None

    def unsynced(self, limit: int = 100) -> List[Dict]:
        rows = self.conn.execute(
            "SELECT * FROM events WHERE synced = 0 ORDER BY id LIMIT ?", (limit,)).fetchall()
        return [dict(r) for r in rows]

    def mark_synced(self, ids: List[int]) -> None:
        if not ids:
            return
        self.conn.executemany("UPDATE events SET synced = 1 WHERE id = ?", [(i,) for i in ids])
        self.conn.commit()

    def all(self) -> List[Dict]:
        return [dict(r) for r in self.conn.execute("SELECT * FROM events ORDER BY ts, id")]

    def counts_by_type(self) -> Dict[str, int]:
        rows = self.conn.execute("SELECT event_type, COUNT(*) c FROM events GROUP BY event_type")
        return {r["event_type"]: r["c"] for r in rows}

    def export_csv(self, path: str) -> int:
        rows = self.all()
        with open(path, "w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=COLUMNS)
            writer.writeheader()
            writer.writerows(rows)
        return len(rows)

    def close(self) -> None:
        self.conn.close()

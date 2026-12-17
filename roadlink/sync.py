"""Cloud mode: push unsynced events to the central dashboard when a connection exists.

Local warnings never depend on this. If the network is down the events simply stay in the
local database (synced = 0) and are sent on a later attempt.
"""
import json
import time
import urllib.error
import urllib.request

from .events import EventStore


def sync_once(store: EventStore, url: str, timeout: float = 5.0, batch: int = 100) -> int:
    """Try to send one batch. Returns how many events were accepted; 0 on any failure."""
    rows = store.unsynced(batch)
    if not rows:
        return 0
    body = json.dumps({"events": rows}).encode("utf-8")
    req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            if resp.status != 200:
                return 0
            json.loads(resp.read().decode("utf-8"))
    except (urllib.error.URLError, OSError, ValueError):
        return 0
    store.mark_synced([r["id"] for r in rows])
    return len(rows)


def sync_loop(store: EventStore, url: str, interval_s: float) -> None:  # pragma: no cover
    while True:
        sync_once(store, url)
        time.sleep(interval_s)

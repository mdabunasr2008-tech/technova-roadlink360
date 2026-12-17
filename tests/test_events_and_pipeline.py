import json
import os
import tempfile
import threading
import unittest
import urllib.request

from roadlink.config import Config, load_config
from roadlink.events import EventStore
from roadlink.ingest import make_server
from roadlink.pipeline import Pipeline
from roadlink.radar import parse_line
from roadlink.risk import Observation
from roadlink.sync import sync_once
from roadlink.warning import RecordingOutput


def make_pipeline():
    cfg = Config()
    store = EventStore(":memory:")
    out = RecordingOutput()
    return cfg, store, out, Pipeline(cfg, store, out)


def obs(ts, speed=36.0, dist=30.0, ped=True, approaching=True):
    return Observation(ts, speed, approaching, dist, ped, "motorcycle")


class PipelineTests(unittest.TestCase):
    def test_warning_shown_and_event_logged(self):
        cfg, store, out, p = make_pipeline()
        p.process(obs(0.0))
        self.assertEqual(out.calls, [("show", "PED_CRITICAL")])
        rows = store.all()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["event_type"], "PED_CRITICAL")
        self.assertEqual(rows[0]["vehicle_class"], "motorcycle")

    def test_cooldown_prevents_duplicate_events(self):
        cfg, store, out, p = make_pipeline()
        p.process(obs(0.0))
        p.process(obs(1.0))
        p.process(obs(cfg.event_cooldown_s + 1.0))
        self.assertEqual(len(store.all()), 2)

    def test_warning_holds_then_clears(self):
        cfg, store, out, p = make_pipeline()
        p.process(obs(0.0))
        p.process(obs(1.0, speed=0.0, approaching=False))
        self.assertEqual(out.calls[-1][0], "show")          # still inside hold time
        p.process(obs(cfg.hold_s + 0.5, speed=0.0, approaching=False))
        self.assertEqual(out.calls[-1], ("clear", ""))

    def test_stronger_warning_not_downgraded_during_hold(self):
        cfg, store, out, p = make_pipeline()
        p.process(obs(0.0))                                  # critical
        p.process(obs(0.5, speed=55.0, dist=70.0, ped=False))  # only an advisory
        self.assertEqual([c for c in out.calls if c[0] == "show"], [("show", "PED_CRITICAL")])

    def test_no_event_without_risk(self):
        cfg, store, out, p = make_pipeline()
        p.process(obs(0.0, speed=20.0, dist=60.0, ped=False))
        self.assertEqual(store.all(), [])
        self.assertEqual(out.calls, [])


class StoreTests(unittest.TestCase):
    def test_duplicate_source_id_is_ignored(self):
        store = EventStore(":memory:")
        ev = {"ts": 1.0, "unit_id": "U1", "event_type": "SPEEDING", "level": 1}
        self.assertIsNotNone(store.add(ev, source_id=5))
        self.assertIsNone(store.add(ev, source_id=5))
        self.assertEqual(len(store.all()), 1)

    def test_unsynced_and_mark_synced(self):
        store = EventStore(":memory:")
        store.add({"ts": 1.0, "unit_id": "U1", "event_type": "SPEEDING", "level": 1})
        rows = store.unsynced()
        self.assertEqual(len(rows), 1)
        store.mark_synced([rows[0]["id"]])
        self.assertEqual(store.unsynced(), [])

    def test_export_csv(self):
        store = EventStore(":memory:")
        store.add({"ts": 1.0, "unit_id": "U1", "event_type": "SPEEDING", "level": 1})
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "e.csv")
            self.assertEqual(store.export_csv(path), 1)
            with open(path) as fh:
                self.assertIn("event_type", fh.readline())


class SyncTests(unittest.TestCase):
    def test_offline_then_online(self):
        with tempfile.TemporaryDirectory() as d:
            local = EventStore(":memory:")
            local.add({"ts": 1.0, "unit_id": "U1", "event_type": "PED_WARNING", "level": 2})
            # Offline: nothing is listening, so sync fails safely and keeps the event queued.
            self.assertEqual(sync_once(local, "http://127.0.0.1:9/ingest", timeout=0.5), 0)
            self.assertEqual(len(local.unsynced()), 1)
            # Online: a local ingest server accepts it.
            central = os.path.join(d, "central.db")
            server = make_server(central, "127.0.0.1", 0)
            port = server.server_address[1]
            t = threading.Thread(target=server.serve_forever, daemon=True)
            t.start()
            try:
                url = "http://127.0.0.1:%d/ingest" % port
                self.assertEqual(sync_once(local, url), 1)
                self.assertEqual(local.unsynced(), [])
                self.assertEqual(len(EventStore(central).all()), 1)
                # Re-delivery of the same event is ignored by the central store.
                req = urllib.request.Request(
                    url, data=json.dumps({"events": [dict(id=1, ts=1.0, unit_id="U1",
                                                         event_type="PED_WARNING", level=2)]}).encode(),
                    headers={"Content-Type": "application/json"})
                with urllib.request.urlopen(req) as resp:
                    self.assertEqual(json.loads(resp.read())["accepted"], 0)
            finally:
                server.shutdown()
                server.server_close()


class RadarAndConfigTests(unittest.TestCase):
    def test_parse_line(self):
        s = parse_line("42.5,A\n")
        self.assertEqual((s.speed_kmh, s.approaching, s.distance_m), (42.5, True, None))
        s = parse_line("36,R,40")
        self.assertEqual((s.approaching, s.distance_m), (False, 40.0))

    def test_parse_line_rejects_garbage(self):
        for bad in ["", "abc", "10,X", "-5,A", "999,A", "x,A"]:
            self.assertIsNone(parse_line(bad), bad)

    def test_shipped_config_loads(self):
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        cfg = load_config(os.path.join(root, "config", "roadlink.json"))
        self.assertEqual(cfg.unit_id, "RL360-JGL-DEMO-01")

    def test_unknown_config_key_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "c.json")
            with open(path, "w") as fh:
                json.dump({"speed_limt_kmh": 30}, fh)
            with self.assertRaises(ValueError):
                load_config(path)


class SimulationTests(unittest.TestCase):
    def test_simulation_is_repeatable_and_produces_events(self):
        from roadlink import simulate
        results = []
        for _ in range(2):
            cfg = Config()
            store = EventStore(":memory:")
            results.append(simulate.run(cfg, 40, 3, store=store))
            store.close()
        self.assertEqual(results[0], results[1])
        self.assertGreater(sum(results[0]["events_by_type"].values()), 0)


if __name__ == "__main__":
    unittest.main()

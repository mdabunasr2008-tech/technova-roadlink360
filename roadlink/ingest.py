"""Minimal central ingest server (standard library only) for the dashboard database.

    python -m roadlink.ingest --db data/central.db --port 8080

Units POST {"events": [...]} to /ingest. Duplicate deliveries are ignored, so retries are safe.
This is a prototype: no authentication or TLS. Put it behind HTTPS and add authentication
before any real deployment.
"""
import argparse
import json
from http.server import BaseHTTPRequestHandler, HTTPServer

from .events import EventStore

_DROP = {"id", "synced", "source_id"}


def make_server(db_path: str, host: str = "127.0.0.1", port: int = 8080) -> HTTPServer:
    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            if self.path != "/ingest":
                self.send_error(404)
                return
            try:
                length = int(self.headers.get("Content-Length", "0"))
                payload = json.loads(self.rfile.read(length).decode("utf-8"))
                events = payload["events"]
            except (ValueError, KeyError):
                self.send_error(400, "bad payload")
                return
            store = EventStore(db_path)
            accepted = 0
            try:
                for row in events:
                    clean = {k: v for k, v in row.items() if k not in _DROP}
                    if store.add(clean, source_id=row.get("id")) is not None:
                        accepted += 1
            finally:
                store.close()
            body = json.dumps({"accepted": accepted}).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, fmt, *args):  # keep the console quiet
            pass

    return HTTPServer((host, port), Handler)


def main() -> None:  # pragma: no cover
    ap = argparse.ArgumentParser(description="RoadLink 360 central ingest server")
    ap.add_argument("--db", default="data/central.db")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8080)
    args = ap.parse_args()
    server = make_server(args.db, args.host, args.port)
    print("Listening on http://%s:%d/ingest" % (args.host, args.port))
    server.serve_forever()


if __name__ == "__main__":  # pragma: no cover
    main()

"""Entry point for a roadside unit.

Simulation (no hardware):   python -m roadlink.main --simulate
Live unit (Raspberry Pi):   python -m roadlink.main --camera 0 --radar-port /dev/ttyUSB1 \
                                --esp32-port /dev/ttyUSB0 --config config/roadlink.json

The live path needs the camera, radar and ESP32 hardware and has not been validated in the field.
"""
import argparse
import os
import time

from .config import load_config
from .events import EventStore
from .pipeline import Pipeline
from .risk import Observation
from .sync import sync_once


def run_live(args, cfg) -> None:  # pragma: no cover - needs hardware
    import cv2
    from .detector import YoloDetector, dominant_vehicle, pedestrians_in_zone
    from .radar import SerialRadar
    from .warning import ConsoleOutput, SerialOutput

    os.makedirs(os.path.dirname(cfg.db_path) or ".", exist_ok=True)
    store = EventStore(cfg.db_path)
    output = SerialOutput(args.esp32_port) if args.esp32_port else ConsoleOutput()
    radar = SerialRadar(args.radar_port, args.radar_baud)
    detector = YoloDetector(args.model)
    cap = cv2.VideoCapture(args.camera)
    pipeline = Pipeline(cfg, store, output)
    last_sync = 0.0
    try:
        while True:
            now = time.time()
            peds, vehicle = False, "unknown"
            ok, frame = cap.read()
            if ok:
                detections = detector.detect(frame)
                h, w = frame.shape[:2]
                peds = pedestrians_in_zone(detections, cfg.crossing_zone, w, h)
                vehicle = dominant_vehicle(detections) or "unknown"
            sample = radar.read()
            if sample is not None and sample.approaching:
                obs = Observation(now, sample.speed_kmh, True, sample.distance_m, peds, vehicle)
            else:
                obs = Observation(now, 0.0, False, None, peds, vehicle)
            pipeline.process(obs)
            output.heartbeat()
            if cfg.sync_url and now - last_sync >= cfg.sync_interval_s:
                last_sync = now
                sync_once(store, cfg.sync_url)
    finally:
        cap.release()
        store.close()


def main() -> None:
    ap = argparse.ArgumentParser(description="RoadLink 360 roadside unit")
    ap.add_argument("--config", default=None)
    ap.add_argument("--simulate", action="store_true", help="run the hardware-free simulation")
    ap.add_argument("--camera", type=int, default=0)
    ap.add_argument("--radar-port", default="/dev/ttyUSB1")
    ap.add_argument("--radar-baud", type=int, default=9600)
    ap.add_argument("--esp32-port", default=None)
    ap.add_argument("--model", default="yolov8n.pt")
    args = ap.parse_args()

    if args.simulate:
        from . import simulate
        import sys
        sys.argv = [sys.argv[0]] + (["--config", args.config] if args.config else [])
        simulate.main()
        return
    run_live(args, load_config(args.config))


if __name__ == "__main__":
    main()

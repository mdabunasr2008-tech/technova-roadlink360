"""Camera-based road-user detection (edge AI).

Uses Ultralytics YOLO if installed. Model weights are NOT bundled; Ultralytics downloads
a standard COCO model on first use (needs internet once), or pass your own weights file.
COCO has no 'tractor' or 'auto-rickshaw' class, so those need local fine-tuning.
"""
from dataclasses import dataclass
from typing import List, Optional, Sequence, Tuple

from .geometry import bbox_foot_point, point_in_polygon

VEHICLE_LABELS = {"motorcycle", "car", "bus", "truck", "bicycle"}


@dataclass(frozen=True)
class Detection:
    label: str
    confidence: float
    bbox: Tuple[float, float, float, float]  # x1, y1, x2, y2 in pixels


class YoloDetector:
    def __init__(self, model_path: str = "yolov8n.pt", conf: float = 0.35):
        try:
            from ultralytics import YOLO
        except ImportError as exc:
            raise RuntimeError("Install ultralytics: pip install ultralytics") from exc
        self.model = YOLO(model_path)
        self.conf = conf

    def detect(self, frame) -> List[Detection]:
        result = self.model.predict(frame, conf=self.conf, verbose=False)[0]
        detections = []
        for box in result.boxes:
            label = result.names[int(box.cls[0])]
            x1, y1, x2, y2 = [float(v) for v in box.xyxy[0]]
            detections.append(Detection(label, float(box.conf[0]), (x1, y1, x2, y2)))
        return detections


def pedestrians_in_zone(detections: Sequence[Detection], zone: Sequence[Sequence[float]],
                        frame_w: int, frame_h: int) -> bool:
    """True if any detected person's feet are inside the crossing zone."""
    for d in detections:
        if d.label != "person":
            continue
        fx, fy = bbox_foot_point(d.bbox)
        if point_in_polygon(fx / frame_w, fy / frame_h, zone):
            return True
    return False


def dominant_vehicle(detections: Sequence[Detection]) -> Optional[str]:
    """Label of the most confident vehicle detection, if any."""
    vehicles = [d for d in detections if d.label in VEHICLE_LABELS]
    return max(vehicles, key=lambda d: d.confidence).label if vehicles else None

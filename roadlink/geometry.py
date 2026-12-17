"""Small geometry helpers for the pedestrian crossing zone."""
from typing import Sequence, Tuple


def point_in_polygon(x: float, y: float, polygon: Sequence[Sequence[float]]) -> bool:
    """Ray-casting point-in-polygon test. Points exactly on an edge count as inside."""
    n = len(polygon)
    if n < 3:
        return False
    inside = False
    j = n - 1
    for i in range(n):
        xi, yi = polygon[i]
        xj, yj = polygon[j]
        # On-edge check (collinear and within the segment bounds).
        cross = (x - xi) * (yj - yi) - (y - yi) * (xj - xi)
        if abs(cross) < 1e-12 and min(xi, xj) <= x <= max(xi, xj) and min(yi, yj) <= y <= max(yi, yj):
            return True
        if (yi > y) != (yj > y):
            x_cross = (xj - xi) * (y - yi) / (yj - yi) + xi
            if x < x_cross:
                inside = not inside
        j = i
    return inside


def bbox_foot_point(bbox: Tuple[float, float, float, float]) -> Tuple[float, float]:
    """Bottom-centre of a bounding box (x1, y1, x2, y2): where a person touches the ground."""
    x1, y1, x2, y2 = bbox
    return ((x1 + x2) / 2.0, max(y1, y2))

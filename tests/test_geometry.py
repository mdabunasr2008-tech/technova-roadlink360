import unittest

from roadlink.detector import Detection, dominant_vehicle, pedestrians_in_zone
from roadlink.geometry import bbox_foot_point, point_in_polygon

SQUARE = [[0.2, 0.2], [0.8, 0.2], [0.8, 0.8], [0.2, 0.8]]


class GeometryTests(unittest.TestCase):
    def test_inside_and_outside(self):
        self.assertTrue(point_in_polygon(0.5, 0.5, SQUARE))
        self.assertFalse(point_in_polygon(0.1, 0.5, SQUARE))
        self.assertFalse(point_in_polygon(0.5, 0.9, SQUARE))

    def test_edge_counts_as_inside(self):
        self.assertTrue(point_in_polygon(0.2, 0.5, SQUARE))

    def test_degenerate_polygon(self):
        self.assertFalse(point_in_polygon(0.5, 0.5, [[0, 0], [1, 1]]))

    def test_foot_point(self):
        self.assertEqual(bbox_foot_point((10, 20, 30, 80)), (20.0, 80))

    def test_person_in_zone_uses_feet(self):
        zone = SQUARE
        inside = Detection("person", 0.9, (450, 100, 550, 500))   # feet at (500, 500) of 1000x1000
        outside = Detection("person", 0.9, (50, 100, 150, 500))
        self.assertTrue(pedestrians_in_zone([inside], zone, 1000, 1000))
        self.assertFalse(pedestrians_in_zone([outside], zone, 1000, 1000))

    def test_non_person_is_not_a_pedestrian(self):
        car = Detection("car", 0.9, (450, 100, 550, 500))
        self.assertFalse(pedestrians_in_zone([car], SQUARE, 1000, 1000))

    def test_dominant_vehicle(self):
        dets = [Detection("car", 0.5, (0, 0, 1, 1)), Detection("motorcycle", 0.8, (0, 0, 1, 1)),
                Detection("person", 0.99, (0, 0, 1, 1))]
        self.assertEqual(dominant_vehicle(dets), "motorcycle")
        self.assertIsNone(dominant_vehicle([dets[2]]))


if __name__ == "__main__":
    unittest.main()

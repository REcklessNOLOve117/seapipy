from math import sqrt

import pytest

from seapipy.geometry import (
    is_planar_polygon_3d,
    shoelace_area_2d,
    shoelace_area_3d,
    shoelace_area_vector_3d,
)


def test_shoelace_area_2d_preserves_winding_when_signed():
    counter_clockwise_square = [(0, 0), (2, 0), (2, 3), (0, 3)]

    assert shoelace_area_2d(counter_clockwise_square) == 6
    assert shoelace_area_2d(counter_clockwise_square, signed=True) == 6
    assert shoelace_area_2d(list(reversed(counter_clockwise_square)), signed=True) == -6


def test_generalized_shoelace_area_for_tilted_3d_polygon():
    tilted_square = [(0, 0, 0), (1, 0, 1), (1, 1, 2), (0, 1, 1)]

    assert shoelace_area_vector_3d(tilted_square) == pytest.approx((-1, -1, 1))
    assert shoelace_area_3d(tilted_square) == pytest.approx(sqrt(3))
    assert is_planar_polygon_3d(tilted_square)


def test_non_planar_polygon_is_rejected_by_planarity_check():
    warped_square = [(0, 0, 0), (1, 0, 0), (1, 1, 0.1), (0, 1, 0)]

    assert not is_planar_polygon_3d(warped_square)

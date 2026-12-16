from math import sqrt

import pytest

from seapipy.geometry import (
    is_planar_polygon_3d,
    polyhedron_volume,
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


def test_polygon_area_is_stable_after_large_translation():
    offset = 1e9
    square_2d = [(offset, offset), (offset + 1, offset),
                 (offset + 1, offset + 1), (offset, offset + 1)]
    square_3d = [(x, y, offset) for x, y in square_2d]

    assert shoelace_area_2d(square_2d) == pytest.approx(1)
    assert shoelace_area_3d(square_3d) == pytest.approx(1)
    assert is_planar_polygon_3d(square_3d)


@pytest.mark.parametrize('offset', [0, 1e9])
def test_polyhedron_signed_volume_is_stable_after_translation(offset):
    vertices = [(offset, offset, offset), (offset + 1, offset, offset),
                (offset, offset + 1, offset), (offset, offset, offset + 1)]
    faces = [[vertices[i] for i in loop]
             for loop in [(0, 2, 1), (0, 1, 3), (0, 3, 2), (1, 2, 3)]]

    assert polyhedron_volume(faces, signed=True) == pytest.approx(1 / 6)
    reversed_faces = [list(reversed(face)) for face in faces]
    assert polyhedron_volume(reversed_faces, signed=True) == pytest.approx(-1 / 6)
    assert polyhedron_volume(reversed_faces) == pytest.approx(1 / 6)


@pytest.mark.parametrize('points', [[], [(0, 0), (1, 0)],
                                   [(0, 0), (1, 0), (float('nan'), 1)],
                                   [(0, 0, 0), (1, 0, 0), (0, 1, 0)]])
def test_shoelace_rejects_invalid_polygon_coordinates(points):
    with pytest.raises(ValueError):
        shoelace_area_2d(points)


@pytest.mark.parametrize('scale', [1e-8, 1e-4, 1, 1e4, 1e8])
def test_planarity_is_invariant_under_uniform_rescaling(scale):
    planar = [(scale * x, scale * y, scale * z)
              for x, y, z in [(0, 0, 0), (1, 0, 1), (1, 1, 2), (0, 1, 1)]]
    warped = [(scale * x, scale * y, scale * z)
              for x, y, z in [(0, 0, 0), (1, 0, 0), (1, 1, 1e-5), (0, 1, 0)]]

    assert is_planar_polygon_3d(planar)
    assert not is_planar_polygon_3d(warped)
    assert is_planar_polygon_3d(warped, tolerance=1e-3)


@pytest.mark.parametrize('scale', [1e-8, 1e-4, 1, 1e4, 1e8])
def test_collinear_faces_remain_degenerate_at_every_scale(scale):
    assert not is_planar_polygon_3d([(0, 0, 0), (scale, 0, 0), (2 * scale, 0, 0)])


@pytest.mark.parametrize('tolerance', [0, -1, float('nan'), float('inf')])
def test_planarity_rejects_invalid_relative_tolerance(tolerance):
    with pytest.raises(ValueError, match='positive finite'):
        is_planar_polygon_3d([(0, 0, 0), (1, 0, 0), (0, 1, 0)], tolerance=tolerance)

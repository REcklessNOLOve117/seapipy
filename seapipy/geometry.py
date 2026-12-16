"""Geometry utilities shared by the 2D and 3D tissue builders."""

from math import dist, isfinite
from typing import Sequence

import numpy as np


def _points_array(points: Sequence[Sequence[float]], dimension: int) -> np.ndarray:
    array = np.asarray(points, dtype=float)
    if array.ndim != 2 or array.shape[1] != dimension:
        raise ValueError(f"Expected an (n, {dimension}) array of points")
    if len(array) < 3:
        raise ValueError("A polygon needs at least three points")
    if not np.isfinite(array).all():
        raise ValueError("Polygon coordinates must be finite")
    return array


def shoelace_area_2d(points: Sequence[Sequence[float]], signed: bool = False) -> float:
    """Calculate a 2D polygon area with the shoelace formula.

    Vertices must be ordered around the polygon boundary. A signed result is
    positive for counter-clockwise winding and negative for clockwise winding.
    """
    array = _points_array(points, dimension=2)
    array = array - array[0]
    following = np.roll(array, -1, axis=0)
    area = 0.5 * np.sum(array[:, 0] * following[:, 1] - following[:, 0] * array[:, 1])
    return float(area if signed else abs(area))


def shoelace_area_vector_3d(points: Sequence[Sequence[float]]) -> np.ndarray:
    """Return the generalized shoelace area vector of a planar 3D polygon.

    The vector follows the right-hand rule for the vertex winding. Its norm is
    the polygon area and its direction is the oriented unit normal.
    """
    array = _points_array(points, dimension=3)
    array = array - array[0]
    following = np.roll(array, -1, axis=0)
    return 0.5 * np.sum(np.cross(array, following), axis=0)


def shoelace_area_3d(points: Sequence[Sequence[float]]) -> float:
    """Calculate the area of a planar polygon embedded in 3D."""
    return float(np.linalg.norm(shoelace_area_vector_3d(points)))


def is_planar_polygon_3d(
    points: Sequence[Sequence[float]],
    tolerance: float = 1e-9,
) -> bool:
    """Check planarity using a positive, dimensionless relative tolerance.

    Distances and area are measured after normalizing by the maximum distance
    from the first vertex. Uniform rescaling therefore preserves the result.
    """
    if not isfinite(tolerance) or tolerance <= 0:
        raise ValueError("tolerance must be a positive finite number")
    array = _points_array(points, dimension=3)
    length = max(dist(array[0], point) for point in array)
    if length == 0:
        return False
    array = (array - array[0]) / length
    area_vector = shoelace_area_vector_3d(array)
    magnitude = np.linalg.norm(area_vector)
    if magnitude <= tolerance:
        return False
    unit_normal = area_vector / magnitude
    distances = (array - array[0]) @ unit_normal
    return bool(np.all(np.abs(distances) <= tolerance))


def polyhedron_volume(
    faces: Sequence[Sequence[Sequence[float]]],
    signed: bool = False,
) -> float:
    """Calculate the volume enclosed by consistently oriented polygon faces.

    Each face must be planar and ordered with its normal pointing out of the
    polyhedron. Faces are triangulated and integrated using the divergence
    theorem. A negative signed result therefore indicates inward winding.
    """
    volume = 0.0
    origin = None
    for face in faces:
        array = _points_array(face, dimension=3)
        if origin is None:
            origin = array[0].copy()
        array = array - origin
        anchor = array[0]
        for index in range(1, len(array) - 1):
            volume += np.dot(anchor, np.cross(array[index], array[index + 1])) / 6.0
    return float(volume if signed else abs(volume))

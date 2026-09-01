"""Structured three-dimensional tissue topology generation."""

from dataclasses import dataclass
from math import isfinite
from typing import Dict, List, Sequence, Tuple


Vertex = Tuple[float, float, float]
Edge = Tuple[int, int]


def _canonical_cycle(vertex_ids: Sequence[int]) -> Tuple[int, ...]:
    cycle = tuple(vertex_ids)
    rotations = [cycle[index:] + cycle[:index] for index in range(len(cycle))]
    reversed_cycle = tuple(reversed(cycle))
    rotations.extend(
        reversed_cycle[index:] + reversed_cycle[:index]
        for index in range(len(reversed_cycle))
    )
    return min(rotations)


def _is_rotation(candidate: Sequence[int], reference: Sequence[int]) -> bool:
    candidate = tuple(candidate)
    reference = tuple(reference)
    return any(
        candidate == reference[index:] + reference[:index]
        for index in range(len(reference))
    )


def build_polyhedral_complex(
    vertices: Dict[int, Vertex],
    cell_faces: Dict[int, Sequence[Sequence[int]]],
) -> Tuple[Dict[int, Vertex], Dict[int, Edge], Dict[int, List[int]], Dict[int, List[int]]]:
    """Build shared Surface Evolver topology from outward vertex loops.

    ``cell_faces`` maps each cell id to polygon faces expressed as ordered
    vertex ids. Every face must follow the right-hand rule with its normal
    pointing out of that cell. Identical faces of adjacent cells are merged
    and referenced with opposite signs.
    """
    if not vertices:
        raise ValueError("vertices cannot be empty")
    if not cell_faces:
        raise ValueError("cell_faces cannot be empty")

    edges: Dict[int, Edge] = {}
    faces: Dict[int, List[int]] = {}
    cells: Dict[int, List[int]] = {}
    edge_lookup: Dict[Tuple[int, int], int] = {}
    face_lookup: Dict[Tuple[int, ...], Tuple[int, Tuple[int, ...]]] = {}

    def add_edge(start: int, end: int) -> int:
        key = tuple(sorted((start, end)))
        edge_id = edge_lookup.get(key)
        if edge_id is None:
            edge_id = len(edges) + 1
            edge_lookup[key] = edge_id
            edges[edge_id] = (start, end)
        return edge_id if edges[edge_id] == (start, end) else -edge_id

    def add_face(vertex_cycle: Sequence[int]) -> int:
        cycle = tuple(vertex_cycle)
        if len(cycle) < 3 or len(set(cycle)) != len(cycle):
            raise ValueError("Every face must contain at least three distinct vertices")
        missing_vertices = set(cycle) - set(vertices)
        if missing_vertices:
            raise ValueError(f"Face references unknown vertices: {sorted(missing_vertices)}")

        key = _canonical_cycle(cycle)
        existing = face_lookup.get(key)
        if existing is not None:
            face_id, stored_cycle = existing
            if _is_rotation(cycle, stored_cycle):
                return face_id
            if _is_rotation(cycle, tuple(reversed(stored_cycle))):
                return -face_id
            raise ValueError("A shared face has inconsistent vertex ordering")

        face_id = len(faces) + 1
        face_lookup[key] = (face_id, cycle)
        faces[face_id] = [
            add_edge(cycle[index], cycle[(index + 1) % len(cycle)])
            for index in range(len(cycle))
        ]
        return face_id

    for cell_id, outward_faces in cell_faces.items():
        if not isinstance(cell_id, int) or cell_id <= 0:
            raise ValueError("Cell ids must be positive integers")
        if not outward_faces:
            raise ValueError(f"Cell {cell_id} must contain faces")
        cells[cell_id] = [add_face(face) for face in outward_faces]

    return dict(vertices), edges, faces, cells


@dataclass
class Lattice3D:
    """Create a regular lattice of closed cuboid cells.

    The returned topology follows Surface Evolver conventions: edges are
    oriented vertex pairs, faces are oriented edge loops, and cells are lists
    of oriented faces whose normals point out of each cell.
    """

    number_cells_x: int
    number_cells_y: int
    number_cells_z: int
    cell_size: Tuple[float, float, float] = (1.0, 1.0, 1.0)
    origin: Tuple[float, float, float] = (0.0, 0.0, 0.0)

    def __post_init__(self):
        dimensions = (self.number_cells_x, self.number_cells_y, self.number_cells_z)
        if any(isinstance(value, bool) or not isinstance(value, int) or value <= 0 for value in dimensions):
            raise ValueError("Cell counts must be positive integers")
        if len(self.cell_size) != 3 or any(not isfinite(value) or value <= 0 for value in self.cell_size):
            raise ValueError("cell_size must contain three positive finite values")
        if len(self.origin) != 3 or any(not isfinite(value) for value in self.origin):
            raise ValueError("origin must contain three finite values")

    def create_cubic_lattice(
        self,
    ) -> Tuple[Dict[int, Vertex], Dict[int, Edge], Dict[int, List[int]], Dict[int, List[int]]]:
        """Return vertices, edges, faces, and cells for a cuboid cell grid."""
        vertices = self._create_vertices()
        cell_faces = {}
        cell_id = 1
        for z_index in range(self.number_cells_z):
            for y_index in range(self.number_cells_y):
                for x_index in range(self.number_cells_x):
                    v000 = self._vertex_id(x_index, y_index, z_index)
                    v100 = self._vertex_id(x_index + 1, y_index, z_index)
                    v110 = self._vertex_id(x_index + 1, y_index + 1, z_index)
                    v010 = self._vertex_id(x_index, y_index + 1, z_index)
                    v001 = self._vertex_id(x_index, y_index, z_index + 1)
                    v101 = self._vertex_id(x_index + 1, y_index, z_index + 1)
                    v111 = self._vertex_id(x_index + 1, y_index + 1, z_index + 1)
                    v011 = self._vertex_id(x_index, y_index + 1, z_index + 1)

                    outward_faces = (
                        (v000, v010, v110, v100),  # -z
                        (v001, v101, v111, v011),  # +z
                        (v000, v001, v011, v010),  # -x
                        (v100, v110, v111, v101),  # +x
                        (v000, v100, v101, v001),  # -y
                        (v010, v011, v111, v110),  # +y
                    )
                    cell_faces[cell_id] = outward_faces
                    cell_id += 1

        return build_polyhedral_complex(vertices, cell_faces)

    def target_volumes(self, cells: Dict[int, List[int]]) -> Dict[int, float]:
        """Return the geometric target volume for each regular cell."""
        volume = self.cell_size[0] * self.cell_size[1] * self.cell_size[2]
        return {cell_id: volume for cell_id in cells}

    def _create_vertices(self) -> Dict[int, Vertex]:
        vertices = {}
        dx, dy, dz = self.cell_size
        x0, y0, z0 = self.origin
        for z_index in range(self.number_cells_z + 1):
            for y_index in range(self.number_cells_y + 1):
                for x_index in range(self.number_cells_x + 1):
                    vertices[self._vertex_id(x_index, y_index, z_index)] = (
                        x0 + x_index * dx,
                        y0 + y_index * dy,
                        z0 + z_index * dz,
                    )
        return vertices

    def _vertex_id(self, x_index: int, y_index: int, z_index: int) -> int:
        x_count = self.number_cells_x + 1
        y_count = self.number_cells_y + 1
        return 1 + x_index + x_count * (y_index + y_count * z_index)

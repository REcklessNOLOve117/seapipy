import pytest

from seapipy.lattice_3d import Lattice3D, build_polyhedral_complex


def test_create_single_cuboid_cell_topology():
    lattice = Lattice3D(1, 1, 1, cell_size=(2, 3, 4), origin=(10, 20, 30))

    vertices, edges, faces, cells = lattice.create_cubic_lattice()

    assert len(vertices) == 8
    assert len(edges) == 12
    assert len(faces) == 6
    assert cells == {1: [1, 2, 3, 4, 5, 6]}
    assert vertices[1] == (10, 20, 30)
    assert vertices[8] == (12, 23, 34)
    assert lattice.target_volumes(cells) == {1: 24}


def test_adjacent_cells_share_one_oppositely_oriented_face():
    vertices, edges, faces, cells = Lattice3D(2, 1, 1).create_cubic_lattice()

    shared_face_ids = set(map(abs, cells[1])) & set(map(abs, cells[2]))
    shared_face_id = shared_face_ids.pop()
    first_orientation = next(face_id for face_id in cells[1] if abs(face_id) == shared_face_id)
    second_orientation = next(face_id for face_id in cells[2] if abs(face_id) == shared_face_id)

    assert len(vertices) == 12
    assert len(edges) == 20
    assert len(faces) == 11
    assert len(shared_face_ids) == 0
    assert first_orientation == -second_orientation


def test_build_polyhedral_complex_supports_arbitrary_tetrahedron():
    vertices = {
        1: (0, 0, 0),
        2: (1, 0, 0),
        3: (0, 1, 0),
        4: (0, 0, 1),
    }
    outward_faces = {
        1: [
            (1, 3, 2),
            (1, 2, 4),
            (1, 4, 3),
            (2, 3, 4),
        ]
    }

    built_vertices, edges, faces, cells = build_polyhedral_complex(vertices, outward_faces)

    assert built_vertices == vertices
    assert len(edges) == 6
    assert len(faces) == 4
    assert cells == {1: [1, 2, 3, 4]}


@pytest.mark.parametrize(
    "arguments",
    [
        (0, 1, 1),
        (1, -1, 1),
        (1, 1, 0),
    ],
)
def test_cell_counts_must_be_positive(arguments):
    with pytest.raises(ValueError, match="positive integers"):
        Lattice3D(*arguments)


@pytest.mark.parametrize('dimensions', [(2, 1, 1), (1, 2, 1), (1, 1, 2), (2, 2, 2)])
def test_shared_faces_cancel_on_every_grid_axis(dimensions):
    from collections import defaultdict

    _, _, faces, cells = Lattice3D(*dimensions).create_cubic_lattice()
    incidence = defaultdict(list)
    for face_ids in cells.values():
        for face_id in face_ids:
            incidence[abs(face_id)].append(face_id)

    nx, ny, nz = dimensions
    expected_shared = (nx - 1) * ny * nz + nx * (ny - 1) * nz + nx * ny * (nz - 1)
    assert len(faces) == 6 * nx * ny * nz - expected_shared
    assert sum(len(refs) == 2 for refs in incidence.values()) == expected_shared
    assert all(len(refs) == 1 or (len(refs) == 2 and sum(refs) == 0)
               for refs in incidence.values())


@pytest.mark.parametrize('options', [
    {'number_cells_x': True}, {'number_cells_y': 1.5},
    {'cell_size': (1, 0, 1)}, {'cell_size': (1, float('inf'), 1)},
    {'origin': (0, float('nan'), 0)},
])
def test_lattice_rejects_invalid_dimensions_and_coordinates(options):
    arguments = dict(number_cells_x=1, number_cells_y=1, number_cells_z=1)
    arguments.update(options)
    with pytest.raises(ValueError):
        Lattice3D(**arguments)


@pytest.mark.parametrize('face', [(1, 2), (1, 2, 1), (1, 2, 4)])
def test_polyhedral_builder_rejects_invalid_face_vertices(face):
    with pytest.raises(ValueError):
        build_polyhedral_complex({1: (0, 0, 0), 2: (1, 0, 0), 3: (0, 1, 0)}, {1: [face]})


def test_cuboid_faces_point_outward():
    import numpy as np

    vertices, edges, faces, cells = Lattice3D(1, 1, 1).create_cubic_lattice()
    center = np.array([0.5, 0.5, 0.5])
    for face_id in cells[1]:
        edge_ids = faces[face_id]
        points = np.array([vertices[edges[abs(edge)][0 if edge > 0 else 1]] for edge in edge_ids])
        normal = np.cross(points[1] - points[0], points[2] - points[1])
        assert np.dot(normal, points.mean(axis=0) - center) > 0

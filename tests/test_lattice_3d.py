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

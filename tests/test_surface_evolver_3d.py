import pytest

from seapipy.lattice_3d import Lattice3D, build_polyhedral_complex
from seapipy.surface_evolver import SurfaceEvolver3D


def create_model(number_cells_x=1, cell_size=(1, 1, 1), origin=(0, 0, 0), **kwargs):
    lattice = Lattice3D(number_cells_x, 1, 1, cell_size=cell_size, origin=origin)
    vertices, edges, faces, cells = lattice.create_cubic_lattice()
    return SurfaceEvolver3D(vertices, edges, faces, cells, **kwargs)


def test_surface_evolver_3d_generates_cube_datafile():
    model = create_model(cell_size=(2, 3, 4), face_tensions={1: 2.5})

    text = model.generate_fe_file().getvalue()

    assert model.geometric_volumes == pytest.approx({1: 24})
    assert text.startswith("SPACE_DIMENSION 3\nSOAPFILM\nSCALE 0.005 FIXED\n")
    assert "1   1 2 3 4   tension 2.5\n" in text
    assert "1   1 2 3 4 5 6   VOLUME 24\n" in text
    assert "\nread\n" in text


def test_surface_evolver_3d_validates_shared_face_orientation_and_volumes():
    model = create_model(number_cells_x=2)

    assert model.geometric_volumes == pytest.approx({1: 1, 2: 1})


def test_surface_evolver_3d_volume_is_translation_invariant():
    model = create_model(cell_size=(2, 3, 4), origin=(10, -20, 30))

    assert model.geometric_volumes == pytest.approx({1: 24})


def test_surface_evolver_3d_accepts_arbitrary_tetrahedron():
    vertices = {
        1: (0, 0, 0),
        2: (1, 0, 0),
        3: (0, 1, 0),
        4: (0, 0, 1),
    }
    vertices, edges, faces, cells = build_polyhedral_complex(
        vertices,
        {
            1: [
                (1, 3, 2),
                (1, 2, 4),
                (1, 4, 3),
                (2, 3, 4),
            ]
        },
    )

    model = SurfaceEvolver3D(vertices, edges, faces, cells)

    assert model.geometric_volumes == pytest.approx({1: 1 / 6})


def test_surface_evolver_3d_rejects_open_cell():
    lattice = Lattice3D(1, 1, 1)
    vertices, edges, faces, cells = lattice.create_cubic_lattice()
    cells[1] = cells[1][:-1]

    with pytest.raises(ValueError, match="closed two-manifold"):
        SurfaceEvolver3D(vertices, edges, faces, cells)


def test_surface_evolver_3d_saves_fe_file(tmp_path):
    model = create_model()
    output_path = tmp_path / "unit_cube.fe"

    model.generate_fe_file()
    assert model.save_fe_file(output_path)

    saved_text = output_path.read_text(encoding="utf-8")
    assert saved_text.startswith("SPACE_DIMENSION 3")
    assert saved_text.endswith("q;\n")

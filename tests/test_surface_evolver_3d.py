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


@pytest.mark.parametrize('face_index', range(6))
def test_surface_evolver_3d_rejects_locally_reversed_face(face_index):
    vertices, edges, faces, cells = Lattice3D(1, 1, 1).create_cubic_lattice()
    cells[1][face_index] *= -1
    with pytest.raises(ValueError, match='orientation'):
        SurfaceEvolver3D(vertices, edges, faces, cells)


def test_surface_evolver_3d_rejects_topologically_disconnected_duplicate_edge():
    vertices, edges, faces, cells = Lattice3D(1, 1, 1).create_cubic_lattice()
    original = faces[1][0]
    duplicate = max(edges) + 1
    edges[duplicate] = edges[abs(original)]
    faces[1][0] = duplicate if original > 0 else -duplicate
    with pytest.raises(ValueError, match='closed two-manifold'):
        SurfaceEvolver3D(vertices, edges, faces, cells)


@pytest.mark.parametrize('method', ['evolve_system', 'add_refining_triangulation'])
@pytest.mark.parametrize('count', [True, 1.5, float('inf')])
def test_surface_evolver_3d_rejects_non_integer_command_counts(method, count):
    with pytest.raises(ValueError, match='positive integer'):
        getattr(create_model(), method)(count)


def test_surface_evolver_3d_overrides_targets_and_tensions():
    model = create_model(volume_values={1: 2}, face_tensions={1: 0}, fixed_scale=False)
    text = model.generate_fe_file().getvalue()
    assert model.geometric_volumes == pytest.approx({1: 1})
    assert model.volume_values == {1: 2}
    assert model.face_tensions[1] == 0
    assert model.face_tensions[2] == 1
    assert 'SCALE 0.005\n' in text
    assert 'VOLUME 2\n' in text


@pytest.mark.parametrize('options', [
    {'volume_values': {1: 0}}, {'volume_values': {1: float('nan')}},
    {'volume_values': {2: 1}}, {'face_tensions': {1: -1}},
    {'face_tensions': {99: 1}}, {'scale': 0}, {'tolerance': float('nan')},
])
def test_surface_evolver_3d_rejects_invalid_parameters(options):
    with pytest.raises(ValueError):
        create_model(**options)


def test_surface_evolver_3d_rejects_warped_face():
    vertices, edges, faces, cells = Lattice3D(1, 1, 1).create_cubic_lattice()
    vertices[1] = (0, 0, 0.1)
    with pytest.raises(ValueError, match='non-planar'):
        SurfaceEvolver3D(vertices, edges, faces, cells)


def test_surface_evolver_3d_supports_command_helpers_and_repeatable_save(tmp_path):
    model = create_model()
    output = tmp_path / 'cube.fe'
    with pytest.raises(RuntimeError, match='generate_fe_file'):
        model.save_fe_file(output)
    model.generate_fe_file()
    model.add_refining_triangulation(2)
    model.evolve_system(3)
    model.change_scale(0.1)
    model.change_face_tensions({1: 2.5})
    model.save_one_step('results', 'step_')
    model.save_fe_file(output)
    text = output.read_text()
    model.save_fe_file(output)
    assert output.read_text() == text
    assert text.count('q;') == 1
    assert 'r 2;\ng 3;\nscale := 0.1;\n' in text
    assert 'set facets tension 2.5 where original == 1;' in text
    assert 'results/step_%d.dmp' in text
    assert 'r 2;' not in model.generate_fe_file().getvalue()


@pytest.mark.parametrize('scale', [1e-8, 1e-4, 1, 1e4, 1e8])
def test_scaled_cuboid_preserves_validity_and_geometric_volume(scale):
    model = create_model(cell_size=(2 * scale, 3 * scale, 4 * scale),
                         origin=(10 * scale, -20 * scale, 30 * scale))

    assert model.geometric_volumes[1] == pytest.approx(24 * scale ** 3, rel=1e-12, abs=0)
    assert model.volume_values[1] == model.geometric_volumes[1]
    assert 'SPACE_DIMENSION 3' in model.generate_fe_file().getvalue()


@pytest.mark.parametrize('scale', [1e-8, 1e-4, 1, 1e4, 1e8])
def test_scaled_tetrahedron_preserves_validity_and_geometric_volume(scale):
    vertices = {1: (0, 0, 0), 2: (scale, 0, 0), 3: (0, scale, 0), 4: (0, 0, scale)}
    topology = build_polyhedral_complex(
        vertices, {1: [(1, 3, 2), (1, 2, 4), (1, 4, 3), (2, 3, 4)]},
    )

    model = SurfaceEvolver3D(*topology)

    assert model.geometric_volumes[1] == pytest.approx(scale ** 3 / 6, rel=1e-12, abs=0)


@pytest.mark.parametrize('scale', [1e-8, 1e-4, 1, 1e4, 1e8])
def test_scaled_inward_cell_remains_invalid(scale):
    vertices, edges, faces, cells = Lattice3D(1, 1, 1, cell_size=(scale,) * 3).create_cubic_lattice()
    cells[1] = [-face for face in cells[1]]

    with pytest.raises(ValueError, match='faces are inward'):
        SurfaceEvolver3D(vertices, edges, faces, cells)


@pytest.mark.parametrize('scale', [1e-8, 1e-4, 1, 1e4, 1e8])
def test_scaled_zero_volume_tetrahedron_remains_invalid(scale):
    vertices = {1: (0, 0, 0), 2: (scale, 0, 0), 3: (0, scale, 0),
                4: (0.2 * scale, 0.2 * scale, 0)}
    topology = build_polyhedral_complex(
        vertices, {1: [(1, 3, 2), (1, 2, 4), (1, 4, 3), (2, 3, 4)]},
    )

    with pytest.raises(ValueError, match='zero volume'):
        SurfaceEvolver3D(*topology)

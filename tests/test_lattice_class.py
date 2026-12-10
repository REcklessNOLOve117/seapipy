from seapipy.lattice_class import Lattice


def test_generate_square_seeds_creates_row_major_rectangular_grid():
    lattice = Lattice(number_cells_x=3, number_cells_y=2)

    seeds = lattice.generate_square_seeds(spatial_step=10)

    assert seeds == [
        [0, 0],
        [10, 0],
        [20, 0],
        [0, 10],
        [10, 10],
        [20, 10],
    ]


def test_generate_square_seeds_applies_noise_before_scaling(monkeypatch):
    samples = iter([0.25, -0.5, 1.0, 0.5])
    calls = []

    def fake_normal(center, standard_deviation):
        calls.append((center, standard_deviation))
        return next(samples)

    monkeypatch.setattr("seapipy.lattice_class.np.random.normal", fake_normal)

    seeds = Lattice(number_cells_x=2, number_cells_y=1).generate_square_seeds(
        standard_deviation=0.3,
        spatial_step=4,
    )

    assert calls == [(0, 0.3)] * 4
    assert seeds == [[1, -2], [8, 2]]


def test_get_cell_area_keeps_clockwise_positive_convention():
    counter_clockwise_vertices = {
        1: (0, 0),
        2: (1, 0),
        3: (1, 1),
        4: (0, 1),
    }

    assert Lattice.get_cell_area([1, 2, 3, 4], counter_clockwise_vertices) == -1
    assert Lattice.get_cell_area([4, 3, 2, 1], counter_clockwise_vertices) == 1

"""Generate a two-cell 3D Surface Evolver SOAPFILM datafile."""

from pathlib import Path

import seapipy as sep


def main(output_path: Path = Path("tissue_3d.fe")) -> Path:
    lattice = sep.lattice_3d.Lattice3D(
        number_cells_x=2,
        number_cells_y=1,
        number_cells_z=1,
        cell_size=(1.0, 1.0, 1.0),
    )
    vertices, edges, faces, cells = lattice.create_cubic_lattice()

    model = sep.surface_evolver.SurfaceEvolver3D(
        vertices=vertices,
        edges=edges,
        faces=faces,
        cells=cells,
        volume_values=lattice.target_volumes(cells),
    )
    model.generate_fe_file()
    model.save_fe_file(output_path)
    return output_path


if __name__ == "__main__":
    print(main().resolve())

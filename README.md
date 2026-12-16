[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.10809290.svg)](https://doi.org/10.5281/zenodo.10809290)
[![PyPI version](https://badge.fury.io/py/seapipy.svg)](https://pypi.org/project/seapipy/)
[![Anaconda-Server Badge](https://anaconda.org/conda-forge/seapipy/badges/version.svg)](https://anaconda.org/conda-forge/seapipy)
[![PyPI - Downloads](https://img.shields.io/pypi/dm/seapipy)](https://pypi.org/project/seapipy/)
[![codecov](https://codecov.io/gh/borgesaugusto/seapipy/graph/badge.svg?token=SJFFTX412I)](https://codecov.io/gh/borgesaugusto/seapipy)
[![Documentation Status](https://readthedocs.org/projects/seapipy/badge/?version=latest)](https://seapipy.readthedocs.io/en/latest/?badge=latest)
# SeapiPy 
#### A Surface evolver API for python


###  Documentation: 
https://seapipy.readthedocs.io/

---

###  Installation
Using PIP
```bash
pip install seapipy
```

Using conda
```bash
conda install conda-forge::seapipy
```
---

###  Usage
To create a simple tissue 10x10 tissue, you can create a lattice object and initialize the vertices, edges and cells of 
the system. Then, you might create values for the cell volumes directly. You could also create normally distributed
tensions for the edges.
```python
import seapipy as sep
lattice = sep.lattice_class.Lattice(10, 10)
vertices, edges, cells = lattice.create_example_lattice()
volume_values = {k: 500 for k, v in cells.items()}
initial_edges_tensions = lattice.get_normally_distributed_densities(edges)
```

Then, you could create the Surface Evolver object using this variables and then initialize the Surface Evolver slate 
where all the functions will be written into, before saving to disk
```python
se_object = sep.surface_evolver.SurfaceEvolver(vertices, 
                                               edges, 
                                               cells,
                                               initial_edges_tensions, 
                                               volume_values, 
                                               polygonal=False)
se_file = se_object.generate_fe_file()
```

The polygonal=False allows curved edges to exist in the tissue. Now, various Surface Evolver functions might be added 
to the file buffer in the *se_file* variable. For example we could add an initial relaxing for the tissue with
```python
se_object.initial_relaxing()
```

Afterwards, we could add a saving function to create a checkpoint in the Surface Evolver simulation using
```python
se_object.save_one_step("path/to/saving/checkpoint", "step_")
```

Which would save the state of the Surface Evolver simulation at *"path/to/saving/chekcpoint"* with name *"step_"* followed
by the number of times it has been saved. 
Finally you could save the whole Surface Evolver slate into the disk and run it using
```python
se_object.save_fe_file("SurfaceEvolverFile")
sep.command.run_evolver("path/to/SurfaceEvolverFile", "path/to/SurfaceEvolverExecutable")
```

### 3D tissues

Three-dimensional tissues use Surface Evolver's `SOAPFILM` representation. Faces carry surface tensions, and each
closed cell is a body with an oriented list of faces. `Lattice3D` creates a regular cuboid cell grid while sharing
internal faces between adjacent cells.

```python
import seapipy as sep

lattice = sep.lattice_3d.Lattice3D(
    number_cells_x=2,
    number_cells_y=1,
    number_cells_z=1,
    cell_size=(1.0, 1.0, 1.0),
)
vertices, edges, faces, cells = lattice.create_cubic_lattice()

se_object = sep.surface_evolver.SurfaceEvolver3D(
    vertices=vertices,
    edges=edges,
    faces=faces,
    cells=cells,
    volume_values=lattice.target_volumes(cells),
)
se_object.generate_fe_file()
se_object.save_fe_file("tissue_3d.fe")
```

The 3D generator validates face planarity and area with the generalized shoelace formula, checks closed cell boundaries
with consistently oriented edges, and calculates geometric volume with the divergence theorem. If `volume_values` is omitted,
the calculated geometric volumes are used as Surface Evolver target volumes.

The 3D writer's `tolerance` (default `1e-9`) is a dimensionless relative geometric threshold. Face planarity/area and
cell volume checks use each element's local length scale, so changing coordinate units does not turn a valid small
cell into a zero-volume cell. The same relative convention applies to `geometry.is_planar_polygon_3d`. Areas and
volumes returned by the geometry/model APIs retain the original coordinate units squared/cubed. Degenerate or
poorly conditioned elements below the relative threshold are rejected; set a suitable positive finite tolerance
for the conditioning of your geometry.

Set `origin=(x, y, z)` on `Lattice3D` to position the grid. Supply `face_tensions={face_id: tension}` to
`SurfaceEvolver3D` to override the default unit surface tension on selected faces. Target volumes must be positive;
tensions must be non-negative. Both must be finite. To append simulation commands after generating the file, use
`add_refining_triangulation(how_many=1)`, `evolve_system(steps=1)`, and `change_face_tensions({face_id: tension})`
before saving.

For custom polyhedra, call `sep.lattice_3d.build_polyhedral_complex(vertices, cell_faces)`. Vertex IDs and cell IDs are
positive integers. Each face in `cell_faces[cell_id]` is an ordered vertex loop whose right-hand normal points out of
the cell. The builder deduplicates shared edges and faces and returns the same four dictionaries as `Lattice3D`.
Faces reference signed edge IDs; cells reference signed face IDs. Adjacent cells use opposite signs for a shared face.
The writer rejects open boundaries, inconsistent winding, non-planar faces, and non-positive cell volumes.
Input must describe simple planar faces and valid, non-self-intersecting cells; intersection detection, periodic
boundaries, curved faces, and automatic 3D Voronoi generation are outside this API.

From a checkout, install the package and run the two-cell example:

```shell
python -m pip install -e ".[test]"
python examples/generate_3d_tissue.py
python -m pytest --doctest-modules seapipy tests -q
```

The example writes `tissue_3d.fe` in the working directory. Open it with Surface Evolver to inspect or evolve the tissue.
The integration tests discover `evolver` on PATH or a portable copy at
`.tools/surface-evolver-2.70/runtime/evolver.exe`. To select another installation in PowerShell:

```powershell
$env:EVOLVER_EXECUTABLE = 'C:\path\to\evolver.exe'
python -m pytest tests/test_surface_evolver_integration.py -q
```

On Linux/macOS, set `EVOLVER_EXECUTABLE=/path/to/evolver` before the same pytest command. Without an executable,
these three integration cases are skipped; the geometry, topology, and writer tests still run. With an executable,
the tests load a cube, two adjacent cells, and a tetrahedron, refine their meshes, and run an evolution step.


### Development checks and CI

CI runs syntax checks, Python 3.9-3.12 unit tests, distribution metadata and isolated wheel-install checks, and
three real Surface Evolver 2.70 cases. The engine archive and Action revisions are pinned. The unit matrix uses
Ubuntu 22.04 so the declared Python 3.9 support remains testable.

To require real-engine execution locally in PowerShell:

```powershell
$env:SEAPIPY_REQUIRE_EVOLVER = '1'
python -m pytest tests/test_surface_evolver_integration.py -q --junitxml=reports/evolver.xml
python scripts/check_engine_report.py reports/evolver.xml
```

An explicitly configured `EVOLVER_EXECUTABLE` must exist. The dedicated CI engine job fails when the engine is
missing or any selected case is skipped. Input files and engine logs are retained in its diagnostic artifact.
The `CI gate` check succeeds only when every job succeeds. Manual workflow runs accept an optional
`failure_probe` input: setting it to true deliberately runs a failing temporary test to verify that gate.

### How to cite us
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.10809290.svg)](https://doi.org/10.5281/zenodo.10809290)
This tool is also described in [bioRxiv](https://www.biorxiv.org/content/10.1101/2024.05.28.595800v1).

To cite that preprint you may use:

**ForSys: non-invasive stress inference from time-lapse microscopy**
Augusto Borges, Jerónimo R. Miranda-Rodríguez, Alberto Sebastián Ceccarelli, Guilherme Ventura, Jakub Sedzinski, Hernán López-Schier, Osvaldo Chara
bioRxiv 2024.05.28.595800; doi: https://doi.org/10.1101/2024.05.28.595800

"""End-to-end checks against an optional local Surface Evolver executable."""

import os
from pathlib import Path
import re
import shutil
import subprocess

import pytest

from seapipy.lattice_3d import Lattice3D, build_polyhedral_complex
from seapipy.surface_evolver import SurfaceEvolver3D


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
LOCAL_EVOLVER = (
    REPOSITORY_ROOT
    / ".tools"
    / "surface-evolver-2.70"
    / "runtime"
    / "evolver.exe"
)


def _find_evolver():
    configured = os.environ.get("EVOLVER_EXECUTABLE")
    if configured:
        path = Path(configured)
        if not path.is_file():
            raise pytest.UsageError(f"EVOLVER_EXECUTABLE does not exist: {path}")
        return path.resolve()
    candidates = [LOCAL_EVOLVER]

    installed = shutil.which("evolver") or shutil.which("evolver.exe")
    if installed:
        candidates.append(Path(installed))

    return next((path for path in candidates if path.is_file()), None)


EVOLVER_EXECUTABLE = _find_evolver()
if os.environ.get("SEAPIPY_REQUIRE_EVOLVER") == "1" and EVOLVER_EXECUTABLE is None:
    raise pytest.UsageError("Real-engine CI requires an installed Surface Evolver executable")

pytestmark = pytest.mark.evolver


def _cubic_model(number_cells_x=1):
    lattice = Lattice3D(number_cells_x, 1, 1)
    vertices, edges, faces, cells = lattice.create_cubic_lattice()
    return SurfaceEvolver3D(vertices, edges, faces, cells)


def _tetrahedron_model():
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
    return SurfaceEvolver3D(vertices, edges, faces, cells)


@pytest.mark.skipif(
    EVOLVER_EXECUTABLE is None,
    reason=(
        "Surface Evolver is not installed; "
        "set EVOLVER_EXECUTABLE to enable"
    ),
)
@pytest.mark.parametrize(
    ("name", "model_factory", "expected_bodies"),
    [
        ("unit_cube", lambda: _cubic_model(1), 1),
        ("two_cells", lambda: _cubic_model(2), 2),
        ("tetrahedron", _tetrahedron_model, 1),
    ],
)
def test_generated_3d_datafile_loads_in_surface_evolver(
    tmp_path,
    name,
    model_factory,
    expected_bodies,
):
    """Surface Evolver must parse each generated topology without warnings."""
    output_path = tmp_path / f"{name}.fe"
    model = model_factory()
    model.generate_fe_file()
    model.add_refining_triangulation()
    model.evolve_system()
    model.save_fe_file(output_path)

    result = subprocess.run(
        [str(EVOLVER_EXECUTABLE), "-x", "-w", "-Q", str(output_path)],
        input="q\n",
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )

    diagnostic = "\n".join((result.stdout, result.stderr)).strip()
    (tmp_path / "evolver.log").write_text(diagnostic, encoding="utf-8")
    assert result.returncode == 0, diagnostic
    assert re.search(r"Surface Evolver Version \d", diagnostic), diagnostic
    assert not re.search(r"\b(error|warning)\b", diagnostic, re.IGNORECASE), diagnostic
    assert re.search(rf"\bBodies:\s+{expected_bodies}\b", diagnostic), diagnostic
    assert re.search(r"\b1\.\s+area:.*energy:", diagnostic), diagnostic


@pytest.mark.skipif(EVOLVER_EXECUTABLE is None, reason="Surface Evolver is not installed")
@pytest.mark.parametrize("scale", [1e-4, 1e4])
def test_scaled_cube_volume_loads_in_real_engine(tmp_path, scale):
    model = SurfaceEvolver3D(*Lattice3D(1, 1, 1, cell_size=(scale,) * 3).create_cubic_lattice())
    model.generate_fe_file()
    model.fe_file.write('printf "CHECK_VOLUME %.17g\\n", body[1].volume;\n')
    output_path = tmp_path / "scaled_cube.fe"
    model.save_fe_file(output_path)

    result = subprocess.run(
        [str(EVOLVER_EXECUTABLE), "-x", "-w", "-Q", str(output_path)],
        input="q\n", capture_output=True, text=True, timeout=30,
    )
    diagnostic = result.stdout + "\n" + result.stderr
    (tmp_path / "evolver.log").write_text(diagnostic, encoding="utf-8")
    assert result.returncode == 0, diagnostic
    assert not re.search(r"\b(error|warning)\b", diagnostic, re.IGNORECASE), diagnostic
    measured = re.search(r"CHECK_VOLUME\s+(\S+)", diagnostic)
    assert measured, diagnostic
    assert float(measured[1]) == pytest.approx(scale ** 3, rel=1e-10, abs=0)

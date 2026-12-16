"""Install a built wheel in a fresh environment outside the source checkout."""

import os
from pathlib import Path
import subprocess
import sys
import tempfile
import venv


SMOKE = """
from pathlib import Path
import sys
import seapipy
from seapipy.lattice_class import Lattice
from seapipy.lattice_3d import Lattice3D
from seapipy.surface_evolver import SurfaceEvolver3D

assert Path(seapipy.__file__).resolve().is_relative_to(Path(sys.prefix).resolve())
assert Lattice(2, 1).generate_square_seeds() == [[0, 0], [1, 0]]
model = SurfaceEvolver3D(*Lattice3D(1, 1, 1).create_cubic_lattice())
assert abs(model.geometric_volumes[1] - 1) < 1e-12
assert 'SPACE_DIMENSION 3' in model.generate_fe_file().getvalue()
assert model.save_fe_file('cube.fe')
print('Verified installed wheel:', seapipy.__file__)
"""


def main():
    wheels = list(Path(sys.argv[1]).resolve().glob('*.whl'))
    if len(wheels) != 1:
        raise SystemExit(f'Expected exactly one wheel, found {len(wheels)}')
    environment = dict(os.environ)
    environment.pop('PYTHONPATH', None)
    environment.pop('PYTHONHOME', None)
    with tempfile.TemporaryDirectory(prefix='seapipy-wheel-') as temporary:
        root = Path(temporary)
        venv.EnvBuilder(with_pip=True).create(root / 'venv')
        executable = root / 'venv' / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')
        subprocess.run([str(executable), '-m', 'pip', 'install', str(wheels[0])],
                       cwd=root, env=environment, check=True)
        subprocess.run([str(executable), '-I', '-c', SMOKE],
                       cwd=root, env=environment, check=True)


if __name__ == '__main__':
    main()

from dataclasses import dataclass
import io
from math import dist, isfinite
from typing import Dict, List, Optional, Tuple

from .geometry import is_planar_polygon_3d, polyhedron_volume


@dataclass
class SurfaceEvolver:
    """
    Class to interact with the Surface Evolver file buffer.

    :param vertices: Vertices in the tesselation
    :type vertices: dict
    :param edges: Edges in the tesselation
    :type edges: dict
    :param vertices: Cells in the tesselation
    :type cells: dict
    :param density_values: Initial line tensions for the edges
    :type density_values: dict
    :param volume_values: Initial target areas in the tesselation
    :type volume_values: dict
    :param polygonal: Whether to use polygons or allowed curved edges
    :type polygonal: bool, optional
    """
    vertices: dict
    edges: dict
    cells: dict

    density_values: dict
    volume_values: dict

    polygonal: bool = True

    def __post_init__(self):
        self.fe_file = io.StringIO()
        self.density_values = {key: round(value, 3) for key, value in self.density_values.items()}

    def generate_fe_file(self) -> io.StringIO:
        """
        Generate the initial Surface Evolver slate to write into

        :return: Initialized Surface Evolver slate
        :rtype: io.StringIO()
        """
        self.fe_file.write("SPACE_DIMENSION 2 \n")
        self.fe_file.write("SCALE 0.005 FIXED\n")
        self.fe_file.write("STRING \n")
        self.fe_file.write("\n")
        self.fe_file.write("vertices \n")

        for k, v in self.vertices.items():
            self.fe_file.write(f"{k}   {round(v[0], 3)} {round(v[1], 3)}\n")
        self.fe_file.write("\n")
        self.fe_file.write("edges \n")
        for k, v in self.edges.items():
            # lambda_val = round(new_edges_tensions[[k in ee for ee in bedge].index(True)], 3)
            lambda_val = self.density_values[k]
            self.fe_file.write(f"{abs(k)}   {v[0]}   {v[1]}   density {lambda_val}\n")

        self.fe_file.write("\n")
        self.fe_file.write("faces \n")
        for k, v in self.cells.items():
            # color = np.random.choice(list(color_list))
            str_value = " ".join(str(vv) for vv in v)
            self.fe_file.write(f"{abs(k)}   {str_value} \n")

        self.fe_file.write("\n")
        self.fe_file.write("bodies \n")
        for k, v in self.cells.items():
            self.fe_file.write(f"{abs(k)}   {k}    VOLUME {self.volume_values[k]} \n")

        self.fe_file.write("\n \n")
        self.fe_file.write("read \n \n")
        self.fe_file.write("show_all_edges off \n")
        # f.write("clipped on \n")
        self.fe_file.write("metric_conversion off \n")
        self.fe_file.write("autorecalc on \n")
        self.fe_file.write("gv_binary off \n")
        self.fe_file.write("gravity off \n")
        self.fe_file.write("ii := 0; \n")

        if not self.polygonal:
            self.add_refining_triangulation(3)
        return self.fe_file

    def add_vertex_averaging(self, how_many: int = 1) -> io.StringIO:
        """
        Add vertex averaging using the V Surface Evolver function, at the end of the Surface Evolver slate

        :param how_many: Number of times the averaging should be done
        :return: Current Surface Evolver slate
        :rtype: io.StringIO()
        """
        self.fe_file.write(f"V {how_many}; \n")
        return self.fe_file

    def add_refining_triangulation(self, how_many: int = 1) -> io.StringIO:
        """
        Add a mesh refinement using the r Surface Evolver function, at the end of the Surface Evolver slate

        :param how_many: Number of times the refinement should be done
        :type how_many: int
        :return: Current Surface Evolver slate
        :rtype: io.StringIO()
        """
        self.fe_file.write(f"r {how_many}; \n")
        return self.fe_file

    def change_scale(self, new_scale: float) -> io.StringIO:
        """
        Change the scale of the Surface Evolver simulation at the end of the Surface Evolver slate

        :param new_scale: Numerical value of the new scale
        :type new_scale: float
        :return: Current Surface Evolver slate
        :rtype: io.StringIO()
        """
        self.fe_file.write(f"scale := {new_scale}; \n")
        return self.fe_file

    def evolve_system(self, steps: int = 1) -> io.StringIO:
        """
        Add evolution function using the Surface Evolver go function

        :param steps: Number of steps to evolve for
        :type steps: int
        :return: Current Surface Evolver slate
        :rtype: io.StringIO()
        """
        self.fe_file.write(f"g {steps}; \n")
        return self.fe_file

    def add_t1_swaps(self, max_size: float = 0.1) -> io.StringIO:
        """
        Add check for T1 swaps using the Surface Evolver t1_edgeswap function

        :param max_size: Maximum size of interfaces before making a T1 swap
        :type max_size: float
        :return: Current Surface Evolver slate
        :rtype: io.StringIO()
        """
        self.fe_file.write(f"t1_edgeswap edge where length < {max_size}; \n")
        return self.fe_file

    def initial_relaxing(self, evolve_step: int = 2500, averaging: int = 100) -> io.StringIO:
        """
        Initial standard relaxing with vertex averaging and scale change followed by evolution

        :param evolve_step: Number of steps to evolve at each scale chnage
        :type evolve_step: int
        :param averaging: Number of vertex averagings to perform
        :type evolve_step: int
        :return: Current Surface Evolver slate
        :rtype: io.StringIO
        """
        self.add_vertex_averaging(averaging)
        self.change_scale(0.25)
        self.evolve_system(evolve_step)
        self.add_vertex_averaging(averaging)
        self.change_scale(0.1)
        self.evolve_system(evolve_step)
        self.add_vertex_averaging(averaging)
        self.change_scale(0.01)
        return self.fe_file

    def evolve_relaxing(self, number_of_times: int = 1, steps: int = 1, max_size: float = 0.1) -> io.StringIO:
        """
        Evolve the system a fixed number of steps and perform T1 swaps after a definite number of times

        :param number_of_times: Number of times the evolution plus T1 swaps happen
        :type number_of_times: int
        :param steps: Number of evolution step for all iterations
        :type steps: int
        :param max_size: Maximum size allowed for membranes before a T1 happens
        :type max_size: float
        :return: Current Surface Evolver slate
        :rtype: io.StringIO
        """
        for _ in range(0, number_of_times):
            self.evolve_system(steps)
            self.add_t1_swaps(max_size)
        return self.fe_file

    def save_one_step(self, output_directory: str, file_name: str) -> io.StringIO:
        """
        Add a savepoint to the Surface Evolver slate using the sprintf function

        :param output_directory: Folder to save the file into
        :type output_directory: str
        :param file_name: Name of the file to be saved
        :type file_name: str
        :return: Current Surface Evolver slate
        :rtype: io.StringIO
        """
        self.fe_file.write(f'ff := sprintf "{output_directory}/{file_name}%d.dmp",ii; dump ff; ii+=1; \n')
        return self.fe_file

    def save_many_steps(self, output_directory, file_name, max_steps, time_step=1, averaging=1, max_size=0.1):
        self.fe_file.write(f'while ii < {max_steps} do {{ g {time_step}; V {averaging}; '
                           f't1_edgeswap edge where length < {max_size}; ff := sprintf '
                           f'"{output_directory}/{file_name}%d.dmp",ii; dump ff; ii:=ii+1}}\n')
        return self.fe_file

    def save_fe_file(self, file_name: str) -> bool:
        """
        Save the Surface Evolver slate to disk

        :param file_name:
        :return: Success state of the saving
        :rtype: bool
        """
        self.fe_file.write('q; \n')
        with open(f'{file_name}', mode='w') as f:
            print(self.fe_file.getvalue(), file=f)
        return True

    def change_line_tensions(self, new_tensions: dict) -> io.StringIO:
        """
        Set new densities for the system's  membranes. Setting is done using the dictionary key as membrane id and the
        value as the new tension

        :param new_tensions:
        :return: Current Surface Evolver slate
        :rtype: io.StringIO
        """
        for eid, tension in new_tensions.items():
            self.fe_file.write(f"set edges density {tension} where original == {abs(eid)}; \n")
        return self.fe_file


@dataclass
class SurfaceEvolver3D:
    """Generate Surface Evolver SOAPFILM datafiles for closed 3D cells.

    ``faces`` contains oriented edge ids and ``cells`` contains oriented face
    ids. For every cell, positive or negative face ids must orient each face's
    right-hand normal out of that cell. Shared faces must consequently appear
    with opposite signs in their two adjacent cells.

    ``tolerance`` is dimensionless: face distances/areas and cell volumes are
    checked in locally normalized coordinates. Reported volumes retain the
    original coordinate units cubed.
    """

    vertices: Dict[int, Tuple[float, float, float]]
    edges: Dict[int, Tuple[int, int]]
    faces: Dict[int, List[int]]
    cells: Dict[int, List[int]]
    volume_values: Optional[Dict[int, float]] = None
    face_tensions: Optional[Dict[int, float]] = None
    scale: float = 0.005
    fixed_scale: bool = True
    tolerance: float = 1e-9

    def __post_init__(self):
        if not isfinite(self.scale) or self.scale <= 0:
            raise ValueError("scale must be a positive finite number")
        if not isfinite(self.tolerance) or self.tolerance <= 0:
            raise ValueError("tolerance must be a positive finite number")

        self._face_vertex_ids: Dict[int, List[int]] = {}
        self.geometric_volumes: Dict[int, float] = {}
        self._validate_geometry()

        supplied_volumes = {} if self.volume_values is None else dict(self.volume_values)
        unknown_cells = set(supplied_volumes) - set(self.cells)
        if unknown_cells:
            raise ValueError(f"Volume values reference unknown cells: {sorted(unknown_cells)}")
        self.volume_values = dict(self.geometric_volumes)
        self.volume_values.update(supplied_volumes)
        for cell_id, volume in self.volume_values.items():
            if not isfinite(volume) or volume <= 0:
                raise ValueError(f"Cell {cell_id} target volume must be positive and finite")

        supplied_tensions = {} if self.face_tensions is None else dict(self.face_tensions)
        unknown_faces = set(supplied_tensions) - set(self.faces)
        if unknown_faces:
            raise ValueError(f"Face tensions reference unknown faces: {sorted(unknown_faces)}")
        self.face_tensions = {face_id: 1.0 for face_id in self.faces}
        self.face_tensions.update(supplied_tensions)
        for face_id, tension in self.face_tensions.items():
            if not isfinite(tension) or tension < 0:
                raise ValueError(f"Face {face_id} tension must be non-negative and finite")

        self.fe_file = io.StringIO()

    def generate_fe_file(self) -> io.StringIO:
        """Generate a complete 3D SOAPFILM datafile in memory."""
        self.fe_file = io.StringIO()
        self.fe_file.write("SPACE_DIMENSION 3\n")
        self.fe_file.write("SOAPFILM\n")
        fixed = " FIXED" if self.fixed_scale else ""
        self.fe_file.write(f"SCALE {self._number(self.scale)}{fixed}\n\n")

        self.fe_file.write("vertices\n")
        for vertex_id in sorted(self.vertices):
            coordinates = " ".join(self._number(value) for value in self.vertices[vertex_id])
            self.fe_file.write(f"{vertex_id}   {coordinates}\n")

        self.fe_file.write("\nedges\n")
        for edge_id in sorted(self.edges):
            start, end = self.edges[edge_id]
            self.fe_file.write(f"{edge_id}   {start} {end}\n")

        self.fe_file.write("\nfaces\n")
        for face_id in sorted(self.faces):
            edge_loop = " ".join(str(edge_id) for edge_id in self.faces[face_id])
            tension = self._number(self.face_tensions[face_id])
            self.fe_file.write(f"{face_id}   {edge_loop}   tension {tension}\n")

        self.fe_file.write("\nbodies\n")
        for cell_id in sorted(self.cells):
            face_list = " ".join(str(face_id) for face_id in self.cells[cell_id])
            target = self._number(self.volume_values[cell_id])
            self.fe_file.write(f"{cell_id}   {face_list}   VOLUME {target}\n")

        self.fe_file.write("\nread\n\n")
        self.fe_file.write("autorecalc on\n")
        self.fe_file.write("gravity off\n")
        self.fe_file.write("ii := 0;\n")
        return self.fe_file

    def add_refining_triangulation(self, how_many: int = 1) -> io.StringIO:
        if isinstance(how_many, bool) or not isinstance(how_many, int) or how_many < 1:
            raise ValueError("how_many must be a positive integer")
        self.fe_file.write(f"r {how_many};\n")
        return self.fe_file

    def change_scale(self, new_scale: float) -> io.StringIO:
        if not isfinite(new_scale) or new_scale <= 0:
            raise ValueError("new_scale must be a positive finite number")
        self.fe_file.write(f"scale := {self._number(new_scale)};\n")
        return self.fe_file

    def evolve_system(self, steps: int = 1) -> io.StringIO:
        if isinstance(steps, bool) or not isinstance(steps, int) or steps < 1:
            raise ValueError("steps must be a positive integer")
        self.fe_file.write(f"g {steps};\n")
        return self.fe_file

    def change_face_tensions(self, new_tensions: Dict[int, float]) -> io.StringIO:
        """Append commands that change SOAPFILM surface tensions by face id."""
        for face_id, tension in new_tensions.items():
            if abs(face_id) not in self.faces:
                raise ValueError(f"Unknown face id: {face_id}")
            if not isfinite(tension) or tension < 0:
                raise ValueError("Face tension must be non-negative and finite")
            self.fe_file.write(
                f"set facets tension {self._number(tension)} "
                f"where original == {abs(face_id)};\n"
            )
        return self.fe_file

    def save_one_step(self, output_directory: str, file_name: str) -> io.StringIO:
        self.fe_file.write(
            f'ff := sprintf "{output_directory}/{file_name}%d.dmp",ii; dump ff; ii+=1;\n'
        )
        return self.fe_file

    def save_fe_file(self, file_name: str) -> bool:
        """Write the generated datafile and a final quit command to disk."""
        content = self.fe_file.getvalue()
        if not content:
            raise RuntimeError("generate_fe_file() must be called before saving")
        if not content.rstrip().endswith("q;"):
            content = f"{content}q;\n"
        with open(file_name, mode="w", encoding="utf-8", newline="\n") as output:
            output.write(content)
        return True

    def _validate_geometry(self):
        self._validate_ids(self.vertices, "Vertex")
        self._validate_ids(self.edges, "Edge")
        self._validate_ids(self.faces, "Face")
        self._validate_ids(self.cells, "Cell")

        for vertex_id, coordinates in self.vertices.items():
            if len(coordinates) != 3 or any(not isfinite(value) for value in coordinates):
                raise ValueError(f"Vertex {vertex_id} must have three finite coordinates")

        for edge_id, endpoints in self.edges.items():
            if len(endpoints) != 2 or endpoints[0] == endpoints[1]:
                raise ValueError(f"Edge {edge_id} must join two distinct vertices")
            missing = set(endpoints) - set(self.vertices)
            if missing:
                raise ValueError(f"Edge {edge_id} references unknown vertices: {sorted(missing)}")

        for face_id, edge_ids in self.faces.items():
            vertex_ids = self._ordered_face_vertices(face_id, edge_ids)
            coordinates = [self.vertices[vertex_id] for vertex_id in vertex_ids]
            if not is_planar_polygon_3d(coordinates, tolerance=self.tolerance):
                raise ValueError(f"Face {face_id} is degenerate or non-planar")
            self._face_vertex_ids[face_id] = vertex_ids

        face_incidence: Dict[int, List[int]] = {face_id: [] for face_id in self.faces}
        for cell_id, face_ids in self.cells.items():
            if len(face_ids) < 4:
                raise ValueError(f"Cell {cell_id} needs at least four faces")

            polygons = []
            edge_incidence: Dict[int, List[int]] = {}
            for oriented_face_id in face_ids:
                face_id = abs(oriented_face_id)
                if face_id not in self.faces:
                    raise ValueError(f"Cell {cell_id} references unknown face {oriented_face_id}")
                face_incidence[face_id].append(oriented_face_id)

                vertex_ids = list(self._face_vertex_ids[face_id])
                if oriented_face_id < 0:
                    vertex_ids.reverse()
                polygons.append([self.vertices[vertex_id] for vertex_id in vertex_ids])
                for edge_id in self.faces[face_id]:
                    oriented_edge = edge_id if oriented_face_id > 0 else -edge_id
                    edge_incidence.setdefault(abs(edge_id), []).append(oriented_edge)

            invalid_edges = [edge for edge, uses in edge_incidence.items() if len(uses) != 2]
            if invalid_edges:
                raise ValueError(f"Cell {cell_id} is not a closed two-manifold")
            if any(sum(uses) != 0 for uses in edge_incidence.values()):
                raise ValueError(f"Cell {cell_id} has inconsistent face orientations")

            origin = polygons[0][0]
            length = max(dist(origin, point) for polygon in polygons for point in polygon)
            normalized = [
                [tuple((value - base) / length for value, base in zip(point, origin))
                 for point in polygon]
                for polygon in polygons
            ]
            relative_volume = polyhedron_volume(normalized, signed=True)
            if not isfinite(relative_volume) or relative_volume <= self.tolerance:
                raise ValueError(f"Cell {cell_id} faces are inward or enclose zero volume")
            volume = polyhedron_volume(polygons, signed=True)
            if not isfinite(volume) or volume <= 0:
                raise ValueError(f"Cell {cell_id} volume is outside the finite numeric range")
            self.geometric_volumes[cell_id] = volume

        for face_id, orientations in face_incidence.items():
            if len(orientations) > 2:
                raise ValueError(f"Face {face_id} belongs to more than two cells")
            if len(orientations) == 2 and orientations[0] * orientations[1] > 0:
                raise ValueError(f"Shared face {face_id} must have opposite cell orientations")

    def _ordered_face_vertices(self, face_id: int, edge_ids: List[int]) -> List[int]:
        if len(edge_ids) < 3:
            raise ValueError(f"Face {face_id} needs at least three edges")

        ordered_vertices = []
        for oriented_edge_id in edge_ids:
            edge_id = abs(oriented_edge_id)
            if edge_id not in self.edges:
                raise ValueError(f"Face {face_id} references unknown edge {oriented_edge_id}")
            start, end = self.edges[edge_id]
            if oriented_edge_id < 0:
                start, end = end, start

            if not ordered_vertices:
                ordered_vertices.extend((start, end))
            else:
                if ordered_vertices[-1] != start:
                    raise ValueError(f"Face {face_id} edges do not form an ordered loop")
                ordered_vertices.append(end)

        if ordered_vertices[-1] != ordered_vertices[0]:
            raise ValueError(f"Face {face_id} edge loop is not closed")
        vertex_ids = ordered_vertices[:-1]
        if len(set(vertex_ids)) != len(vertex_ids):
            raise ValueError(f"Face {face_id} repeats a vertex")
        return vertex_ids

    @staticmethod
    def _validate_ids(elements: Dict[int, object], label: str):
        if not elements:
            raise ValueError(f"{label} collection cannot be empty")
        invalid = [element_id for element_id in elements if not isinstance(element_id, int) or element_id <= 0]
        if invalid:
            raise ValueError(f"{label} ids must be positive integers: {invalid}")

    @staticmethod
    def _number(value: float) -> str:
        return format(float(value), ".12g")

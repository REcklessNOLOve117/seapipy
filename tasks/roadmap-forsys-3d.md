# ForSys-informed roadmap for a validated 3D seapipy platform

Date: 2026-12-16 (Asia/Hong_Kong)
Status: direction approved; the first implementation batch is tracked below.
User-selected priority: improve the 3D simulation and validation platform first.
Code baseline: seapipy `9ba9103` on `REcklessNOLOve117/seapipy:main`.

## Active implementation batch

The approved execution order is roadmap -> CI baseline -> scale-aware tolerances. Each is a separate issue, commit, and PR targeting this fork's main branch. Remaining roadmap packages stay planned until selected.

| Slice | Issue | Acceptance evidence |
| --- | --- | --- |
| Roadmap and CI/CD plan | [#11](https://github.com/REcklessNOLOve117/seapipy/issues/11) | Reviewed sources, work-package links/dependencies, and documentation checks |
| CI baseline | [#12](https://github.com/REcklessNOLOve117/seapipy/issues/12) | Real PR/main/manual runs, mandatory engine execution, clean wheel install, red/green gate check |
| Scale-aware tolerances | [#13](https://github.com/REcklessNOLOve117/seapipy/issues/13) | Failing regressions first, correct scaled geometry, existing rejection behavior and CI passing |

Roadmap [PR #14](https://github.com/REcklessNOLOve117/seapipy/pull/14) and CI [PR #15](https://github.com/REcklessNOLOve117/seapipy/pull/15) are merged. The CI acceptance record is in [ci-cd-plan.md](ci-cd-plan.md). The tolerance slice implements local, dimensionless geometry validation and adds scaled-shape regressions; full convergence/state/pressure work in R03-R06 remains planned.

## Objective

Make seapipy produce reproducible 3D tissue simulations with inspectable geometry, known mechanical parameters, engine-computed pressures, and explicit numerical validity checks. A successful run should produce a dataset another researcher can evaluate, rather than only an Evolver input file or a successful process exit code.

First release target: a reliable, fixed-topology 3D simulator and benchmark dataset generator. A new 3D inference solver is a separate research effort.

## Sources reviewed and implications

1. [Borges et al., ForSys, iScience 28, 113685 (2025)](https://doi.org/10.1016/j.isci.2025.113685), [open article](https://pmc.ncbi.nlm.nih.gov/articles/PMC12556342/). This is the published version of the 2024 preprint currently cited in our README. Its synthetic validation uses seapipy and Surface Evolver with known stress patterns; static and dynamic inference are evaluated against those truths. The four pattern families are horizontal/vertical furrows, a radial pattern, and random tensions. The reported method uses 2D tissue geometry; 3D/4D inference is identified as future work.
2. [Borges et al., STAR Protocols 7, 104595 (2026)](https://doi.org/10.1016/j.xpro.2026.104595), [open protocol](https://pmc.ncbi.nlm.nih.gov/articles/PMC13226890/). The synthetic-data workflow imports Evolver dumps, supplies frame time, and loads ground-truth tensions. Tracking, segmentation quality, and dynamic scale calibration are explicit parts of the workflow.
3. [ForSys Evolver reader](https://github.com/borgesaugusto/forsys/blob/main/forsys/surface_evolver.py), inspected blob `d31660843310c7d5885de060760c2ff1366fbf91`. It constructs 2D vertices from x/y, reads edge densities, and interprets polygon faces as cells. It is not a reader for our 3D bodies and facet tensions.
4. [ForSys frame model](https://github.com/borgesaugusto/forsys/blob/main/forsys/frames.py), inspected blob `a489005c0fa1267fab2ed744737a49bd52780f95`. It retains frame time and ground truths and groups numerical edges into logical interfaces. This motivates separating biological entities from numerical mesh elements in our output.
5. [Surface Evolver iteration documentation](https://kenbrakke.com/evolver/html/iterate.htm). Evolution uses constrained gradient descent. Interpretation of iteration count/scale as a dynamical time variable requires a defined mobility and integration model; physical seconds do not follow from the number of `g` iterations alone.

Our engineering conclusions below are proposed work, not results established by the paper. We have not reproduced the paper's numerical performance or biological findings.

## Current capabilities and gaps

| Capability | Present state | Consequence |
| --- | --- | --- |
| Geometry | Planar 3D shoelace area, signed volume, input checks | Adequate for initial planar polyhedral input; evolved curved interfaces need mesh-aware measurements. |
| Topology | Cuboid grid and custom oriented face-loop builder | Supports controlled examples; no bounded 3D Voronoi generator or 3D reconnection workflow. |
| Export | SOAPFILM input, volume constraints, facet tensions, refinement/evolution commands | Can prescribe and run models, but cannot read a complete trajectory back into a public 3D state model. |
| Runner | `command.run_evolver` returns success and discards stdout | No structured diagnostics, timeout contract, or numerical result object. |
| Validation | 64 tests passed at the earlier integration checkpoint, including three real-engine smoke cases | The tracked engine tests do not yet assert numerical energy/volume evolution. |
| Numerical prototype | `.tools/test_evolver_physics_demo.py`: three real-engine numerical checks passed in this chat | Useful starting evidence; ignored prototype is not an enforced project test. |
| CI | Existing workflow files; latest inspection returned no runs | Engine-based required checks remain to be demonstrated. |
| Ground truth | Input tensions and target volumes are available | Engine pressure, deformed geometry, interface lineage, and run provenance are not packaged together. |
| ForSys compatibility | Existing upstream reader is 2D | Use a 2D adapter/control; do not silently flatten 3D geometry into that interface. |

## Scientific contract

### Mechanics and observables

The initial supported 3D model has isotropic surface energy

`E = sum_over_unique_interfaces(gamma_f * A_f)`, with one contribution per physical interface,

and prescribed cell volumes. Numerical facets belonging to an interface contribute their own areas to that interface. Record whether external interfaces are included and which boundary conditions are active.

- 3D surface tension, 2D line tension, pressure, and continuum stress tensors are distinct quantities. Record units or explicit nondimensionalization; do not use a generic untyped `stress` field for all four.
- Target volume is an input constraint. Cell pressure is an engine-computed constraint multiplier under that setup. Export actual volume, target volume, and pressure separately. Pressure-controlled models require their own contract.
- Record pressure sign and reference conventions. Compare pressure differences or the same declared gauge when validating inference.
- A cuboid grid is a test geometry. It does not establish an equilibrated foam-like tissue or valid topology changes during relaxation.
- Validate open/invalid topology before running; detect collapsed elements or invalid states after running. Edge pairing alone does not prove absence of all self-intersections or vertex-link defects.

### Geometry after evolution

Retain two levels of identity: `cell_id`/`interface_id` for physical entities and `mesh_vertex_id`/`facet_id` for numerical elements. Refinement must retain a verifiable parent/interface mapping.

Our generalized shoelace helper remains appropriate for a simple planar polygon and for individual triangles. After evolution, one original interface can be a curved triangulated patch. Its scalar area is the **sum of triangle areas**, not the norm of the sum of their oriented area vectors. Do not force a curved interface through a single planar polygon representation.

### Time

Initially export `frame_index`, `iteration`, `scale`, and `time_kind=optimizer`. Record remeshing and any vertex averaging as events. Do not infer velocities by matching arbitrary mesh vertex IDs across refinement.

Only use `time_kind=nondimensional_dynamics` after specifying and validating mobility, constraint projection, the integration step, and sampling. Report physical time only after documenting the conversion/calibration. ForSys dynamic comparisons are gated on this work; its 2D scale parameter is not automatically transferable to 3D.

### Reproducibility

Every run stores its seed, initial geometry/configuration hashes, code and engine versions, complete command schedule, boundary conditions, units, exit status, diagnostics, and output schema version. Truth and observed/noisy geometry are separate datasets.

### Numerical tolerances and convergence

Use a local characteristic length with dimensionless relative geometry checks. The original writer compared one absolute `tolerance` with quantities of different dimensions: a unit cube passed while a valid cube of side `1e-4` (volume `1e-12`) was rejected. The #13 fix normalizes faces and cells before validation, preserving returned areas/volumes in the original units. Regression cases span scales `1e-8` through `1e8`; small and large exported cubes are also checked by the real engine. Application-specific absolute resolution policies remain a separate concern.

Separate `execution_success`, `state_valid`, and `converged` in the run result. Reaching a requested iteration count only establishes that the iteration budget was consumed. Define and record volume residuals, a fixed-mesh energy-change window, and an appropriate constrained stationarity measure when supported. An exhausted budget may yield useful valid snapshots but must not be labeled as an equilibrated endpoint.

### Minimal dataset contract

Before the public state reader is implemented, freeze a small `schema_version=1` contract: dimension, units/nondimensionalization, mesh/logical entity IDs and orientations, frame/iteration/time kind, interface tensions, actual/target cell volumes, engine pressures with sign/reference conventions, parameter-change events, validity/convergence status, and provenance. Missing pressure, unsupported lineage, and unavailable physical time must be explicit rather than filled with zero. Evolve this through fixtures and versioned compatibility notes.

## Capability map

| Module ID | Responsibility | Depends on |
| --- | --- | --- |
| engine-runner | Execute Evolver with bounded runtime and preserved diagnostics | Existing exporter |
| simulation-state | Read structured geometry, mechanics, and mesh lineage | engine-runner |
| physics-validation | Check independent geometric and mechanical references | simulation-state |
| scenario-library | Generate controlled seeded spatial/parameter patterns | simulation-state, physics-validation |
| inference-benchmark | Compare simulator truth with an optional inference adapter | scenario-library |
| observation-model | Produce controlled noisy/partial observations | scenario-library |
| dynamic-validation | Establish time/mobility semantics and temporal benchmarks | physics-validation, scenario-library |

Build the main path in order: engine-runner -> simulation-state -> physics-validation -> scenario-library. An initial CI installation/smoke job belongs to engine-runner; promote numerical checks as soon as their state measurements are available. Observation and inference evaluation consume the same truth schema rather than maintaining independent formats.

## Milestones and exit criteria

### M0: Reliable engine execution and an enforced CI baseline

Deliver a structured runner with timeout, captured output, working-directory isolation, executable/version reporting, and explicit failure results. Preserve compatibility with the current 2D entry point through an additive API.

Exit criteria:

1. Unit cube, two-cell model, and tetrahedron load/refine/evolve on the pinned engine; missing engine and invalid input fail in the dedicated engine job.
2. PR/main/manual CI triggers produce real run records; syntax, tests, engine smoke, and wheel/sdist checks pass before enabling required checks on main. Bootstrap existing tests before the runner refactor rather than waiting for R01 to ship.
3. Failed runs retain `.fe`, logs, configuration, and engine version as downloadable artifacts. A timeout or parser error cannot be reported as success.

### M1: Complete state and ground-truth export

Deliver a reader or instrumented exporter for vertices, numerical facets, logical interfaces, bodies, orientations, actual areas/volumes, target volumes, surface tensions, and engine pressures. Start with pinned engine output plus a small versioned structured export; do not attempt a general parser for every Evolver feature.

Exit criteria:

1. Loading and exporting an undeformed cuboid/tetrahedron preserves coordinates, IDs, adjacency, area, and signed volume; engine pressures are finite and separate from target volumes.
2. One refinement and subsequent tension change reach exactly the intended logical interface and its descendants, including after save/reload.
3. A multi-frame run can be read without mistaking the triangulation for new cells. Unsupported syntax or missing lineage fails explicitly.

### M2: Numerical and mechanical validation

Move the numerical prototype into maintained tests using the structured state API. Add checks independent of the writer's own geometry calculations.

Exit criteria:

1. For the normalized short-run fixtures, actual volumes satisfy `rtol=1e-6, atol=1e-9`, energies/coordinates/pressures are finite, and selected feasible non-equilibrium fixtures move and lower energy over the fixed-mesh comparison interval.
2. A single free cell with uniform surface tension approaches the fixed-volume sphere reference as resolution/convergence improve. Check area against `A=(36*pi)^(1/3)*V^(2/3)` and pressure difference against `2*gamma/R`, with documented sign and discretization errors. Establish tolerances from a mesh-convergence study before making the sphere case a required check.
3. Validate translation/rotation invariance, geometric rescaling with dimension-aware tolerances, shared-interface counting, tension scaling, and the distinction between scalar surface area and area-vector norm on a curved patch. Reject collapsed/invalid outputs rather than returning apparently valid datasets. Declare which endpoints are converged and which are valid budget-limited states.

Do not require strict energy decrease at every constraint-restoration step. Measure comparisons on a fixed mesh with unchanged parameters and satisfied initial constraints; record interventions separately.

### M3: Controlled 3D benchmark scenarios

Build deterministic cases on validated geometry: uniform tensions, an axis-aligned high-tension band, a radial region, and heterogeneous/random interface tensions. These are proposed 3D benchmark analogues, not a claim that the paper validated them in 3D.

Exit criteria:

1. The same seed/config produces the same initial geometry and parameter field, with complete run metadata. Use unit/interface selections independent of incidental triangulation order.
2. Every case exports a multi-frame truth dataset and a numerical quality report. Use at least five independent seeds per family for development and a larger held-out set for release; fix the evaluation seed list before measuring results.
3. Boundary conditions are explicit. Benchmark reports separate imposed parameters from measured response and distinguish unsupported topology-changing cases from valid fixed-topology runs.

M0-M3 define the first useful platform release. A researcher should be able to generate, run, inspect, and validate a controlled 3D dataset without editing raw Evolver files.

### M4: Inference-facing datasets and a 2D ForSys control

Deliver an optional 2D bridge for existing ForSys and a dimension-explicit 3D export for future consumers. Reproduce a small synthetic 2D workflow as an interoperability control, preserving edge densities, pressure conventions, and original case metadata. Full numerical replication of the paper remains a separate, recorded experiment.

Exit criteria:

1. Pin the ForSys version; its 2D example accepts our 2D outputs, and the adapter rejects 3D inputs without projecting or dropping z.
2. Compare mean-normalized tension and gauge-aligned pressure with IDs matched explicitly. Report MAE/NRMSE and correlation; use MAPE only with declared handling for near-zero truth. Store per-case and per-seed results, not only aggregate plots.
3. If dynamic inference is evaluated, first pass M6's time-model gate. Calibrate parameters on a separate set; do not optimize a scale parameter on the reported test trajectories.

### M5: Irregular tissues and controlled observation errors

Extend beyond cuboids using bounded, seeded 3D Voronoi cells or a documented imported polyhedral mesh format. Add controlled perturbations to observations while retaining the original truth.

Exit criteria:

1. Cells are closed and consistently oriented, shared interfaces are matched, and cell volumes fill the declared bounded domain within tolerance. No sliver/degenerate case is silently discarded.
2. Observation tests independently vary coordinate noise, spatial resolution, temporal subsampling, missing interfaces, and tracking mismatches. They do not modify the underlying truth or simulator mechanics.
3. Export per-condition validity and failure rates plus inference metrics where an appropriate consumer exists. A 2D image slice is labeled as an observation of a 3D model, not a direct 3D pressure/tension inference ground truth with an assumed one-to-one mapping.

### M6: Validated temporal mechanics (research gate)

Establish a justified overdamped dynamical interpretation and separate that from numerical minimization. This milestone can begin after M2, but no dynamic-inference claim is released before its exit criteria pass.

Exit criteria:

1. Document the mobility/drag law, boundary conditions, constraint treatment, units, and time conversion. Demonstrate numerical trajectory convergence under step-size reduction for at least one independently interpretable case.
2. Retain logical junction/interface identity through the compared interval; refinement-created vertices and explicit remeshing events are excluded or handled by a declared correspondence rule.
3. A prescribed tension perturbation generates a reproducible response and relaxation trajectory; evaluate temporal sampling and tracking errors on held-out scenarios. Label any uncalibrated result as numerical/nondimensional time.

## Proposed issue/PR packages

These are candidate slices for a future implementation pass, not newly opened GitHub issues. Each carries the linked milestone's acceptance criteria; dependencies below identify merge order. Prefer implementation plus relevant tests in the same PR.

| Work ID | Scope | Dependencies | Primary verification |
| --- | --- | --- | --- |
| R01 | Structured engine runner and diagnostics | None | Successful, invalid-file, missing-engine, and timeout subprocess cases |
| R02 | Bootstrap CI, dedicated engine job, and build artifacts | None; extend after R01 | Successful manual/PR/main runs; engine absence fails; installed-wheel smoke |
| R03 | Versioned snapshot schema and pinned dump/measurement reader | R01 | Cuboid/tetrahedron round-trip and malformed input rejection |
| R04 | Logical interface IDs and refinement/tension lineage | R03 | Refine, change tension, save, reload; all descendant facets agree |
| R05 | Numerical contract, scale-aware tolerances, convergence, and physical regressions | R03, R04 | Normalized fixtures plus scaled-cube regression; finite mechanics, volume bounds, explicit endpoint status |
| R06 | Analytical pressure/area and mesh-convergence benchmark | R05 | Sphere reference, pressure sign, rotation and tension scaling |
| R07 | Seeded 3D patterns and parameter schedules | R04, R05 | Reproducible initial fields, actual tension updates, valid outputs |
| R08 | Multi-frame truth export and CLI/report | R03, R07 | One command produces config, frames, lineage, diagnostics, summary |
| R09 | Optional pinned ForSys 2D adapter and static benchmark | R05, R08 | Known 2D cases; dimension rejection; normalized truth comparison |
| R10 | Bounded irregular 3D topology | R05 | Domain volume closure, manifold checks, shared-face identity |
| R11 | Controlled observation perturbations and robustness report | R08; R10 for irregular cases | Clean truth remains unchanged; independent seeded noise controls |
| R12 | Overdamped time-model specification and dynamical benchmark | R05, R08 | Step-size convergence, mobility/time metadata, perturbation response |
| R13 | Checkpoint/restart and parameter-schedule continuity | R04, R08 | Continuous and split fixed-step runs agree within declared tolerances; pending parameter changes occur exactly once |
| R14 | Verified package release to GitHub Releases | R02, R05 | Tag/version/source checks, clean-environment wheel test, artifact hashes, explicit validation status |

R10 and R12 require a separate scoped design review before implementation; geometry robustness and the dynamical model have scientific choices not resolved by this roadmap.

## First implementation batch

First record the model, minimal dataset schema, and tolerance/status definitions in the corresponding work packages. Bootstrap R02 against current behavior, then implement R01 -> R03 -> R04 -> R05. This closes the largest present gap: reliable execution with readable, trustworthy mechanical outputs. Promote the already-run numerical demo into R05; do not count an ignored prototype as a CI gate. An isolated scale-tolerance fix can ship earlier with a failing regression test.

Then complete R06-R08 for the first useful controlled 3D dataset release. R13 establishes restart semantics before long benchmark sweeps; R14 publishes verified artifacts. R09 is an interoperability check using the existing 2D model, so it does not block generating 3D truth datasets. R10-R12 extend scope only after the core measurements are trustworthy.

## CI/CD and release readiness

Follow the [CI/CD implementation plan](ci-cd-plan.md). CI and CD are distinct work packages: run and enforce existing tests first, add numeric gates as their measurements become maintained, and publish only validated versioned artifacts. Initial CD publishes wheel/sdist plus hashes to this fork's GitHub Releases. PyPI publishing requires an explicit package name/ownership decision and separate publisher configuration.

For release qualification, test the built wheel in a fresh environment outside the source checkout. Preserve a reproducible scientific benchmark environment with pinned dependencies and a version/checksum-pinned Evolver distribution; test declared dependency compatibility separately. Do not make the consumer library's broad dependency ranges serve as the benchmark environment lock.

Checkpoint/restart validation compares a continuous fixed-step schedule against the same schedule split by save/reload. Verify topology/interface lineage, tensions, pressure/volume observables, and pending event execution. Record acceptable floating-point differences and unsupported solver modes; saving a dump alone does not establish restart equivalence.

Freeze benchmark inputs, held-out seeds, metrics, and tolerances before reporting performance. Do not tune time scale, noise settings, convergence thresholds, or inference parameters on the reported evaluation set. Keep a small public reference dataset and a command that regenerates its report; large data stays in versioned release artifacts with manifests and licensing/provenance.

## Deferred capabilities

- Full 3D force/stress inference: requires its own equations, boundary assumptions, identifiability analysis, pressure gauge, and validation suite.
- 3D T1/T2 reconnections, cell division, extrusion: need event-specific topology and truth/lineage rules; the current 2D helper is not a 3D implementation.
- General anisotropic/active membrane mechanics, realistic cortex/adhesion separation, and physical stress tensors: require explicit model definitions and independent validation.
- Raw-image 3D segmentation, neural inference, Fiji integration, and a GUI: use an established truth/observation interface first.
- PyPI publication and large parameter sweeps: follow a reliable CI/numerical baseline, validated release artifacts, and a small reference dataset.

## Completion definition for the first platform release

A fresh environment can run a controlled 3D case and obtain a versioned dataset containing the mesh and logical topology, surface tensions, actual/target volumes, engine pressures, numerical-time metadata, and complete provenance. The dataset passes required numerical checks in real-engine CI and can be inspected independently of the writer. Repeating a seed/config reproduces the initial conditions and agrees on reported observables within documented tolerances.

## Remaining decisions

- Default external boundary conditions for multi-cell benchmark tissues: free, pinned container, or another explicitly specified constraint.
- Supported engine versions and first required runner OS; start from the locally validated 2.70 fixture set and expand with evidence.
- Actual pressure sign/gauge conventions after checking engine output and analytical benchmarks.
- Bounded Voronoi implementation/library choice after numerical geometry review.
- Whether and when a physical-time calibration is needed; numerical snapshots alone remain useful for static benchmarking.

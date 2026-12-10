# 3D tissue modeling integration plan

Source: [`feature-3d-surface-evolver`](https://github.com/REcklessNOLOve117/seapipy/tree/feature-3d-surface-evolver), commit `221c5e0`.
Target: `REcklessNOLOve117/seapipy:main`. Tasks are tracked in GitHub Issues.

## Scope and decisions

Integrate the source branch through five focused PRs, preserving the existing 2D API and source branch. Each PR contains its implementation and relevant tests, and merges into the fork before the next dependent PR. Use `codex/` branches and link each PR to its issue. No upstream changes or package release are required.

The 3D representation is an oriented polyhedral complex: shared vertices and edges, planar polygon faces, and closed bodies. Regular cuboid grids and caller-supplied polyhedral face loops are supported. Curved faces, periodic boundaries, and automatic 3D Voronoi generation are outside this change.

## Ordered issue index

1. [#1 Stable geometry and 2D winding compatibility](https://github.com/REcklessNOLOve117/seapipy/issues/1): shoelace areas, signed polyhedral volume, input checks, large-coordinate regression tests. No dependencies.
2. [#2 Shared 3D lattice topology](https://github.com/REcklessNOLOve117/seapipy/issues/2): regular cuboids and arbitrary face-loop builder; depends on #1.
3. [#3 3D SOAPFILM generation and validation](https://github.com/REcklessNOLOve117/seapipy/issues/3): writer, target volumes, tensions, command helpers, topology validation; depends on #1 and #2.
4. [#4 Real Surface Evolver integration](https://github.com/REcklessNOLOve117/seapipy/issues/4): optional engine discovery and end-to-end loading/refinement/evolution; depends on #3.
5. [#5 Documentation and runnable example](https://github.com/REcklessNOLOve117/seapipy/issues/5): user workflow, supported geometry, testing instructions; depends on #2 through #4.

## Verification checkpoints

- After #1 and #2: focused and full `python -m pytest --doctest-modules seapipy tests -q`, syntax lint, and unchanged 2D winding behavior.
- After #3: reject locally reversed faces and open cells; verify custom tetrahedron, translated cuboids, target volumes, tensions, and saved files.
- After #4 and #5: run all tests with the official portable Surface Evolver 2.70, execute the example and load its output, build wheel and sdist, and wait for each PR's GitHub checks before merge.
- Review each diff for correctness, readability, architecture, security, and performance before merge. Record the actual checks in the PR body.

## Risks and mitigations

| Risk | Mitigation |
| --- | --- |
| Large-coordinate cancellation | Compute areas and volumes relative to a local origin and test translated shapes. |
| Closed but inconsistently oriented cells | Require paired, oppositely directed edges within each body, with regression tests. |
| Optional external engine hides integration failures | Install the official portable engine locally and run the integration cases without skips. |
| Source branch mixed concerns | Restore only the files for the current slice, without rewriting the source branch. |

## Completion record

Issue and PR state in GitHub is the authoritative task status. This document records the implementation order and verification contract; it does not duplicate the issue checklists.

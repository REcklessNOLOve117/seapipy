# CI/CD implementation plan for the seapipy fork

Date: 2026-12-16 (Asia/Hong_Kong)
Status: CI baseline implemented and merged in [PR #15](https://github.com/REcklessNOLOve117/seapipy/pull/15), closing [#12](https://github.com/REcklessNOLOve117/seapipy/issues/12). PR, normal manual, and main runs pass; the negative probe fails as intended. Release automation remains planned.
Target repository: `REcklessNOLOve117/seapipy`, default branch `main`.
Roadmap: [ForSys-informed 3D platform roadmap](roadmap-forsys-3d.md), work packages R02 and R14.

## Preimplementation evidence

- `.github/workflows/python-app.yml` triggers on PRs and main pushes, installs the package, runs flake8/pytest, and attempts Codecov upload. It has no manual trigger or package-build gate, includes an unrelated `--cov=com`, and does not install Evolver.
- The dedicated engine tests currently skip when the executable is absent. This is useful locally but insufficient for a required engine CI job.
- Latest remote inspection returned enabled/active workflows but no run records. The root cause is not established. A successful remote run is an acceptance criterion, not an assumption.
- `.github/workflows/python-publish.yml` currently attempts PyPI upload when a Release is published. The fork's package name remains `seapipy`; no independent PyPI project ownership is established by this plan.

## Stage 1: Bootstrap CI against existing behavior (R02)

Preserve PR/main triggers and add `workflow_dispatch` on the default branch. Use explicit stable job names suitable for required checks. Keep ordinary test/build jobs read-only; publishing permissions belong only to the release job. Do not change the repository-wide Actions allow policy to debug missing runs.

| Job | Initial environment | Required work | Evidence |
| --- | --- | --- | --- |
| `lint` | Ubuntu, Python 3.12 | Existing syntax/undefined-name gate; report broader style findings separately | Lint result |
| `unit` | Ubuntu, declared Python 3.9-3.12 matrix | Install test extras; run maintained non-engine tests/doctests; remove unrelated coverage target | JUnit and coverage artifacts |
| `build` | Ubuntu, Python 3.12 | Build wheel/sdist; validate metadata; install and exercise the wheel in a separate clean environment outside the checkout | Distribution files, hashes, installation smoke |
| `evolver` | Windows, Python 3.12 initially | Install a version/checksum-pinned official portable engine; set and verify an absolute `EVOLVER_EXECUTABLE`; run the maintained engine tests with an explicit no-skip contract | Engine version/checksum, case results, input files and logs on failure |

Windows is the first real-engine target because that engine distribution has already been exercised locally. Python support still includes 3.9 in package metadata, so either test it or make an explicit compatibility change; do not drop it to avoid a failing dependency resolution. Expand OS/engine coverage only with verified installation and reference results.

Implementation details:

- Mark engine tests explicitly. Keep local engine absence optional; in the dedicated CI job, absence, invalid configured path, or an unexpectedly skipped selected engine case is a failure.
- Scope tests to maintained project directories; do not accidentally collect `.tools` prototypes or environments.
- Make the built-wheel smoke import from the installed distribution, with the source checkout absent from `sys.path`. This detects missing packaged files hidden by editable/source imports.
- Pin scientific benchmark dependencies and engine bytes in versioned setup metadata. Check downloaded bytes before running. Record how dependencies and hashes are updated.
- Cache dependencies using keys derived from the relevant dependency/configuration files. Do not make cached binaries override a checksum/version check.
- Upload failure artifacts even if tests fail. Store `.fe`, logs, engine/configuration metadata, and intermediate snapshots when relevant.
- Codecov is reporting, separate from whether pytest and numerical checks pass. Apply any coverage threshold explicitly after establishing the intended baseline; do not silently add a permissive fallback or disable a failing check.
- Pin verified Action revisions during implementation and review their required permissions/runtime compatibility. PR code does not need publishing credentials.

### Trigger diagnosis and branch protection

1. Merge the reviewed bootstrap workflow, then manually dispatch it from `main`.
2. Require an actual run URL and complete job results. If dispatch fails or no run is created, inspect that specific response and repository/account restrictions rather than repeatedly toggling settings.
3. Dispatch the CI branch with `failure_probe=true`, verify its temporary failing assertion makes `unit (3.12)` and `CI gate` fail, then verify a normal run on the final PR revision succeeds before merge.
4. After successful runs, configure main to require the stable check names and normal PR review policy appropriate to the project.

## Stage 2: Promote scientific numerical checks (R05/R06)

The initial smoke suite is an execution baseline. Extend it with maintained measurements for the normalized cube/cuboid, two-cell, and tetrahedron cases. Require actual/target volume agreement, finite energy/coordinates/pressure, expected logical cells, valid interface lineage, and a declared response for non-equilibrium fixtures.

Add the scaled-cube tolerance regression. Freeze comparison windows and units. Keep a fixed-step short test bounded; classify budget exhaustion separately from an equilibrated endpoint.

Run expensive mesh-convergence/reference experiments separately from the fast PR suite. Make a small, stable reference check required only after selecting its tolerances from documented measurements. Retain the full convergence report for releases that make scientific validation claims.

## Stage 3: Verified release artifacts (R14)

Initial publication target: GitHub Releases in this fork. Keep PyPI disabled until the package/project ownership decision is explicit. The old inherited publishing workflow must be replaced or gated as part of implementation so it cannot also publish unexpectedly.

Release sequence:

1. Resolve the release tag to its exact commit and require it to be reachable from the intended main history.
2. Check tag version against package metadata and select the documented validation environment.
3. Run required validation on that exact revision, then build wheel/sdist.
4. Verify the built distributions and install/test the wheel in a fresh environment outside the checkout.
5. Publish those exact verified bytes, with SHA-256 checksums, source revision, engine/environment manifest, and validation summary. Do not rebuild an untested second copy in the upload job.
6. Include schema and compatibility notes. Mark release candidates or validation-incomplete outputs accordingly; do not label a successful package build as scientific validation.

Allow `contents: write` only where required to attach release files; ordinary CI uses read access. If PyPI is later chosen, configure a separately scoped Trusted Publisher and grant `id-token: write` only to that publishing job. No long-lived PyPI token is needed for Trusted Publishing.

Recover from a bad release by retaining immutable source/data checksums and publishing a corrected version with clear supersession notes. Do not overwrite a tag or silently replace scientific reference data.

## Acceptance checklist

- [x] Manual, PR, and main triggers have real successful run records.
- [x] A deliberately failing test produces a failed required check.
- [x] The engine job cannot pass by skipping its selected tests.
- [x] A built wheel installs and runs outside the source checkout.
- [x] Engine inputs/logs and configuration/version metadata are retained as diagnostic artifacts.
- [x] Supported Python versions and the pinned reference engine/archive are explicit; a fully locked scientific benchmark environment remains later work.
- [ ] R14: A release is tied to an exact validated revision and publishes the same tested distribution bytes.
- [ ] R14: Replace/gate the inherited PyPI path when implementing the fork's release workflow.

## Accepted CI evidence

- [PR run on the final CI revision](https://github.com/REcklessNOLOve117/seapipy/actions/runs/49729449993): lint, Python 3.9-3.12, build/install, engine, and aggregate gate all succeeded.
- [Normal manual run](https://github.com/REcklessNOLOve117/seapipy/actions/runs/49729636147): every job succeeded.
- [Merged main push](https://github.com/REcklessNOLOve117/seapipy/actions/runs/49729968441): every job succeeded.
- [Intentional failure probe](https://github.com/REcklessNOLOve117/seapipy/actions/runs/49729269860): the temporary assertion failed `unit (3.12)` and `CI gate`; all other jobs succeeded.
- Main requires `CI gate` from the GitHub Actions app, with up-to-date branches and administrator enforcement. Force pushes and deletion are disabled.
- The compatibility matrix is pinned to Ubuntu 22.04: Ubuntu latest resolved to 26.04 and had no setup-python 3.9 distribution during the initial run.

## Primary documentation

- [Manual workflow execution](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/manually-run-a-workflow)
- [Required status check troubleshooting](https://docs.github.com/en/pull-requests/how-tos/merge-and-close-pull-requests/troubleshooting-required-status-checks)
- [Release workflow events](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#release)
- [PyPI Trusted Publishing](https://docs.pypi.org/trusted-publishers/using-a-publisher/)

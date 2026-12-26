# docs/ — skyfall (SILVA) documentation

[Package maintenance](package-maintenance.md) covers dependency and release records.

Agent- and human-facing documentation for the **skyfall** mission package
(film: Skyfall, 2012 · codename **SILVA**), one film package in the PROJECT
BOND suite. This directory explains how the package is built, how to work
inside it safely, and why its tests are shaped the way they are. It does not
duplicate the manuscript: `docs/manuscript/` is the scientific write-up, `docs/` is
the engineering contract.

## What is here

| File | Read it when |
| --- | --- |
| `README.md` (this file) | You want the map and the commands. |
| `agent_instructions.md` | Before you modify anything — hard constraints, verification checklist, and the traps this package has already fallen into. |
| `architecture.md` | You need the module-by-module layout, the dependency direction, and exactly how `mission.py` satisfies the frozen `bond_api` `MissionProvider`. |
| `testing_philosophy.md` | You are adding or changing a test, or wondering why a passing suite is not the same as a correct one. |
| `AGENTS.md` | You want the one-screen constraint summary. |

## Related documents outside this directory

| Path | Contents |
| --- | --- |
| `../README.md` | Package overview, module table, reproducible outcomes. |
| `../AGENTS.md` | Package identity, threat-surface descriptions, protocol integration. |
| `../TODO.md` | Remaining work and declared-but-unbound integration points. |
| `manuscript/` | The scientific write-up; every metric token-injected. |
| `../src/AGENTS.md`, `../tests/AGENTS.md`, `../scripts/AGENTS.md` | Per-directory rules. |

## The package in one paragraph

Skyfall (2012) dramatizes one adversary reaching MI6's deepest systems through
a chain of aging, poorly-segmented connections, exfiltrating the NATO agent
list, and forcing a final confrontation at the Skyfall estate. This package
turns that narrative into six well-posed, deterministic computational problems
— intrusion-path enumeration, traffic change-point detection, max-flow/min-cut
severance, legacy exposure auditing, patch scheduling, and choke-point defense
planning — each with a real algorithm, real fixed data, and no randomness.

## Commands

```bash
cd bond-skyfall
uv sync --extra dev

# Gates. All three must pass before any claim of "done".
uv run pytest tests/ --cov=src --cov-fail-under=90
uv run ruff check src/ scripts/ tests/ && uv run ruff format --check src/ scripts/ tests/
uv run mypy src/ scripts/

# Run the mission.
uv run python scripts/run_mission.py all --json
uv run python scripts/00_preflight.py skyfall

# Regenerate manuscript tokens, the resolved section tree, and both figures.
uv run python scripts/z_generate_manuscript_variables.py
```

`uv` cannot write its cache under a restrictive sandbox. A `Failed to
initialize cache` error is an environment restriction, not a package failure —
re-run with the sandbox disabled.

## Standalone clones

`uv sync --extra dev` works in a standalone clone: `[tool.uv.sources]` points
`bond-api` at the vendored copy under `vendor/bond-api`, whose bytes are recorded
in `vendor/bond-api/PROVENANCE.json` and checked by `scripts/vendor.py`. Before
the vendoring it resolved through an absolute suite path, and the fallback was a
plain virtualenv with `src` on `PYTHONPATH`; `TODO.md` holds that history.

`ruff check` no longer reads the suite root's rule selection either: this
package's own `[tool.ruff]` table is the nearest configuration, and ruff does not
merge a parent's, so the lint gate runs on ruff's defaults in a clone and in the
suite alike. The measured consequence and the checker exception are in `TODO.md`
V5.

## Repository

This is a published package: canonical remote
`https://github.com/docxology/bond-skyfall`, branch `main`. Commit inside this
package only.

## Repository standard

- [Documentation index](documentation-index.md) — index of standard and existing documents
- [Repository standard](repository-standard.md) — the docxology public-repository standard
- [Verification](verification.md) — reproducible commands and evidence
- Guides: [getting started](guides/getting-started.md), [testing](guides/testing.md), [manuscript rendering](guides/manuscript-rendering.md), [versioning and releases](guides/versioning-and-releases.md)


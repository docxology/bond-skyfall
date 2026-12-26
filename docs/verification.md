# Verification — bond-skyfall

These commands run from a clean checkout and prove the repository-standard and
repository-specific surfaces without network access (install the stack
dependencies first as described in the README or `docs/guides/getting-started.md`).

## Commands and what they prove

```bash
uv run pytest tests/ --cov=src --cov-fail-under=90
python scripts/check_versioning.py --root .
python scripts/render_manuscript.py --root . --validate-only
python scripts/build_api_docs.py --check
python -m pytest --noconftest tests/test_repository_standard.py -q
```

| Surface | Verified by |
| --- | --- |
| Repository tests | `uv run pytest tests/ --cov=src --cov-fail-under=90` |
| uv run ruff check src/ scripts/ tests/ | Additional repository gate (see `docs/guides/testing.md`) |
| uv run mypy src/ scripts/ | Additional repository gate (see `docs/guides/testing.md`) |
| uv run python scripts/00_preflight.py skyfall | Additional repository gate (see `docs/guides/testing.md`) |
| Versioning | `python scripts/check_versioning.py --root .` — version matches `pyproject.toml`, `CITATION.cff`, `CHANGELOG.md`, manuscript `paper.version`, and package/workspace manifests where present |
| Manuscript sources | `python scripts/render_manuscript.py --root . --validate-only` — listed sections exist, are non-empty, and contain no unresolved `{{token}}`/`<<TOKEN>>` placeholders |
| Rendered manuscript check (optional offline render) | `python scripts/render_manuscript.py --root . --formats md,html` then `python scripts/render_manuscript.py --root . --check` — outputs match `output/manuscript/render_manifest.json` digests |
| API docs | `python scripts/build_api_docs.py --check` compares `docs/api/index.md` with generator output |
| Repository-standard tests | `python -m pytest --noconftest tests/test_repository_standard.py -q` — required files, docs layout, README surfaces, manuscript contract, version alignment, and CI workflow presence |
| External compliance audit | `python scripts/check_compliance.py --root <repo>` from `docxology/template_docxology_public` — all required checks of the docxology public-repository standard |

`uv run pytest tests/ --cov=src --cov-fail-under=90` runs the cyber-ops, traffic, exfiltration, legacy-audit, patch, estate-defense, figure, and manuscript-variable tests; CI adds ruff, format, mypy, and preflight checks.

CI runs the commands above in `.github/workflows/`.

## Expected results

Version 0.1.0 is consistent across `pyproject.toml`, `src/skyfall/__init__.py`, `CITATION.cff`, `docs/manuscript/config.yaml`, and `CHANGELOG.md`. The manuscript validator reports all checks passing;
the repository-standard tests pass; the repository's own test suite passes as
recorded in its CI or local run. Do not hand-edit generated artifacts such as
`docs/api/index.md` or `output/manuscript/render_manifest.json`.

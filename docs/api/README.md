# API reference — bond-skyfall

`docs/api/index.md` is generated from the `skyfall` package source under
`src/skyfall/` by `scripts/build_api_docs.py --write` using the Python AST (no
imports required). Never hand-edit the generated index; verify freshness with:

```bash
python scripts/build_api_docs.py --check
```

The generator lists every module file, public top-level functions, classes,
and public methods with signatures and docstring summaries.

## Additional interfaces and references

- Entry points and scripts: scripts/run_mission.py, scripts/00_preflight.py, scripts/z_generate_manuscript_variables.py
- Repository guides: README.md, docs/architecture.md, docs/testing_philosophy.md
- Related documentation: [../documentation-index.md](../documentation-index.md) and [../manuscript/README.md](../manuscript/README.md)

# Manuscript Status

- **Project:** bond-skyfall
- **Manuscript title:** Skyfall: SILVA — Special-Agent Mission Software
- **Location:** `docs/manuscript/` (canonical source). `output/manuscript/` holds token-resolved copies produced by `scripts/z_generate_manuscript_variables.py`; it is generated, never edited by hand.
- **Type:** Maintained film-package manuscript (9 section files: `00_abstract.md` … `07_scope_and_related_work.md`, `99_references.md`), plus `config.yaml`, `preamble.md`, `references.bib`, `layer_contract.yaml` and the `AGENTS.md` / `SYNTAX.md` sidecars.
- **Status file purpose:** Tracks publication-readiness of the content in this directory. The numbered sections are the maintained source; every metric in them is a `{{TOKEN}}` hydrated from `config.yaml` and `src/skyfall/manuscript_variables.py`, so no result is hand-authored.
- **Current revision:** `HEAD f762de15e4bd02e31cb1e4d50316994c633d3813` (`git rev-parse HEAD` when this file was written).
- **Publication decision / evidence boundary:** `config.yaml` `publication:` records only the manuscript version and year — no venue and no DOI. The repository is named in the root README. Nothing beyond that is claimed here.

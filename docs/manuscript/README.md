# Manuscript — skyfall (SILVA)

Quick reference for the SILVA mission manuscript.

## Sections

| File | Title |
|---|---|
| [`00_abstract.md`](00_abstract.md) | Skyfall — SILVA |
| [`01_introduction.md`](01_introduction.md) | Introduction |
| [`02_methodology.md`](02_methodology.md) | Methodology |
| [`03_results.md`](03_results.md) | Results |
| [`04_conclusion.md`](04_conclusion.md) | Conclusion |
| [`05_experimental_setup.md`](05_experimental_setup.md) | Software and Scenario |
| [`06_reproducibility.md`](06_reproducibility.md) | Reproducibility |
| [`07_scope_and_related_work.md`](07_scope_and_related_work.md) | Scope and Related Work |
| [`99_references.md`](99_references.md) | References |

- **Sections**: `00_abstract.md` through `07_scope_and_related_work.md` plus
  `99_references.md`.
- **Config**: `config.yaml` — paper metadata + `mission:`/`scenario:` params.
- **Tokens**: `{{VARIABLE}}` resolved by
  `scripts/z_generate_manuscript_variables.py` (strict mode).
- **Figures**: the estate-defense plan renders to
  `output/figures/estate_defense.png`; reference via `@fig:estate_defense`.
- **Generated copy**: `output/manuscript/` holds the resolved, token-substituted
  sections — output, not maintained source.

Run the full hydration with:

```bash
uv run python scripts/z_generate_manuscript_variables.py
```

## Render

Render the hydrated sections to a PDF with Pandoc and XeLaTeX:

```bash
uv run python scripts/z_generate_manuscript_variables.py
cd output/manuscript
pandoc --standalone --fail-if-warnings --pdf-engine=xelatex \
  --metadata-file=../../docs/manuscript/config.yaml \
  --citeproc --bibliography=../../docs/manuscript/references.bib \
  [0-9][0-9]_*.md -o working-draft.pdf
```

Prerequisites: Pandoc with `--citeproc`, a XeLaTeX installation, plus the
committed `docs/manuscript/config.yaml` and `docs/manuscript/references.bib`.
The command runs from `output/manuscript/` so the hydrated sections and their
`../../output/figures/*.png` image paths resolve. Output:
`output/manuscript/working-draft.pdf`.

## Repository-standard render path

`docs/manuscript/config.yaml` lists the canonical ordered section `files` for the docxology public-repository standard. Validate and render an offline Markdown/HTML edition with `python scripts/render_manuscript.py --root . --validate-only` and `python scripts/render_manuscript.py --root . --formats md,html`; rendered output and `render_manifest.json` go to `output/manuscript/` and are regenerable.
Sections contain `{{TOKEN}}` markers hydrated by `scripts/z_generate_manuscript_variables.py`; `config.yaml` lists the token-free hydrated sections under `docs/manuscript/resolved/` for the standard renderer.


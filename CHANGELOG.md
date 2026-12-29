# Changelog

All notable changes to `bond-skyfall` are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Fixed

- Edmonds–Karp now follows reverse residual arcs and returns positive net
  flows on the original arcs, including when both directions have capacity.
- Removed the resolved V4 dependency item from the open verification list.

### Added

- Recorded the `bond-orchestrator` round-trip receipt for skyfall (V3) in `docs/architecture.md`: real-film discovery/binding, five-stage execution with PASS verdict, and lookup/execution of all six gadgets (docxology/bond-orchestrator PR #30); `scripts/00_preflight.py skyfall` unchanged.

## [0.1.0] - 2026-12-26

### Added

- Docxology public-repository standard surfaces: `docs/`, `docs/manuscript/`,
  `docs/api/`, `docs/guides/`, verification notes, citation metadata, tests/CI
  baseline, and version alignment.

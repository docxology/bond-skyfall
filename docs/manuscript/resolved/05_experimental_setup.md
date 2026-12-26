# Software and Scenario

## Package identity

- **Package**: skyfall (Skyfall: SILVA — Special-Agent Mission Software)
- **Codename**: SILVA
- **Package version**: 0.1.0 · mission version 0.1.0
- **Deterministic seed**: 11
- **Python**: 3.14.10 · build date 2026-08-04 (declared in
  `docs/manuscript/config.yaml`, not read from the clock)

## Scenario configuration

The scenario is fixed so results are reproducible. Every parameter below is a
named constant in `src/skyfall/`, surfaced here as an injected token rather
than transcribed by hand.

| Parameter | Value | Source constant |
| --- | --- | --- |
| Entry host | `internet` | `cyber_ops.DEFAULT_ENTRY` |
| Target | `registry` | `cyber_ops.DEFAULT_TARGET` |
| Network size | 9 nodes | `cyber_ops.DEFAULT_NETWORK` |
| Per-hop survival baseline | 0.8 | `cyber_ops.DEFAULT_BASE_SURVIVAL` |
| Containment budget | 6 hops | `cyber_ops.DEFAULT_CONTAINMENT_HOPS` |
| Traffic series | 240 hourly samples | `traffic_analysis.DEFAULT_TRAFFIC` |
| Baseline window / period | 168 / 24 hours | `traffic_analysis.DEFAULT_BASELINE_WINDOW`, `DEFAULT_PERIOD` |
| CUSUM allowance / interval | 0.5 / 5.0 | `traffic_analysis.DEFAULT_CUSUM_K`, `DEFAULT_CUSUM_H` |
| Exfiltration network | 8 nodes | `exfiltration.DEFAULT_FLOW_NETWORK` |
| Legacy fleet | 5 systems | `legacy_audit.default_legacy_fleet` |
| Exposure weights | 0.25 / 0.35 / 0.20 / 0.20 | `legacy_audit.EXPOSURE_WEIGHTS` |
| Exposure saturation scales | 25 / 3 / 6 | `legacy_audit.EXPOSURE_SCALES` |
| Remediation budget | 3 actions | `mission.REMEDIATION_BUDGET` |
| Patch horizon / daily budget | 30 days / 1 | `patch_strategy.DEFAULT_HORIZON_DAYS`, `DEFAULT_DAILY_BUDGET` |
| Estate | 7 positions | `estate_defense.DEFAULT_ESTATE` |
| Defending team | 4 call signs | `mission.DEFENDERS` |

## Running the mission

From the package directory:

```bash
uv sync --extra dev
uv run python scripts/run_mission.py all --json      # full five-stage run
uv run python scripts/00_preflight.py skyfall         # discovery/protocol check
uv run python scripts/z_generate_manuscript_variables.py  # hydrate tokens + figure
uv run pytest tests/ --cov=src --cov-fail-under=90    # zero-mock gate
```

The pure domain modules (`skyfall.cyber_ops`, `skyfall.traffic_analysis`,
`skyfall.exfiltration`, `skyfall.legacy_audit`, `skyfall.patch_strategy`,
`skyfall.estate_defense`) import nothing from `bond_api` and remain usable in
isolation if the path dependency is ever unavailable; `skyfall.mission` is the
thin adapter to the frozen protocol.

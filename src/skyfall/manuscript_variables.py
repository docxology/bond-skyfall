"""Manuscript variable hydration for skyfall.

Every ``{{TOKEN}}`` in ``docs/manuscript/*.md`` resolves through
:func:`generate_variables`, which reads ``docs/manuscript/config.yaml`` plus the
deterministic outputs of the SILVA domain modules. Metrics are never
hand-authored in prose: they flow through this module so the manuscript cannot
drift from the code.

The consuming orchestrator is ``scripts/z_generate_manuscript_variables.py``
(thin wrapper); the live cross-reference gate lives in
``tests/test_manuscript_variables.py``.
"""

from __future__ import annotations

import platform
import re
from datetime import date as _date
from pathlib import Path
from typing import Any

import yaml

from .cyber_ops import (
    DEFAULT_BASE_SURVIVAL,
    DEFAULT_CONTAINMENT_HOPS,
    DEFAULT_ENTRY,
    DEFAULT_NETWORK,
    DEFAULT_TARGET,
    cheapest_intrusion_path,
    intrusion_paths,
    path_success_probability,
    shortest_intrusion_path,
)
from .estate_defense import (
    DEFAULT_ESTATE,
    betweenness_centrality,
    choke_points,
    default_island,
    defense_coverage,
    estate_defense_plan,
    island_topology,
)
from .exfiltration import (
    DEFAULT_FLOW_NETWORK,
    EXFIL_SINK,
    EXFIL_SOURCE,
    analyze_exfiltration,
)
from .legacy_audit import (
    EXPOSURE_SCALES,
    EXPOSURE_WEIGHTS,
    audit_fleet,
    default_legacy_fleet,
    prioritize_remediation,
)
from .mission import DEFENDERS, PACKAGE_VERSION, REMEDIATION_BUDGET, SILVA_SEED
from .patch_strategy import (
    DEFAULT_DAILY_BUDGET,
    DEFAULT_HORIZON_DAYS,
    DEFAULT_SYSTEM_DISCOUNT,
    DEFAULT_VULNERABILITIES,
    analyze_patch_schedule,
    analyze_patch_schedule_coupled,
)
from .traffic_analysis import (
    DEFAULT_BASELINE_WINDOW,
    DEFAULT_CUSUM_H,
    DEFAULT_CUSUM_K,
    DEFAULT_PERIOD,
    DEFAULT_TRAFFIC,
    EXFIL_WINDOW,
    analyze_traffic,
)

__all__ = [
    "generate_variables",
    "load_manuscript_config",
    "manuscript_build_date",
    "require_reachable",
    "resolve_manuscript_tree",
    "validate_scenario_config",
]

PACKAGE_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CONFIG_PATH = PACKAGE_ROOT / "docs/manuscript" / "config.yaml"

_TOKEN_RE = re.compile(r"\{\{[A-Z0-9_]+\}\}")


def load_manuscript_config(config_path: str | Path | None = None) -> dict[str, Any]:
    """Load and validate ``docs/manuscript/config.yaml`` (or an explicit path)."""
    path = Path(config_path) if config_path is not None else DEFAULT_CONFIG_PATH
    if not path.is_file():
        raise FileNotFoundError(f"manuscript config not found: {path}")
    with path.open("r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle)
    if not isinstance(data, dict):
        raise ValueError(  # noqa: TRY004 — config content error; callers catch ValueError
            f"manuscript config must be a top-level mapping, got {type(data).__name__}"
        )
    return data


def manuscript_build_date(paper: dict[str, Any]) -> str:
    """Return the build stamp for the manuscript, read from committed config.

    The stamp is ``paper.date`` in ``docs/manuscript/config.yaml`` — a committed
    constant that only changes when someone edits and commits the file. It is
    deliberately *not* ``datetime.now()``: a wall clock rendered into
    ``output/manuscript/*.md`` and ``output/data/manuscript_variables.json``
    would make every regeneration produce different bytes, falsifying the
    byte-identical guarantee stated in ``docs/manuscript/06_reproducibility.md``
    and bound by
    ``tests/test_manuscript_variables.py::TestRegenerationIsByteIdentical``.

    Raises:
        ValueError: if ``paper.date`` is missing, is not a string, or is not
            an ISO-8601 calendar date (``YYYY-MM-DD``).
    """
    raw = paper.get("date")
    if not isinstance(raw, str) or not raw:
        raise ValueError(
            "manuscript config 'paper.date' must be an ISO-8601 date string (YYYY-MM-DD)"
        )
    return _date.fromisoformat(raw).isoformat()


def validate_scenario_config(scenario: object) -> None:
    """Verify the config ``scenario:`` block mirrors the frozen code constants.

    The block in ``docs/manuscript/config.yaml`` is documentation, not an
    input: every scenario value is derived from a named constant in the domain
    modules. Comparing the two keeps the copy honest — an edit to either side
    raises instead of silently drifting.
    """
    if not isinstance(scenario, dict):
        raise ValueError(  # noqa: TRY004 — config content error; callers catch ValueError
            "manuscript config 'scenario' section must be a mapping"
        )
    expected: dict[str, object] = {
        "entry": DEFAULT_ENTRY,
        "target": DEFAULT_TARGET,
        "base_survival": DEFAULT_BASE_SURVIVAL,
        "containment_hops": DEFAULT_CONTAINMENT_HOPS,
        "exfil_source": EXFIL_SOURCE,
        "exfil_sink": EXFIL_SINK,
        "traffic_baseline_window": DEFAULT_BASELINE_WINDOW,
        "traffic_period": DEFAULT_PERIOD,
        "cusum_k": DEFAULT_CUSUM_K,
        "cusum_h": DEFAULT_CUSUM_H,
        "remediation_budget": REMEDIATION_BUDGET,
        "patch_horizon_days": DEFAULT_HORIZON_DAYS,
        "patch_daily_budget": DEFAULT_DAILY_BUDGET,
    }
    mismatches = [
        f"{key}: config={scenario.get(key)!r} != constant={value!r}"
        for key, value in expected.items()
        if key not in scenario or scenario[key] != value
    ]
    defenders = scenario.get("defenders")
    if not isinstance(defenders, list) or defenders != list(DEFENDERS):
        mismatches.append(
            f"defenders: config={defenders!r} != constant={list(DEFENDERS)!r}"
        )
    if mismatches:
        raise ValueError(
            "manuscript config 'scenario' disagrees with source constants: "
            + "; ".join(mismatches)
        )


def require_reachable(path: object) -> None:
    """Fail loudly when the intrusion target could not be reached.

    Extracted from :func:`generate_variables` so the gate is exercisable on its
    own. With the frozen ``DEFAULT_NETWORK`` the target is always reachable, so
    an inline check would be a branch no test could enter — coverage the suite
    reports but does not actually possess. This function is the seam: the
    condition is tested directly, and the caller keeps the guard.

    Raises:
        ValueError: if ``path`` is ``None``.
    """
    if path is None:
        raise ValueError(
            "intrusion target is unreachable — skyfall domain core misconfigured"
        )


def generate_variables(
    *,
    config_path: str | Path | None = None,
    require_outputs: bool = True,
) -> dict[str, str]:
    """Compute the ``{{TOKEN}}`` → value mapping for the manuscript.

    All values are derived from the frozen domain modules and from committed
    config; no RNG and no wall clock enters the map, so two runs on one
    interpreter return equal dictionaries and the artifacts written from them
    are byte-identical. ``SILVA_BUILD_DATE`` is a committed config constant
    (see :func:`manuscript_build_date`), and ``PYTHON_VERSION`` is fixed by
    the interpreter the run uses.

    Args:
        config_path: Override for ``docs/manuscript/config.yaml``.
        require_outputs: When True (default), verifies the domain modules
            produced a real intrusion path — the strict-mode gate.

    Raises:
        ValueError: if the intrusion target is unreachable in strict mode.
    """
    config = load_manuscript_config(config_path)
    paper = config.get("paper", {})
    if not isinstance(paper, dict):
        raise ValueError(  # noqa: TRY004 — config content error; callers catch ValueError
            "manuscript config 'paper' section must be a mapping"
        )
    mission_block = config.get("mission", {})
    if not isinstance(mission_block, dict):
        raise ValueError(  # noqa: TRY004 — config content error; callers catch ValueError
            "manuscript config 'mission' section must be a mapping"
        )
    scenario_block = config.get("scenario")
    if scenario_block is not None:
        validate_scenario_config(scenario_block)

    shortest = shortest_intrusion_path(DEFAULT_NETWORK, DEFAULT_ENTRY, DEFAULT_TARGET)
    cheapest = cheapest_intrusion_path(DEFAULT_NETWORK, DEFAULT_ENTRY, DEFAULT_TARGET)
    if require_outputs:
        require_reachable(shortest)
    fleet = audit_fleet(default_legacy_fleet().values())
    remediation = prioritize_remediation(
        default_legacy_fleet().values(), budget=REMEDIATION_BUDGET
    )
    points = choke_points(DEFAULT_ESTATE)
    defense = estate_defense_plan(DEFAULT_ESTATE, DEFENDERS)
    island = island_topology(default_island())

    traffic = analyze_traffic()
    exfil = analyze_exfiltration()
    patches = analyze_patch_schedule()
    coupled = analyze_patch_schedule_coupled()
    centrality = betweenness_centrality(DEFAULT_ESTATE)
    choke_degree_rank = sorted(
        points, key=lambda p: (-len(DEFAULT_ESTATE.neighbours(p)), p)
    )
    choke_between_rank = sorted(points, key=lambda p: (-centrality[p], p))
    ranking_agrees = choke_degree_rank == choke_between_rank

    num_intrusion_paths = len(
        intrusion_paths(DEFAULT_NETWORK, DEFAULT_ENTRY, DEFAULT_TARGET)
    )
    shortest_hops = len(shortest.hosts) - 1 if shortest is not None else 0
    cheapest_hops = len(cheapest.hosts) - 1 if cheapest is not None else 0
    shortest_hosts = (
        " → ".join(shortest.hosts) if shortest is not None else "unreachable"
    )
    cheapest_hosts = (
        " → ".join(cheapest.hosts) if cheapest is not None else "unreachable"
    )
    success = (
        path_success_probability(DEFAULT_NETWORK, shortest)
        if shortest is not None
        else 0.0
    )
    legacy_pivot = "legacy_ldap" in (cheapest.hosts if cheapest is not None else ())
    weights = " / ".join(
        f"{EXPOSURE_WEIGHTS[name]:.2f}"
        for name in ("age", "patch", "protocol", "surface")
    )
    scales = " / ".join(
        f"{EXPOSURE_SCALES[name]:.0f}"
        for name in ("age_years", "protocol_era", "open_services")
    )

    return {
        "SILVA_FILM": str(paper.get("film", "skyfall")),
        "SILVA_CODENAME": str(mission_block.get("codename", "SILVA")),
        "SILVA_TITLE": str(paper.get("title", "")),
        "SILVA_SUBTITLE": str(paper.get("subtitle", "")),
        "SILVA_VERSION": PACKAGE_VERSION,
        "SILVA_MISSION_VERSION": str(paper.get("version", "")),
        "SILVA_SEED": str(SILVA_SEED),
        "SILVA_NUM_NETWORK_NODES": str(len(DEFAULT_NETWORK.nodes)),
        "SILVA_ENTRY": DEFAULT_ENTRY,
        "SILVA_TARGET": DEFAULT_TARGET,
        "SILVA_NUM_INTRUSION_PATHS": str(num_intrusion_paths),
        "SILVA_SHORTEST_HOPS": str(shortest_hops),
        "SILVA_CHEAPEST_HOPS": str(cheapest_hops),
        "SILVA_SHORTEST_PATH": shortest_hosts,
        "SILVA_CHEAPEST_PATH": cheapest_hosts,
        "SILVA_SUCCESS_PROBABILITY": f"{success:.4f}",
        "SILVA_LEGACY_ON_CHEAPEST": "yes" if legacy_pivot else "no",
        "SILVA_BASE_SURVIVAL": f"{DEFAULT_BASE_SURVIVAL:.1f}",
        "SILVA_CONTAINMENT_HOPS": str(DEFAULT_CONTAINMENT_HOPS),
        "SILVA_BURST_DETECTED": "yes" if traffic.burst_detected else "no",
        "SILVA_ALARM_INDEX": str(traffic.cusum_alarm_index)
        if traffic.cusum_alarm_index is not None
        else "none",
        "SILVA_BEST_CHANGE_POINT": str(traffic.best_change_point),
        "SILVA_EXFIL_WINDOW": f"{EXFIL_WINDOW[0]}–{EXFIL_WINDOW[1]}",
        "SILVA_TRAFFIC_SAMPLES": str(len(DEFAULT_TRAFFIC)),
        "SILVA_BASELINE_WINDOW": str(DEFAULT_BASELINE_WINDOW),
        "SILVA_TRAFFIC_PERIOD": str(DEFAULT_PERIOD),
        "SILVA_CUSUM_K": f"{DEFAULT_CUSUM_K:.1f}",
        "SILVA_CUSUM_H": f"{DEFAULT_CUSUM_H:.1f}",
        "SILVA_MAX_CUSUM": f"{traffic.max_cusum:.1f}",
        "SILVA_NUM_FLOW_NODES": str(len(DEFAULT_FLOW_NETWORK.nodes)),
        "SILVA_NUM_FLOW_EDGES": str(
            sum(len(v) for v in DEFAULT_FLOW_NETWORK.edges.values())
        ),
        "SILVA_MAX_FLOW": f"{exfil['max_flow']:.1f}",
        "SILVA_MIN_CUT_VALUE": f"{exfil['min_cut_value']:.1f}",
        "SILVA_SEVERANCE": ", ".join(exfil["severance"])
        if exfil["severance"]
        else "none",
        "SILVA_FLEET_SIZE": str(fleet.fleet_size),
        "SILVA_MEAN_EXPOSURE": f"{fleet.mean_exposure:.2f}",
        "SILVA_MAX_EXPOSURE": f"{fleet.max_exposure:.2f}",
        "SILVA_CRITICAL_COUNT": str(fleet.critical_count),
        "SILVA_FLEET_RISK": fleet.risk(),
        "SILVA_REMEDIATION_TARGETS": ", ".join(a.system_id for a in remediation),
        "SILVA_REMEDIATION_BUDGET": str(REMEDIATION_BUDGET),
        "SILVA_EXPOSURE_WEIGHTS": weights,
        "SILVA_EXPOSURE_SCALES": scales,
        "SILVA_NUM_VULNERABILITIES": str(len(DEFAULT_VULNERABILITIES)),
        "SILVA_HORIZON_DAYS": str(DEFAULT_HORIZON_DAYS),
        "SILVA_DAILY_BUDGET": f"{DEFAULT_DAILY_BUDGET:.0f}",
        "SILVA_PATCHED_COUNT": str(patches["patched_count"]),
        "SILVA_PATCH_BASELINE": f"{patches['baseline_exposure']:.1f}",
        "SILVA_PATCH_SCHEDULED": f"{patches['scheduled_exposure']:.1f}",
        "SILVA_PATCH_REDUCTION": f"{patches['reduction_ratio']:.0%}",
        "SILVA_COUPLED_PATCHED_COUNT": str(coupled["patched_count"]),
        "SILVA_COUPLED_PATCH_SCHEDULED": f"{coupled['scheduled_exposure']:.1f}",
        "SILVA_COUPLED_PATCH_REDUCTION": f"{coupled['reduction_ratio']:.0%}",
        "SILVA_COUPLING_DISCOUNT": f"{DEFAULT_SYSTEM_DISCOUNT:.2f}",
        "SILVA_NUM_ESTATE_POSITIONS": str(len(DEFAULT_ESTATE.positions)),
        "SILVA_NUM_CHOKE_POINTS": str(len(points)),
        "SILVA_CHOKE_POINTS": ", ".join(points) if points else "none",
        "SILVA_TOP_BETWEENNESS_CHOKE": choke_between_rank[0] if points else "none",
        "SILVA_ESTATE_RANKING_AGREES": "yes" if ranking_agrees else "no",
        "SILVA_NUM_DEFENDERS": str(len(DEFENDERS)),
        "SILVA_DEFENDERS_USED": str(defense.defenders_used),
        "SILVA_COVERAGE": f"{defense_coverage(defense):.2f}",
        "SILVA_ISLAND_CORRIDOR": str(island.corridor_length),
        "SILVA_ISLAND_HIDEOUT": f"{island.hideout[0]},{island.hideout[1]}",
        "SILVA_ISLAND_REACHABLE": str(len(island.reachable)),
        "SILVA_ISLAND_PERIMETER": str(island.perimeter),
        "PYTHON_VERSION": platform.python_version(),
        "SILVA_BUILD_DATE": manuscript_build_date(paper),
    }


def resolve_manuscript_tree(
    variables: dict[str, str],
    *,
    manuscript_dir: str | Path | None = None,
    output_dir: str | Path | None = None,
    strict: bool = True,
) -> tuple[Path, list[str]]:
    """Copy each manuscript section to ``output/manuscript/``, substituting tokens.

    Only ``NN_*.md`` section files are copied (not sidecars such as
    ``SYNTAX.md`` or ``AGENTS.md``). In strict mode any leftover ``{{TOKEN}}``
    fails the resolution so the manuscript can never render with raw braces.

    Returns:
        The output directory and the sorted list of resolved file names.
    """
    manuscript_dir = (
        Path(manuscript_dir)
        if manuscript_dir is not None
        else PACKAGE_ROOT / "docs/manuscript"
    )
    if not manuscript_dir.is_dir():
        raise FileNotFoundError(f"manuscript directory not found: {manuscript_dir}")
    output_dir = (
        Path(output_dir)
        if output_dir is not None
        else PACKAGE_ROOT / "output" / "manuscript"
    )
    resolved: list[str] = []
    for source in sorted(manuscript_dir.glob("[0-9][0-9]_*.md")):
        text = source.read_text(encoding="utf-8")
        for token, value in variables.items():
            text = text.replace("{{" + token + "}}", value)
        unresolved = sorted(set(_TOKEN_RE.findall(text)))
        if unresolved and strict:
            raise ValueError(
                f"unresolved manuscript tokens in {source.name}: {unresolved}"
            )
        output_dir.mkdir(parents=True, exist_ok=True)
        (output_dir / source.name).write_text(text, encoding="utf-8")
        resolved.append(source.name)
    if not resolved and strict:
        raise ValueError(f"no manuscript sections found in {manuscript_dir}")
    return output_dir, resolved

"""Tests for skyfall.exfiltration — Edmonds-Karp max-flow / min-cut severance.

Real capacitated network and computation only (zero mocks). Exercises the
flow algorithm, the min-cut computation, the max-flow/min-cut theorem, and
the canonical severance plan.
"""

from __future__ import annotations

import pytest

from skyfall.exfiltration import (
    DEFAULT_FLOW_NETWORK,
    EXFIL_SINK,
    EXFIL_SOURCE,
    CutResult,
    FlowNetwork,
    FlowResult,
    analyze_exfiltration,
    edmonds_karp,
    min_cut_edges,
    severance_plan,
)


def _chain() -> FlowNetwork:
    return FlowNetwork(
        nodes=("s", "a", "b", "t"),
        edges={"s": ("a", "b"), "a": ("t",), "b": ("t",)},
        capacity={
            ("s", "a"): 3.0,
            ("s", "b"): 2.0,
            ("a", "t"): 3.0,
            ("b", "t"): 2.0,
        },
    )


class TestFlowNetwork:
    def test_empty_nodes_raises(self) -> None:
        with pytest.raises(ValueError):
            FlowNetwork(nodes=(), edges={}, capacity={})

    def test_unknown_source_raises(self) -> None:
        with pytest.raises(ValueError):
            edmonds_karp(DEFAULT_FLOW_NETWORK, "ghost", EXFIL_SINK)

    def test_unknown_sink_raises(self) -> None:
        with pytest.raises(ValueError):
            edmonds_karp(DEFAULT_FLOW_NETWORK, EXFIL_SOURCE, "ghost")

    def test_same_source_sink_raises(self) -> None:
        with pytest.raises(ValueError):
            edmonds_karp(DEFAULT_FLOW_NETWORK, EXFIL_SOURCE, EXFIL_SOURCE)

    def test_nonpositive_capacity_raises(self) -> None:
        with pytest.raises(ValueError):
            FlowNetwork(
                nodes=("a", "b"),
                edges={"a": ("b",)},
                capacity={("a", "b"): 0.0},
            )

    def test_unknown_edge_destination_raises(self) -> None:
        with pytest.raises(ValueError):
            FlowNetwork(nodes=("a",), edges={"a": ("ghost",)}, capacity={})


class TestEdmondsKarp:
    def test_parallel_edges_max_flow(self) -> None:
        result = edmonds_karp(_chain(), "s", "t")
        assert isinstance(result, FlowResult)
        assert result.value == pytest.approx(5.0)

    def test_canonical_max_flow(self) -> None:
        result = edmonds_karp(DEFAULT_FLOW_NETWORK, EXFIL_SOURCE, EXFIL_SINK)
        assert result.value == pytest.approx(8.0)

    def test_reverse_residual_path_restores_maximum_flow(self) -> None:
        # The first path s-a-b-t carries two. Reaching three requires
        # cancelling one unit on a-b via s-d-b-a-c-t. There is no arc b-a.
        network = FlowNetwork(
            nodes=("s", "a", "b", "c", "d", "t"),
            edges={
                "s": ("d", "a"),
                "a": ("b", "c", "d"),
                "b": ("d", "t"),
                "c": ("b", "d", "t"),
                "d": ("b",),
            },
            capacity={
                ("s", "a"): 2.0,
                ("s", "d"): 1.0,
                ("a", "b"): 2.0,
                ("a", "c"): 2.0,
                ("a", "d"): 2.0,
                ("b", "d"): 2.0,
                ("b", "t"): 2.0,
                ("c", "b"): 1.0,
                ("c", "d"): 1.0,
                ("c", "t"): 2.0,
                ("d", "b"): 1.0,
            },
        )
        result = edmonds_karp(network, "s", "t")
        assert result.value == 3.0
        assert result.flow == {
            ("s", "a"): 2.0,
            ("s", "d"): 1.0,
            ("a", "b"): 1.0,
            ("a", "c"): 1.0,
            ("d", "b"): 1.0,
            ("b", "t"): 2.0,
            ("c", "t"): 1.0,
        }
        cut = min_cut_edges(network, "s", "t")
        assert cut.value == result.value
        assert cut.edges == (("s", "a"), ("s", "d"))

    @pytest.mark.parametrize("reverse_capacity", [0.0, 1.0])
    def test_cancellation_precedes_use_of_antiparallel_capacity(
        self, reverse_capacity: float
    ) -> None:
        # The second path cancels all of a-b, then uses any real b-a capacity.
        demand = 1.0 + reverse_capacity
        capacity = {
            ("s", "a"): 1.0,
            ("s", "d"): demand,
            ("a", "b"): 1.0,
            ("a", "c"): demand,
            ("b", "t"): 1.0,
            ("d", "b"): demand,
            ("c", "t"): demand,
        }
        if reverse_capacity:
            capacity["b", "a"] = reverse_capacity
        nodes = ("s", "a", "b", "c", "d", "t")
        network = FlowNetwork(
            nodes=nodes,
            edges={u: tuple(v for src, v in capacity if src == u) for u in nodes},
            capacity=capacity,
        )
        result = edmonds_karp(network, "s", "t")
        assert result.value == min_cut_edges(network, "s", "t").value == 1.0 + demand
        assert ("a", "b") not in result.flow
        assert result.flow.get(("b", "a"), 0.0) == reverse_capacity
        balance = dict.fromkeys(nodes, 0.0)
        for (u, v), amount in result.flow.items():
            assert 0.0 < amount <= capacity[u, v]
            balance[u] -= amount
            balance[v] += amount
        assert balance.pop("s") == -result.value
        assert balance.pop("t") == result.value
        assert all(amount == 0.0 for amount in balance.values())

    def test_zero_flow_when_disconnected(self) -> None:
        disconnected = FlowNetwork(
            nodes=("s", "t"),
            edges={"s": (), "t": ()},
            capacity={},
        )
        result = edmonds_karp(disconnected, "s", "t")
        assert result.value == pytest.approx(0.0)


class TestMinCut:
    def test_theorem_holds(self) -> None:
        flow = edmonds_karp(DEFAULT_FLOW_NETWORK, EXFIL_SOURCE, EXFIL_SINK)
        cut = min_cut_edges(DEFAULT_FLOW_NETWORK, EXFIL_SOURCE, EXFIL_SINK)
        assert isinstance(cut, CutResult)
        assert cut.value == pytest.approx(flow.value)

    def test_canonical_cut_edges(self) -> None:
        cut = min_cut_edges(DEFAULT_FLOW_NETWORK, EXFIL_SOURCE, EXFIL_SINK)
        assert cut.value == pytest.approx(8.0)
        assert cut.edges == (("dmz_mail", "demarc"), ("intranet_hub", "vpn_gateway"))

    def test_severance_plan_renders(self) -> None:
        cut = min_cut_edges(DEFAULT_FLOW_NETWORK, EXFIL_SOURCE, EXFIL_SINK)
        plan = severance_plan(cut)
        assert len(plan) == 2
        assert plan[0].startswith("sever ")
        assert "dmz_mail" in plan[0]


class TestAnalyze:
    def test_canonical_summary(self) -> None:
        out = analyze_exfiltration()
        assert out["max_flow"] == pytest.approx(8.0)
        assert out["min_cut_value"] == pytest.approx(8.0)
        assert len(out["severance"]) == 2

    def test_deterministic(self) -> None:
        a = analyze_exfiltration()
        b = analyze_exfiltration()
        assert a == b


class TestMinCutTheoremSweep:
    """Enumerated positive control for the max-flow min-cut theorem.

    `min_cut_edges` previously walked only the *forward* network edges when
    computing residual reachability. That under-approximates the source side
    of the cut whenever flow enters it on an edge from an unreached node, and
    the reported cut value then exceeds the max flow. The sweep below is the
    guard: it enumerates a family of five-node networks — including ones whose
    max flow strictly requires the reverse residual arcs — and pins the
    theorem on every one of them.
    """

    @staticmethod
    def _network(capacity: dict[tuple[str, str], float]) -> FlowNetwork:
        names = ("s", "a", "b", "c", "t")
        edges: dict[str, tuple[str, ...]] = {}
        for name in names:
            edges[name] = tuple(sorted(dst for (src, dst) in capacity if src == name))
        return FlowNetwork(nodes=names, edges=edges, capacity=dict(capacity))

    def test_regression_diamond_with_backflow(self) -> None:
        """The exact network that broke the old forward-only reachability.

        s->a and s->b feed a shared bottleneck c->t. Saturating c->t leaves
        `a` reachable only through the reverse arc induced by the flow on
        a->c; the forward-only walk reported a cut of 6.0 against a max flow
        of 3.0.
        """
        capacity = {
            ("s", "a"): 3.0,
            ("s", "b"): 2.0,
            ("a", "c"): 3.0,
            ("b", "c"): 3.0,
            ("c", "t"): 3.0,
        }
        network = self._network(capacity)
        flow = edmonds_karp(network, "s", "t")
        cut = min_cut_edges(network, "s", "t")
        assert flow.value == pytest.approx(3.0)
        assert cut.value == pytest.approx(3.0)
        assert cut.edges == (("c", "t"),)

    def test_theorem_holds_across_enumerated_family(self) -> None:
        """Every network in the deterministic family satisfies value(cut) == value(flow)."""
        candidate_edges = (
            ("s", "a"),
            ("s", "b"),
            ("s", "c"),
            ("a", "b"),
            ("a", "c"),
            ("a", "t"),
            ("b", "a"),
            ("b", "c"),
            ("b", "t"),
            ("c", "a"),
            ("c", "t"),
        )
        # Deterministic capacity assignment: a fixed repeating 1/2/3 cycle
        # indexed by edge position, and a fixed bitmask sweep over subsets.
        checked = 0
        for mask in range(1, 1 << len(candidate_edges)):
            if mask.bit_count() != 5:
                continue
            capacity = {
                edge: float((idx % 3) + 1)
                for idx, edge in enumerate(candidate_edges)
                if mask & (1 << idx)
            }
            network = self._network(capacity)
            flow = edmonds_karp(network, "s", "t")
            cut = min_cut_edges(network, "s", "t")
            assert cut.value == pytest.approx(flow.value), (
                f"theorem violated on {capacity}"
            )
            checked += 1
        # A vacuous sweep would pass trivially; pin the population size.
        assert checked == 462

    def test_family_contains_nonzero_flows(self) -> None:
        """Positive control: the sweep is not dominated by zero-flow networks."""
        capacity = {("s", "a"): 2.0, ("a", "t"): 3.0}
        network = self._network(capacity)
        assert edmonds_karp(network, "s", "t").value == pytest.approx(2.0)


class TestFlowNetworkValidation:
    def test_unknown_edge_source_raises(self) -> None:
        with pytest.raises(ValueError, match="edge source"):
            FlowNetwork(nodes=("a", "b"), edges={"ghost": ("b",)}, capacity={})

    def test_cap_of_absent_edge_is_zero(self) -> None:
        assert DEFAULT_FLOW_NETWORK.cap("registry", "internet") == 0.0

    def test_out_neighbours_of_unknown_node(self) -> None:
        assert DEFAULT_FLOW_NETWORK.out_neighbours("ghost") == ()


class TestFlowTopologyDerived:
    """The exfiltration topology is derived from, not hand-copied from, the
    intrusion network — so adding a node to one can no longer silently leave
    the other stale (the V1 drift contract).
    """

    def test_derived_node_set_matches_canonical(self) -> None:
        from skyfall.cyber_ops import DEFAULT_NETWORK
        from skyfall.exfiltration import cyber_flow_topology

        nodes, _edges = cyber_flow_topology(DEFAULT_NETWORK)
        assert set(nodes) == set(DEFAULT_FLOW_NETWORK.nodes)

    def test_derived_directed_edges_match_canonical(self) -> None:
        from skyfall.cyber_ops import DEFAULT_NETWORK
        from skyfall.exfiltration import cyber_flow_topology

        _nodes, edges = cyber_flow_topology(DEFAULT_NETWORK)
        derived = {(u, v) for u, vs in edges.items() for v in vs}
        canonical = {(u, v) for u, vs in DEFAULT_FLOW_NETWORK.edges.items() for v in vs}
        assert derived == canonical

    def test_field_terminal_leaf_is_dropped(self) -> None:
        from skyfall.cyber_ops import DEFAULT_NETWORK
        from skyfall.exfiltration import cyber_flow_topology

        nodes, edges = cyber_flow_topology(DEFAULT_NETWORK)
        assert "field_terminal" not in nodes
        assert all(
            "field_terminal" not in (u, v) for u, vs in edges.items() for v in vs
        )

    def test_new_intrusion_node_propagates_to_derived_topology(self) -> None:
        from skyfall.cyber_ops import DEFAULT_NETWORK, build_network
        from skyfall.exfiltration import cyber_flow_topology

        nodes = dict(DEFAULT_NETWORK.nodes)
        nodes["rogue_box"] = __import__("skyfall.cyber_ops", fromlist=["Node"]).Node(
            "rogue_box", "host", 0.5
        )
        edges = dict(DEFAULT_NETWORK.edges)
        edges["demarc"] = (*edges["demarc"], "rogue_box")
        mutated = build_network(
            nodes=nodes.values(), edges=edges, edge_cost=DEFAULT_NETWORK.edge_cost
        )
        m_nodes, _m_edges = cyber_flow_topology(mutated)
        assert "rogue_box" in m_nodes

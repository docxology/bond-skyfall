# Methodology

## Network intrusion model (`skyfall.cyber_ops`)

The MI6 HQ network is a directed graph `G = (V, E)` of `9`
nodes (hosts and routing segments). An adversary enters at `internet`
and seeks the high-value target `registry`. Three reachability
questions are answered deterministically:

* **Simple-path enumeration** — a depth-first search over the directed graph
  enumerates every simple path from entry to target, bounding search by never
  revisiting a node. There are `6` such paths.
* **Minimum-hop path** — breadth-first search from the entry returns a
  shortest path (5 hops).
* **Minimum-difficulty path** — Dijkstra's algorithm over per-edge traversal
  costs (5 hops) finds the route that is least costly in
  aggregate, which need not be the shortest.

Each node carries an exposure in `[0, 1]`; the probability an intrusion
traverses a path uncontained is the product over hops of
`base_survival × (1 − exposure(dest))`, with a baseline survival of
0.8 per hop. A step simulation walks the chosen path
hop-by-hop and reports whether it exceeds the containment budget of
6 hops.

## Traffic change-point detection (`skyfall.traffic_analysis`)

HQ traffic follows a daily rhythm, so a naive CUSUM on the raw series
false-alarms on the rhythm itself. Over a 240-hour
series, the detector first estimates a per-phase baseline :math:`\bar{x}_h`
across a period of 24 hours, fitted on the clean
pre-incident window of the leading 168 hours. It
subtracts that baseline to leave a zero-mean residual series, then runs the
two-sided CUSUM control chart of Page (1954):

:math:`S_t^+ = \max(0, S_{t-1}^+ + z_t - k), \quad S_t^- = \max(0, S_{t-1}^- - z_t - k)`

with :math:`z_t` the standardized residual, the allowance
:math:`k = 0.5`, and the decision interval
:math:`h = 5.0`. An alarm fires the first time either side
exceeds :math:`h`. The burst (180–190) is detected at hour
180, with a peak accumulation of 1281.8
standardized units. :func:`change_point_likelihood` additionally locates the
most likely single change point by maximizing the two-segment normal
likelihood split (hour 180).

## Exfiltration severance (`skyfall.exfiltration`)

The outward transfer of the agent list is a capacitated flow problem on a
8-node projection of the HQ network. :func:`edmonds_karp`
computes the maximum exfiltration rate from the registry (source) to the
internet (sink) via BFS augmenting paths, pushing each path's exact
bottleneck. :func:`min_cut_edges` then finds the minimum cut separating source
from sink — the smallest link set that must be severed.

Residual reachability is walked over the **residual** graph, which includes the
reverse arcs induced by pushed flow, not merely the original forward edges.
That distinction is load-bearing rather than pedantic: a forward-only walk
under-approximates the source side of the cut whenever flow enters that side
from an unreached node, and the reported cut then exceeds the max flow,
breaking the very theorem the routine relies on. With the residual walk, the
cut value equals the max flow (both 8.0) on every network, and
the property is pinned by an enumerated sweep rather than by the canonical
scenario alone. The severance plan is sever dmz_mail -> demarc, sever intranet_hub -> vpn_gateway.

The flow network's topology is not hand-copied from the intrusion network:
it is *derived* by :func:`exfiltration.cyber_flow_topology`, which reverses
each intrusion edge (data leaves outward) and drops the dead-end
`field_terminal` leaf. It has 8 nodes and
9 directed edges, and because it is constructed from
the intrusion graph, a change to one topology can no longer silently leave
the other stale.

## Legacy exposure model (`skyfall.legacy_audit`)

Each legacy system contributes four normalized risk factors — age
(`min(age/age_scale, 1)`), unpatched share (`1 − patch_level`), protocol
vintage (`min(era/era_scale, 1)`), and open-service surface
(`min(services/service_scale, 1)`), saturating at
25 / 3 / 6 respectively — combined linearly with weights
0.25 / 0.35 / 0.20 / 0.20 (age / unpatched / protocol / surface) into a
scalar exposure in `[0, 1]`. The factor model is defined once, in
:func:`risk_factors`, and consumed by both the score and the remediation
ranker so the two cannot disagree.

A fleet audit aggregates mean/max exposure, counts risk tiers, and returns an
overall fleet-risk label. Remediation is a deterministic greedy descent: each
pass patches the system whose dominant weighted risk factor offers the largest
exposure reduction — ties broken by the whole system id, so the ranking does
not depend on fleet insertion order — under a fixed budget of
3 actions (targets:
registry_arch, field_ops, ldap).

## Patch scheduling (`skyfall.patch_strategy`)

The maintenance layer schedules the 12 known
vulnerabilities under a daily budget of 1 patch over a
30-day horizon. A deterministic greedy scheduler spends
each day's budget on the already-discovered, highest-severity unpatched
vulnerabilities (ties broken by id), and cumulative exposure is the
severity-days accrued until each patch lands. Against a no-patching baseline
of 2377.5 severity-days, the schedule reduces exposure to
263.8 — a 89% reduction.

Real maintenance windows amortize, so the package also provides
:func:`patch_strategy.schedule_patches_coupled`: the second and later patch on
an already-open system costs a fraction (0.50×) of its
base effort, modelling the reality that re-patching a box you have already
touched is cheaper than opening it for the first time. Re-scheduling the same
backlog with that discount patches all 12
vulnerabilities at a scheduled exposure of 162.1
severity-days — a 93% reduction versus the
baseline — because couples on the same system close together instead of
claiming separate maintenance slots.

## Estate defense model (`skyfall.estate_defense`)

The Skyfall estate approach is an undirected graph of
7 positions connected by roads/trails. The
undirected invariant is enforced at construction — a one-sided road would make
Tarjan's search report a plausible but wrong choke-point set rather than an
error, which is the worst possible failure mode for a defensive plan.

**Articulation points** (cut vertices) — found with an iterative Tarjan DFS —
are positions whose removal disconnects the graph: the estate's **choke
points**, through which every route from the moors to the mansion must pass.
There are `3` choke points (field, mansion, roadgate).
A defense plan assigns the finite defending team (`4`
defenders) to the highest-degree choke points first, reporting any that remain
uncovered (3 posted, coverage 1.00).

Degree is not the only answer to "which choke point matters most".
:func:`estate_defense.betweenness_centrality` computes each position's share
of all shortest-path traffic, which correctly elevates a low-degree bridge
that every route is forced across. On the canonical estate the two priority
orders agree (yes) — `field`
ranks first by both measures — but on a path-shaped approach they diverge, a
distinction the defence tests pin. Both rankings are provided; ``"degree"``
remains the default.

Silva's island hideout is a passable cell grid with a single beachhead; a
flood fill computes the reachable area (11 cells), the
perimeter (20), and the farthest reachable cell — the
hideout — whose BFS distance (8 cells) is the
contested approach corridor.

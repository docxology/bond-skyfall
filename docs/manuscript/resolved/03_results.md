# Results

## Intrusion reachability

The adversary enters at `internet` and works toward `registry`
across a 9-node network, reaching it by
6 distinct simple paths. The minimum-hop route is
5 hops (`internet → demarc → dmz_mail → intranet_hub → ops_db → registry`); the
minimum-difficulty route is 5 hops
(`internet → demarc → dmz_mail → intranet_hub → ops_db → registry`). Traversing the minimum-hop route uncontained has
probability 0.0578 under the per-hop survival model.

The legacy directory (`legacy_ldap`, the intrusion network's most exposed host) sits
on some simple intrusion paths but on neither the minimum-hop nor the
minimum-difficulty route: `legacy_ldap` appears on the cheapest path —
**no**. The high traversal difficulty assigned to
that hop is what keeps it off the optimum, so the pivot an adversary would
*prefer* for its exposure is not the pivot the cost model *selects*. Both
directions of that claim are pinned by tests rather than asserted in prose.

## Traffic detection and severance

The HQ traffic detector residualizes the daily rhythm over the
240-hour series and runs a CUSUM chart; the agent-list
exfiltration burst (window 180–190) is
**yes** — the alarm fires at hour 180,
the first hour of the burst window, with a peak accumulation of
1281.8 standardized units against a decision interval of
5.0. The independently-computed maximum-likelihood change point
agrees at hour 180.

Containment is a min-cut problem: the maximum exfiltration rate from the
registry to the internet is 8.0, and the minimum severance cut
of equal value (8.0) is `sever dmz_mail -> demarc, sever intranet_hub -> vpn_gateway`. Severing
exactly those links stops the exfiltration. The equality is not a property of
this scenario alone: an enumerated sweep over a family of five-node networks —
including ones whose maximum flow requires reverse residual arcs — confirms
`value(cut) == value(flow)` on every member. The flow projection's topology is
derived from the intrusion network (9 directed edges
across 8 nodes), so the two views of the same network
cannot drift.

![MI6 HQ traffic detection — residual series with CUSUM alarm](../../../output/figures/traffic_detection.png){#fig:traffic_detection}

## Fleet exposure and patch schedule

The audited legacy fleet of 5 systems has mean exposure
0.62 and maximum exposure 0.80, with
1 critical systems, yielding an overall fleet risk of
**critical**.

Scheduling the 12 known vulnerabilities under a
daily budget of 1 patch over 30 days
patches all 12, cutting cumulative exposure from a
no-patching baseline of 2377.5 severity-days to
263.8 — a 89% reduction.

Amortizing maintenance windows — charging 0.50× effort
for every patch after the first on an already-open system — closes the same
backlog at 162.1 severity-days, a
93% reduction (all
12 patched). The saving comes from consolidating two
flaws on one box onto a single maintenance slot, which the uncoupled
scheduler could not.

## Estate defense

Of the estate's 7 positions,
3 are choke points (field, mansion, roadgate). Deploying
the 4-agent team across them posts
3 defenders and yields a defensive coverage of
1.00 — the team has slack, so no choke point goes unheld. Silva's
island hideout admits 11 reachable cells behind a
perimeter of 20; its contested approach corridor is
8 cells long, terminating at the hideout cell
(2,6).

Ranking the 3 choke points by betweenness centrality —
the share of all shortest-path traffic through each position — agrees with the
degree ranking on this estate (yes), with
`field` carrying the most traffic. The two priority
orders diverge in general (a path-shaped approach is the counterexample), and
the package provides both.

The flagship figure ([@fig:estate_defense]) maps the estate approach graph,
highlights the choke points, and annotates the assigned defender at each
covered position.

![Skyfall estate choke-point defense plan](../../../output/figures/estate_defense.png){#fig:estate_defense}

Both figures are rendered deterministically to `output/figures/` by
`skyfall.figures`.

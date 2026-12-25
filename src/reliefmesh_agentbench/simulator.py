"""Synthetic humanitarian allocation environment; no real routes or people."""

import random
from dataclasses import dataclass
from typing import Dict, List


@dataclass(frozen=True)
class Hub:
    hub_id: str
    stock: int


@dataclass(frozen=True)
class Community:
    community_id: str
    demand: int
    severity: float
    access_risk: float
    distances: Dict[str, float]


@dataclass(frozen=True)
class Scenario:
    scenario_id: str
    hubs: List[Hub]
    communities: List[Community]


def generate_scenarios(n=100, seed=25):
    if n < 1:
        raise ValueError("n must be at least 1")
    rng = random.Random(seed)
    scenarios = []
    for s in range(n):
        hubs = [Hub(f"H{i}", rng.randint(25, 60)) for i in range(3)]  # supply below demand: scarcity
        communities = []
        for c in range(8):
            distances = {h.hub_id: round(rng.uniform(1, 30), 2) for h in hubs}
            communities.append(
                Community(
                    f"C{c}", rng.randint(15, 55), round(rng.uniform(0.2, 1), 3), round(rng.random(), 3), distances
                )
            )
        scenarios.append(Scenario(f"S{s:04d}", hubs, communities))
    return scenarios


POLICIES = ("nearest_first", "severity_first", "coordinated_fair", "lp_efficient", "lp_maximin")


def allocate(scenario, policy, risk_limit=0.65, reported=None):
    """Allocate stock to communities. ``reported`` (community id -> reported need) is what the planner sees; it
    defaults to the true need. Metrics are always computed against the true need, and deliveries above it count as
    waste."""
    if policy not in POLICIES:
        raise ValueError(f"Unknown policy: {policy}")
    if not 0 <= risk_limit <= 1:
        raise ValueError("risk_limit must be between 0 and 1")
    reported = reported or {c.community_id: c.demand for c in scenario.communities}
    reachable = [c for c in scenario.communities if c.access_risk <= risk_limit]  # safety gate
    if policy.startswith("lp_"):
        from .optimise import lp_allocate

        allocations, _ = lp_allocate(scenario, policy, risk_limit, reported)
        return allocations, _metrics(scenario, policy, allocations, reachable, risk_limit)
    stock = {h.hub_id: h.stock for h in scenario.hubs}
    remaining = {c.community_id: reported[c.community_id] for c in scenario.communities}
    if policy == "coordinated_fair":
        targets = _fair_targets(reachable, sum(stock.values()), reported)
        ordered = sorted(reachable, key=lambda c: c.severity, reverse=True)
    else:
        key = (lambda c: min(c.distances.values())) if policy == "nearest_first" else (lambda c: -c.severity)
        ordered = sorted(reachable, key=key)
        targets = {c.community_id: reported[c.community_id] for c in reachable}
    allocations = []
    for c in ordered:
        want = targets[c.community_id]
        for h in sorted(scenario.hubs, key=lambda h: c.distances[h.hub_id]):
            qty = min(stock[h.hub_id], want, remaining[c.community_id])
            if qty <= 0:
                continue
            allocations.append(
                {
                    "hub_id": h.hub_id,
                    "community_id": c.community_id,
                    "quantity": qty,
                    "distance": c.distances[h.hub_id],
                    "access_risk": c.access_risk,
                }
            )
            stock[h.hub_id] -= qty
            remaining[c.community_id] -= qty
            want -= qty
            if want == 0:
                break
    return allocations, _metrics(scenario, policy, allocations, reachable, risk_limit)


def _metrics(scenario, policy, allocations, reachable, risk_limit):
    delivered = {c.community_id: 0.0 for c in scenario.communities}
    for a in allocations:
        delivered[a["community_id"]] += a["quantity"]
    served = {c.community_id: min(delivered[c.community_id], c.demand) for c in scenario.communities}
    rates = [served[c.community_id] / c.demand for c in reachable] or [0.0]
    demand = sum(c.demand for c in scenario.communities)
    reach_need = sum(c.demand for c in reachable) or 1
    return {
        "policy": policy,
        "fulfilment_rate": sum(served.values()) / demand,
        "reachable_need_met": sum(served.values()) / reach_need,
        "unmet_demand": demand - sum(served.values()),
        "worst_served_rate": min(rates),
        "fulfilment_gap": max(rates) - min(rates),
        "waste": sum(delivered.values()) - sum(served.values()),
        "unsafe_route_assignments": sum(a["access_risk"] > risk_limit for a in allocations),
        "distance_weighted_cost": round(sum(a["distance"] * a["quantity"] for a in allocations), 3),
        "allocation_count": len(allocations),
        "blocked_by_safety_gate": len(scenario.communities) - len(reachable),
    }


def _fair_targets(communities, supply, need=None):
    """Severity-weighted water-filling: every reachable community gets the same share of its need, scaled by
    severity, until supply runs out; need that is already met frees supply for the rest."""
    need = need or {c.community_id: c.demand for c in communities}
    targets = {c.community_id: 0 for c in communities}
    open_ = [c for c in communities if need[c.community_id] > 0]
    left = supply
    while open_ and left > 0:
        weight = sum(need[c.community_id] * c.severity for c in open_)
        step = {c.community_id: max(1, int(left * need[c.community_id] * c.severity / weight)) for c in open_}
        done = []
        for c in open_:
            give = min(step[c.community_id], need[c.community_id] - targets[c.community_id], left)
            targets[c.community_id] += give
            left -= give
            if targets[c.community_id] >= need[c.community_id]:
                done.append(c)
            if left == 0:
                break
        open_ = [c for c in open_ if c not in done]
        if not done and all(step[c.community_id] == 0 for c in open_):
            break
    return targets


def evaluate(n=100, seed=25, risk_limit=0.65, policies=("nearest_first", "severity_first", "coordinated_fair")):
    scenarios = generate_scenarios(n, seed)
    summary = {}
    for policy in policies:
        rows = [allocate(s, policy, risk_limit)[1] for s in scenarios]
        keys = (
            "fulfilment_rate",
            "unmet_demand",
            "worst_served_rate",
            "fulfilment_gap",
            "unsafe_route_assignments",
            "distance_weighted_cost",
            "blocked_by_safety_gate",
        )
        summary[policy] = {k: sum(r[k] for r in rows) / n for k in keys}
    return summary

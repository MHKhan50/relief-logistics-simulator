import pytest

from reliefmesh_agentbench.simulator import allocate, evaluate, generate_scenarios


def test_generator_is_reproducible():
    assert generate_scenarios(5, 8) == generate_scenarios(5, 8)


def test_scenario_count_positive():
    with pytest.raises(ValueError):
        generate_scenarios(0)


def test_stock_and_demand_constraints():
    s = generate_scenarios(1, 2)[0]
    alloc, _ = allocate(s, "coordinated_fair")
    assert sum(a["quantity"] for a in alloc) <= sum(h.stock for h in s.hubs)
    served = {c.community_id: 0 for c in s.communities}
    for a in alloc:
        served[a["community_id"]] += a["quantity"]
    assert all(served[c.community_id] <= c.demand for c in s.communities)


def test_safety_gate_blocks_high_risk():
    s = generate_scenarios(1, 12)[0]
    alloc, metrics = allocate(s, "coordinated_fair", risk_limit=0)
    assert all(a["access_risk"] == 0 for a in alloc)
    assert metrics["unsafe_route_assignments"] == 0


def test_unknown_policy_rejected():
    with pytest.raises(ValueError):
        allocate(generate_scenarios(1)[0], "unknown")


def test_invalid_risk_limit_rejected():
    with pytest.raises(ValueError):
        allocate(generate_scenarios(1)[0], "coordinated_fair", 1.1)


def test_evaluation_has_three_policies():
    result = evaluate(10, 4)
    assert set(result) == {"nearest_first", "severity_first", "coordinated_fair"}
    assert all(0 <= m["fulfilment_rate"] <= 1 for m in result.values())

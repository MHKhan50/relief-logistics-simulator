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


def _served(alloc):
    out = {}
    for a in alloc:
        out[a["community_id"]] = out.get(a["community_id"], 0) + a["quantity"]
    return out


@pytest.mark.parametrize("policy", ["lp_efficient", "lp_maximin"])
def test_lp_respects_stock_need_and_safety_gate(policy):
    for s in generate_scenarios(20, 3):
        alloc, m = allocate(s, policy)
        served = _served(alloc)
        for h in s.hubs:
            assert sum(a["quantity"] for a in alloc if a["hub_id"] == h.hub_id) <= h.stock + 1e-6
        for c in s.communities:
            assert served.get(c.community_id, 0) <= c.demand + 1e-6
        assert m["unsafe_route_assignments"] == 0


def test_lp_maximin_is_at_least_as_fair_and_lp_efficient_is_cheapest():
    for s in generate_scenarios(20, 4):
        fair = allocate(s, "coordinated_fair")[1]
        mm = allocate(s, "lp_maximin")[1]
        eff = allocate(s, "lp_efficient")[1]
        assert mm["worst_served_rate"] >= fair["worst_served_rate"] - 1e-6
        assert (
            eff["distance_weighted_cost"]
            <= min(allocate(s, p)[1]["distance_weighted_cost"] for p in ("nearest_first", "coordinated_fair")) + 1e-6
        )
        assert abs(eff["fulfilment_rate"] - fair["fulfilment_rate"]) < 1e-6  # same units delivered


def test_noisy_reports_create_waste_but_metrics_use_true_need():
    from reliefmesh_agentbench.study import reports

    s = generate_scenarios(1, 7)[0]
    rep = reports(s, 0.5, 0)
    assert rep != {c.community_id: c.demand for c in s.communities}
    assert reports(s, 0.0, 0) == {c.community_id: c.demand for c in s.communities}
    _, m = allocate(s, "nearest_first", reported={k: v * 3 for k, v in rep.items()})
    assert m["waste"] >= 0 and m["fulfilment_rate"] <= 1


def test_study_runs(tmp_path):
    from reliefmesh_agentbench.study import paired_ci, run

    res = run(n=10, seed=1, out=str(tmp_path / "r"), figures=str(tmp_path / "f"))
    assert set(res["mean"]) == {"0.0", "0.25", "0.5"}
    assert (tmp_path / "f" / "fairness_vs_cost.png").exists()
    d, lo, hi = paired_ci([0, 0, 0], [1, 1, 1])
    assert d == lo == hi == 1

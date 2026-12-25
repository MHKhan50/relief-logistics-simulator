"""Policy comparison with paired bootstrap intervals, and robustness to noisy need reports.

Noise: the planner sees reported need = true need x exp(N(0, sigma^2)) (rounded, at least 1), drawn per community
with a fixed seed. Allocation uses the reports; every metric uses the true need, and units sent above true need are
counted as waste.
"""

from __future__ import annotations

import json
import math
import random
from pathlib import Path
from typing import Dict, List

from .simulator import POLICIES, allocate, generate_scenarios

METRICS = (
    "fulfilment_rate",
    "reachable_need_met",
    "worst_served_rate",
    "fulfilment_gap",
    "waste",
    "distance_weighted_cost",
    "unsafe_route_assignments",
    "blocked_by_safety_gate",
)
NOISE = (0.0, 0.25, 0.5)
BLUE, YELLOW, RED, GREEN = "#1f4e9c", "#e8b100", "#c8102e", "#7bc96f"


def reports(scenario, sigma: float, seed: int) -> Dict[str, int]:
    rng = random.Random(f"{scenario.scenario_id}-{sigma}-{seed}")
    return {
        c.community_id: max(1, round(c.demand * math.exp(rng.gauss(0, sigma)))) if sigma else c.demand
        for c in scenario.communities
    }


def paired_ci(a: List[float], b: List[float], n: int = 2000, seed: int = 0) -> List[float]:
    """Mean of b - a with a 95% bootstrap interval over scenarios."""
    rng = random.Random(seed)
    d = [y - x for x, y in zip(a, b)]
    means = sorted(sum(rng.choice(d) for _ in d) / len(d) for _ in range(n))
    return [sum(d) / len(d), means[int(0.025 * n)], means[int(0.975 * n) - 1]]


def run(n: int = 200, seed: int = 25, risk_limit: float = 0.65, out: str = "results", figures: str = "figures"):
    scenarios = generate_scenarios(n, seed)
    rows: Dict[float, Dict[str, List[dict]]] = {}
    for sigma in NOISE:
        rows[sigma] = {p: [allocate(s, p, risk_limit, reports(s, sigma, seed))[1] for s in scenarios] for p in POLICIES}
    mean = {
        str(sg): {p: {k: sum(r[k] for r in rs) / n for k in METRICS} for p, rs in by_p.items()}
        for sg, by_p in rows.items()
    }
    clean = rows[0.0]
    pairs = {
        "lp_maximin_minus_coordinated_fair": ("coordinated_fair", "lp_maximin"),
        "coordinated_fair_minus_nearest_first": ("nearest_first", "coordinated_fair"),
        "lp_efficient_minus_nearest_first": ("nearest_first", "lp_efficient"),
    }
    comparisons = {
        name: {
            k: paired_ci([r[k] for r in clean[a]], [r[k] for r in clean[b]])
            for k in ("worst_served_rate", "distance_weighted_cost")
        }
        for name, (a, b) in pairs.items()
    }
    res = {"scenarios": n, "seed": seed, "risk_limit": risk_limit, "mean": mean, "comparisons": comparisons}
    Path(out).mkdir(parents=True, exist_ok=True)
    (Path(out) / f"study_{n}_seed{seed}.json").write_text(json.dumps(res, indent=1))
    plot(res, Path(figures))
    return res


def plot(res: dict, out: Path) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    out.mkdir(parents=True, exist_ok=True)
    m = res["mean"]["0.0"]
    names = list(POLICIES)
    col = {
        "nearest_first": YELLOW,
        "severity_first": GREEN,
        "coordinated_fair": BLUE,
        "lp_efficient": "#888888",
        "lp_maximin": RED,
    }
    fig, ax = plt.subplots(figsize=(6.4, 4))
    for p in names:
        ax.scatter(m[p]["distance_weighted_cost"], m[p]["worst_served_rate"] * 100, s=90, color=col[p], zorder=3)
        ax.annotate(
            p,
            (m[p]["distance_weighted_cost"], m[p]["worst_served_rate"] * 100),
            xytext=(6, 6),
            textcoords="offset points",
            fontsize=8,
        )
    ax.set_xlabel("distance-weighted transport cost (lower is better)")
    ax.set_ylabel("worst-served reachable community (% of need)")
    ax.set_ylim(0, 100)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(out / "fairness_vs_cost.png", dpi=160)
    plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(9, 3.6))
    for p in ("nearest_first", "coordinated_fair", "lp_maximin"):
        axes[0].plot(
            NOISE,
            [res["mean"][str(s)][p]["worst_served_rate"] * 100 for s in NOISE],
            marker="o",
            lw=2,
            color=col[p],
            label=p,
        )
        axes[1].plot(NOISE, [res["mean"][str(s)][p]["waste"] for s in NOISE], marker="o", lw=2, color=col[p], label=p)
    axes[0].set_ylabel("worst-served community, true need (%)")
    axes[1].set_ylabel("units sent above true need (waste)")
    for ax in axes:
        ax.set_xlabel("noise in need reports (sigma of log-normal error)")
        ax.set_xticks(NOISE)
        ax.spines[["top", "right"]].set_visible(False)
    axes[0].set_ylim(0, 100)
    axes[1].legend(frameon=False, fontsize=8)
    fig.tight_layout()
    fig.savefig(out / "noisy_reports.png", dpi=160)
    plt.close(fig)

"""Optimal allocation by linear programming, as a reference for the rule-based policies.

Decision variables: x[h, c] >= 0, the units sent from hub h to reachable community c. Constraints: hub stock and
(reported) need. Communities behind the safety gate get no variables, so no route through them can be chosen.

* ``lp_efficient``  maximise total units delivered, then minimise distance-weighted cost
* ``lp_maximin``    maximise the minimum coverage (delivered / need) over reachable communities, then total
                    units delivered, then minimise cost (lexicographic, solved as three LPs)

Solved with SciPy's HiGHS backend. Quantities are continuous; the rule policies deliver whole units.
"""

from __future__ import annotations

from typing import Dict, List, Optional, Tuple

import numpy as np
from scipy.optimize import linprog

EPS = 1e-6


def _solve(c, A_ub, b_ub, n):
    r = linprog(c, A_ub=A_ub, b_ub=b_ub, bounds=[(0, None)] * n, method="highs")
    if not r.success:
        raise RuntimeError(r.message)
    return r


def lp_allocate(
    scenario, objective: str, risk_limit: float = 0.65, need: Optional[Dict[str, float]] = None
) -> Tuple[List[dict], Dict[str, float]]:
    if objective not in ("lp_efficient", "lp_maximin"):
        raise ValueError(objective)
    need = need or {c.community_id: c.demand for c in scenario.communities}
    hubs = scenario.hubs
    reach = [c for c in scenario.communities if c.access_risk <= risk_limit and need[c.community_id] > 0]
    if not reach:
        return [], {}
    H, C = len(hubs), len(reach)
    nx = H * C
    idx = lambda h, c: h * C + c  # noqa: E731
    dist = np.array([[reach[c].distances[hubs[h].hub_id] for c in range(C)] for h in range(H)]).ravel()
    rows, rhs = [], []
    for h in range(H):  # stock
        r = np.zeros(nx)
        r[[idx(h, c) for c in range(C)]] = 1
        rows.append(r)
        rhs.append(hubs[h].stock)
    for c in range(C):  # need
        r = np.zeros(nx)
        r[[idx(h, c) for h in range(H)]] = 1
        rows.append(r)
        rhs.append(need[reach[c].community_id])
    A, b = np.array(rows), np.array(rhs, float)
    if objective == "lp_efficient":
        total = -_solve(-np.ones(nx), A, b, nx).fun
        A2, b2 = np.vstack([A, -np.ones(nx)]), np.append(b, -(total - EPS))
        x = _solve(dist, A2, b2, nx).x
    else:
        # variables x plus z (minimum coverage); maximise z subject to sum_h x[h,c] >= z * need_c
        Az = np.hstack([A, np.zeros((len(b), 1))])
        cover = []
        for c in range(C):
            r = np.zeros(nx + 1)
            r[[idx(h, c) for h in range(H)]] = -1
            r[-1] = need[reach[c].community_id]
            cover.append(r)
        Az = np.vstack([Az, cover])
        bz = np.append(b, np.zeros(C))
        cz = np.zeros(nx + 1)
        cz[-1] = -1
        r = linprog(cz, A_ub=Az, b_ub=bz, bounds=[(0, None)] * nx + [(0, 1)], method="highs")
        z = r.x[-1]
        floor = []
        for c in range(C):  # every community keeps at least z of its need
            row = np.zeros(nx)
            row[[idx(h, c) for h in range(H)]] = -1
            floor.append(row)
        A2 = np.vstack([A, floor])
        b2 = np.append(b, [-(z - EPS) * need[reach[c].community_id] for c in range(C)])
        total = -_solve(-np.ones(nx), A2, b2, nx).fun
        A3, b3 = np.vstack([A2, -np.ones(nx)]), np.append(b2, -(total - EPS))
        x = _solve(dist, A3, b3, nx).x
    alloc = []
    for h in range(H):
        for c in range(C):
            q = x[idx(h, c)]
            if q > 1e-6:
                alloc.append(
                    {
                        "hub_id": hubs[h].hub_id,
                        "community_id": reach[c].community_id,
                        "quantity": float(q),
                        "distance": reach[c].distances[hubs[h].hub_id],
                        "access_risk": reach[c].access_risk,
                    }
                )
    return alloc, {}

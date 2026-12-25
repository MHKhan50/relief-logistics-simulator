import argparse
import json
from dataclasses import asdict

from .simulator import POLICIES, allocate, evaluate, generate_scenarios


def main():
    p = argparse.ArgumentParser(prog="reliefmesh")
    sub = p.add_subparsers(dest="command", required=True)
    sub.add_parser("demo")
    ev = sub.add_parser("evaluate")
    ev.add_argument("--scenarios", type=int, default=100)
    ev.add_argument("--seed", type=int, default=25)
    ev.add_argument("--risk-limit", type=float, default=0.65)
    st = sub.add_parser("study", help="all five policies, paired intervals and noisy need reports")
    st.add_argument("--scenarios", type=int, default=200)
    st.add_argument("--seed", type=int, default=25)
    st.add_argument("--risk-limit", type=float, default=0.65)
    st.add_argument("--out", default="results")
    st.add_argument("--figures", default="figures")
    a = p.parse_args()
    if a.command == "study":
        from .study import run

        print(json.dumps(run(a.scenarios, a.seed, a.risk_limit, a.out, a.figures)["comparisons"], indent=2))
        return
    if a.command == "demo":
        s = generate_scenarios(1, 25)[0]
        alloc, metrics = allocate(s, "coordinated_fair")
        print(json.dumps({"scenario": asdict(s), "allocations": alloc, "metrics": metrics}, indent=2))
    else:
        print(
            json.dumps(
                {
                    "scenarios": a.scenarios,
                    "seed": a.seed,
                    "risk_limit": a.risk_limit,
                    "results": evaluate(a.scenarios, a.seed, a.risk_limit, POLICIES),
                },
                indent=2,
            )
        )


if __name__ == "__main__":
    main()

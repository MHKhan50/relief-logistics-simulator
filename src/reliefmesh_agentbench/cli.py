import argparse
import json
from dataclasses import asdict

from .simulator import allocate, evaluate, generate_scenarios


def main():
    p = argparse.ArgumentParser(prog="reliefmesh")
    sub = p.add_subparsers(dest="command", required=True)
    sub.add_parser("demo")
    ev = sub.add_parser("evaluate")
    ev.add_argument("--scenarios", type=int, default=100)
    ev.add_argument("--seed", type=int, default=25)
    ev.add_argument("--risk-limit", type=float, default=0.65)
    a = p.parse_args()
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
                    "results": evaluate(a.scenarios, a.seed, a.risk_limit),
                },
                indent=2,
            )
        )


if __name__ == "__main__":
    main()

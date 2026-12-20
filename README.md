# Relief Logistics Simulator (ReliefMesh)

[![CI](https://github.com/MHKhan50/relief-logistics-simulator/actions/workflows/ci.yml/badge.svg)](https://github.com/MHKhan50/relief-logistics-simulator/actions/workflows/ci.yml)

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25128678.svg)](https://doi.org/10.5281/zenodo.25128678)

**When relief supplies cannot cover every community's need and some communities cannot be reached safely, how do
allocation rules differ in who gets served?**

Version `0.1.0` · Python 3.9+ · standard library only · synthetic scenarios

A reproducible simulator of scarce relief allocation from three hubs to eight communities. Each community has a
need, a severity and an access risk. A **safety gate** blocks deliveries to communities whose access risk is above a
limit (0.65 by default), and nothing is ever routed through a blocked area. Supply is set below total need, so
choices matter.

| Policy | Rule |
|---|---|
| `nearest_first` | serve the communities closest to a hub first |
| `severity_first` | serve the most severe communities first |
| `coordinated_fair` | severity-weighted water-filling: every reachable community gets the same severity-weighted share of its need, until supply runs out |

Synthetic data only. This is not a dispatch tool. It names no real places or routes, and its outputs must never be
used to send people or aid.

## Results (200 scenarios, seed 25)

| Policy | aid delivered (share of all need) | worst-served reachable community | gap best−worst | distance-weighted cost |
|---|---|---|---|---|
| nearest_first | 43.9% | 22.4% | 0.776 | 1,201 |
| severity_first | 43.9% | 22.2% | 0.778 | 1,454 |
| **coordinated_fair** | 43.9% | **48.5%** | **0.427** | 1,386 |

![Aid delivered and worst-served community by policy](figures/fairness.png)

On average 2.8 of the 8 communities per scenario are behind the safety gate and receive nothing under any policy.
There are no unsafe assignments. Raw numbers are in `results/evaluate_200_seed25.json`.

What this shows:
1. **The rule does not change how much aid is delivered, only who receives it.** All supply is used under every
   policy, so total delivery is identical.
2. **Fair sharing roughly doubles what the worst-served community receives** (22% to 49% of its need) and halves the
   gap between communities. It costs 15% more transport distance than nearest-first.
3. **Severity-first, without sharing, is not fairer.** It hands everything to the most severe communities in turn and
   costs the most distance.
4. **The largest inequity is access, not allocation.** Communities behind the safety gate get nothing whatever the
   rule. A real system has to make that trade-off visible to people, not hide it inside an optimiser.

## Limitations and next steps
- The scenarios are synthetic and cover one period, with no transport capacity, vehicles or time windows.
- Next steps:
  - multi-period stock;
  - noisy need reports;
  - an optimisation (MILP) comparator;
  - paired bootstrap intervals;
  - scenarios parameterised from public humanitarian data (OCHA HDX) instead of uniform random draws.

## Run
```bash
python3 -m pip install -e ".[dev]" && pytest -q
reliefmesh demo
reliefmesh evaluate --scenarios 200 --seed 25
```

## Licence and citation
MIT. See `CITATION.cff` and `REFERENCES.md`.

## Development

```bash
make install   # dependencies
make test      # unit tests
make lint      # ruff lint and format check
make run       # reliefmesh --help
make docker    # build the image and run the CLI
```

Every push runs lint and tests on Python 3.10 and 3.12 (GitHub Actions).

## Authors

**Muzammal Hussain**

Software engineer, data scientist and AI researcher based in Glasgow, United Kingdom (ORCID: [0009-0001-2570-5686](https://orcid.org/0009-0001-2570-5686)).

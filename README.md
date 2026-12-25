# Relief Logistics Simulator (ReliefMesh)

[![CI](https://github.com/MHKhan50/relief-logistics-simulator/actions/workflows/ci.yml/badge.svg)](https://github.com/MHKhan50/relief-logistics-simulator/actions/workflows/ci.yml)

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25128678.svg)](https://doi.org/10.5281/zenodo.25128678)

**When relief supplies cannot cover every community's need and some communities cannot be reached safely, how do
allocation rules differ in who gets served? How far are simple rules from the optimum? And what happens when the
need reports themselves are wrong?**

Version `0.2.0` · Python 3.10+ · SciPy (linear programming), matplotlib for figures · synthetic scenarios, seconds
on a laptop

A reproducible simulator of scarce relief allocation from three hubs to eight communities. Each community has a
need, a severity and an access risk. A **safety gate** blocks deliveries to communities whose access risk is above a
limit (0.65 by default), and nothing is ever routed through a blocked area. Supply is set below total need, so
choices matter.

Synthetic data only. This is not a dispatch tool. It names no real places or routes, and its outputs must never be
used to send people or aid.

## Key findings (200 scenarios, seed 25)

1. **The fair-sharing heuristic is beaten on both fairness and cost.** A linear programme that maximises the
   worst-served community's coverage gives that community 71.4% of its need, against 48.5% for severity-weighted
   water-filling.
   - Fairness: +23.0 points (95% interval +21.2 to +24.8).
   - Cost: 165 units lower (interval −191 to −142).
2. **Optimising cost alone saves a fifth of the transport.** With the same units delivered, the cost-minimising LP
   costs 966 against 1,201 for nearest-first (−234, interval −267 to −204).
3. **Noisy need reports erode fairness fastest where it was highest.**
   - With log-normal report errors (σ = 0.5), the maximin LP's worst-served community falls from 71% to 38% of true
     need.
   - Nearest-first sends 24 units a scenario to communities that did not need them.
   - Sharing policies waste less than half as much (7 to 10 units) and deliver more of the true need.
4. **Access is the largest inequity.** On average 2.8 of the 8 communities per scenario are behind the safety gate
   and receive nothing under any rule. A real system has to make that trade-off visible, not hide it inside an
   optimiser.

## Policies

| Policy | Rule |
|---|---|
| `nearest_first` | serve the communities closest to a hub first |
| `severity_first` | serve the most severe communities first |
| `coordinated_fair` | severity-weighted water-filling: every reachable community gets the same severity-weighted share of its need until supply runs out |
| `lp_efficient` | linear programme: deliver as much as possible, then minimise distance-weighted cost |
| `lp_maximin` | linear programme: maximise the minimum coverage (delivered ÷ need) of reachable communities, then total delivery, then minimise cost |

The LPs are solved with SciPy's HiGHS backend. Quantities are continuous, while the rules deliver whole units.

## Results (200 scenarios, seed 25, exact need reports)

| Policy | Aid delivered (share of all need) | Reachable need met | Worst-served reachable community | Gap best−worst | Distance-weighted cost |
|---|---|---|---|---|---|
| nearest_first | 43.9% | 71.4% | 22.4% | 0.776 | 1,201 |
| severity_first | 43.9% | 71.4% | 22.2% | 0.778 | 1,454 |
| coordinated_fair | 43.9% | 71.4% | 48.5% | 0.427 | 1,386 |
| lp_efficient | 43.9% | 71.4% | 25.9% | 0.740 | **966** |
| **lp_maximin** | 43.9% | 71.4% | **71.4%** | **0.000** | 1,221 |

![Fairness against cost](figures/fairness_vs_cost.png)

Every policy uses all the supply, so the rule changes who receives aid, not how much. With exact reports, the maximin
LP gives every reachable community the same share. Note that `coordinated_fair` weights by severity and `lp_maximin`
does not, so the two express different value judgements as well as different algorithms.

**Noisy need reports.** The planner sees reported need = true need × exp(N(0, σ²)). Every metric is computed on the
true need, and units above true need count as waste.

| σ | Worst-served: nearest / fair / maximin | Waste (units): nearest / fair / maximin | Reachable need met: nearest / fair / maximin |
|---|---|---|---|
| 0 | 22.4% / 48.5% / 71.4% | 0 / 0 / 0 | 71.4% / 71.4% / 71.4% |
| 0.25 | 18.6% / 42.7% / 53.0% | 10.7 / 4.3 / 2.5 | 65.3% / 68.6% / 69.6% |
| 0.5 | 14.5% / 33.1% / 38.0% | 23.6 / 9.9 / 7.2 | 56.6% / 63.7% / 65.2% |

![Noisy need reports](figures/noisy_reports.png)

Raw numbers: `results/study_200_seed25.json` and `results/evaluate_200_seed25.json`.

## Limitations

- The scenarios are synthetic and cover one period, with no vehicles, capacities or time windows.
- Report noise is independent per community. Real reporting errors are often correlated, for example when a whole
  area is under-assessed.
- The severity weighting and the maximin goal are value choices that responders, not a model, should make.

## Run
```bash
python3 -m pip install -e ".[dev]" && pytest -q
reliefmesh demo
reliefmesh evaluate --scenarios 200 --seed 25
reliefmesh study --scenarios 200 --seed 25          # five policies, paired intervals, noisy reports, figures
```

## Changelog

- **0.2.0:**
  - added two linear-programming references (efficient and maximin)
  - added the noisy need-report study, with waste measured against true need
  - added paired bootstrap intervals over scenarios
  - added figures, the `study` command and 12 tests
- **0.1.0:** three rule-based policies and the safety gate.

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

Every push runs lint and tests on GitHub Actions.

## Authors

**Muzammal Hussain**

Software engineer, data scientist and AI researcher based in Glasgow, United Kingdom (ORCID: [0009-0001-2570-5686](https://orcid.org/0009-0001-2570-5686)).

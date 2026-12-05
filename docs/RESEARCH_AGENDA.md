# ReliefMesh Research Agenda

## Research question
Can coordinated agents improve equitable humanitarian resource allocation under uncertain demand, constrained stock and disrupted access?

## Hypotheses
- H1: Equity-aware coordination improves worst-served community fulfilment over nearest-first allocation.
- H2: Explicit access-risk gating prevents assignments above the benchmark threshold.
- H3: Equity gains may trade off against aggregate fulfilment or transport cost; report the trade-off transparently.

## Experimental protocol
1. Run paired scenarios over at least 30 independent seeds.
2. Evaluate every policy on identical scenarios.
3. Use scenario-level bootstrap confidence intervals and effect sizes.
4. Ablate equity scoring, stock coordination and safety gating.
5. Stress-test stock scarcity, demand skew and risk thresholds.
6. Add a mathematically specified optimisation/MILP baseline.

## Future paper structure
Introduction; related work; benchmark design; agent architecture; experimental protocol; results; ablations; limitations and governance; conclusion.

## Limitations
Risk values and routes are synthetic and do not indicate real-world safety. Simulator performance does not demonstrate lives saved or field effectiveness. External humanitarian practitioners and affected communities must guide any real adaptation.

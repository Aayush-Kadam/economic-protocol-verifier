# Restricted exact two-stage EIR verification pilot

This is an additive private research module, not production EPV semantics, a Lean theorem, an Alethe certificate, or a change in V1/V2/V3 assurance. The exact EPV baseline is main commit 244660b600954d5ecd3dc0df4ea0172cf2643ed8. No old files, proof artifacts or CLI behavior changed. For reproducibility, use Python 3.12 and this exact checkout; copy the three research files into research/two_stage and run:

```sh
PYTHONPATH=src python -B research/two_stage/benchmark.py
```

The benchmark itself needs only standard-library Python and EPV EIR source. The unchanged EPV suite was run under its pinned free cvc5 1.4.1 and z3-solver 5.1.0.0 dependencies: 173 tests, 162 pass, 11 preexisting Carcara-unavailable skips. No V3 certification claim.

## Exact semantics

Two stages, two ordered bidders, one independently valued indivisible good per stage, additive exact quasi-linear payoffs. The first-stage winner index is public state s in {0,1}; it selects one of two second-stage models. The acting bidder's two types are fixed independently of state. Each declared mechanism is a deterministic EIR instance; freeze finite outcome and utility tables, require identical ordered agents and identical type/report domains (one to eight distinct integer values), one-hot allocation and true Boolean feasibility, and EIR utility agreement with the stipulated valuation-minus-transfer formula. Assumed deterministic, pure stage callbacks; a captured table does not establish future conformance of mutable callbacks or resistance to hostile direct dataclass construction. Use the freeze factory, not unvalidated direct objects. No arbitrary histories, participation, shared wealth, repeated good, randomness, private information, equilibrium selection or multi-agent strategy proof.

For any fixed deterministic opponent policy o=(o0,o_1(s)) and tag types theta0,theta1, define
M(s)=max_y u_1(theta1,y,o_1(s);s).
The exact best unilateral total payoff is
max_x [u_0(theta0,x,o0)+M(s(x))].
Proof: conditional on each root report x, public state is deterministic and a feasible stage2 report attains its independent finite maximum. Any deterministic path payoff is bounded by that continuation maximum; selecting both maximizing reports attains equality. Randomization cannot raise a maximum when the opponent policy is fixed and known in this conditional comparison. Truthful total payoff uses root report theta0 and subsequent report theta1 at the truthful state. Exact nonnegative difference is the tag's optimal gain in this restricted complete-information model. Enumerating all root and winner-state opponent report programs verifies the declared policy class only, not game-theoretic dominance against arbitrary full-history programs, Bayesian optimality, subgame-perfect or equilibrium existence.

## Why stagewise truthfulness is insufficient

If each stage is truthful-optimal for the fixed opponent report and state, M(s) is truthful stage2 payoff, but global truth is optimal iff the stage1 truthful margin covers every possible continuation gain:
u0(theta0,theta0,o0)-u0(theta0,x,o0) >= M(s(x))-M(s(theta0)).
In particular, identical truthful-optimal stage2 rules and state-independent opponent stage2 report make M(s) constant, so stagewise truthfulness composes. Constant continuation utility suffices even if state changes. This is an elementary restricted composition property, not novel general incentive theory.

Two adverse examples are important:
- Both stages second price, types (1,1) for bidder0, opponent first report1, continuation reports1 after winner0 and0 after winner1. Truthful root ties and wins at price1, next ties/wins at price1, total0. Report0 first loses, next faces0 and can win at price0, total1. Each stage separately DSIC, but the fixed opponent program reacts to public state. This refutes the *initial benchmark expectation* that identical stage rules imply truthfulness under arbitrary winner-state opponent reports.
- First stage SP, second-stage branch0 SP and branch1 fixed bidder0 free. With acting bidder0 types (2,2), opponent root1 and both continuation reports3, truth yields first surplus1 then loses SP, total1; misreport0 first loses but obtains second-stage fixed item free, total2. Opponent continuation is state-independent; selection of a different mechanism creates the incentive. Both branches individually DSIC. No claim of general mechanism repair.

The initial benchmark assertion failing on the first phenomenon is preserved, not hidden. The final benchmark changes only that incorrect expected assertion and separately reports the already-enumerated o_1(0)=o_1(1) subset. EIR stage model, direct reference formulas, families, all cases and all adverse results unchanged. Both independent-stage SP and contingent-stage SP/fixed models remain scoped observations, not claims of unrestricted multi-stage truthfulness.

## Frozen execution

Domains {0,1}, {0,1,2}, {0,1,2,3}; four fixed families; both bidders, all stage-specific type pairs and all opponent report triples. Actual 10,392 comparisons DP vs independent exhaustive report-pair formula matched truthful and best payoff, state and deterministic attaining reports. 149,592 exhaustive report pairs, 2,376 separate stage DSIC comparisons, 11 malformed comparison/structure refusals. Each family 2,598 cases, 706 state-independent opponent cases:
- repeated SP: 168 profitable total deviations, zero among state-independent; both isolated stages DSIC;
- SP with state-contingent SP/fixed0: 223 profitable,59 state-independent; all isolated stages DSIC;
- SP with identical fixed0 continuation: zero in either;
- first-price root with SP continuation: 836 profitable,184 state-independent; first-price root not DSIC.
Counts are complete enumeration of synthetic declared finite domains, not observed bidder behavior.

Five independently implemented deliberate formula mutants: ignore transition, omit first root choice, use report as value, reverse transfer sign, restrict second-stage best response to truthful. First four differ on 559,1,023,7,529,8,086 controls respectively (count by truthful or optimal payoff comparison); second-truthful-only survives on every case because all frozen second-stage rules are DSIC. Do not claim a 5/5 mutation kill, or general sequential coverage. Original red expectation, exact final source and full receipt remain included.

The native regression suite also executes seven dedicated research tests, including the unchanged full entry point, independently checked adverse cases, strict structure/utility refusals and a separate synthetic first-price second-stage capability control. That last control demonstrates a profitable second-stage deviation outside the frozen benchmark cohort and does not overwrite the surviving truthful-only mutant. Existing CI already runs unittest discovery on Linux and Windows and the separately pinned proof-checker job. No workflow, old trust boundary, historical artifacts or proof gate changes are needed. The actual Linux integration run is reported in the private evidence manifest; hosted CI must still run on a review branch. No public action or general sequential DSIC claim.

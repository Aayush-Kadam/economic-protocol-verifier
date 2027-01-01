# Restricted Lean translation correctness pilot

This additive research artifact does not change EPV CLI, production semantics,
assurance labels, historical proofs, or trusted translation boundary. The theorem
covers a separate modeled fragment, not arbitrary EPL or the entire compiler.

## Scope

Two ordered bidders, one indivisible item allocated to the highest report,
first bidder wins ties; quasi-linear private value, integer signed transfers.
Payments are second highest, own report, winner subsidy one, or zero.
The Lean proof uses unbounded mathematical integers; the DSIC interpretation
requires truthful reporting to be feasible. The benchmark uses equal type and
report domains. No reserves, callbacks, general rational domains, >2 bidders,
sequential mechanisms or unbounded synthesis are proved.

Three kernel-checked statements in `RestrictedAuction.lean` prove:
(1) utility evaluation of a small compiled AST equals direct reference utility;
(2) a compiled profitable-deviation Boolean iff reference improvement with
unchanged true type; (3) equivalence of finite universally quantified predicates
on arbitrary agent/type/report lists. The last statement is not a proof of
Python list enumeration or serialized SMT. No economic truth follows from
translation correctness alone. Standard Lean dependencies are `propext` and
`Quot.sound`; no admissions.

## Reproduce

Validated against EPV commit `ffa8f30f3469e3a76e7cfc00b8118b830007ea25`.
Use official Lean 4.19.0 (release commit 6caaee842e94, Linux x86_64 tested)
from https://github.com/leanprover/lean4/releases/tag/v4.19.0 .
The previously downloaded official Linux release archive had locally measured
SHA256 `6fe3ce97a58f44e2b3567d455b994eacec5bfe9ae7774f2a573444480ba813fe`
(not an independently vendor-signed digest). Toolchain and generated .olean
are deliberately not vendored. Install the repository's existing pinned Python
requirements using Python 3.12, then run from repository root:

```sh
python -m pip install -r requirements-lock.txt
python -B research/restricted_auction/benchmark.py --lean /path/to/lean
```

The harness invokes Lean directly from source, checks all three reported axiom
lists, and compares the fresh exporter against an independent sorting-based
Python reference, exact EPL parsing/elaboration, grounded property cases, V1
verdicts, and installed Z3/cvc5 adapters. It checks all 3,480 distinct Cartesian
DSIC comparisons over four rules and four integer domains: {0}, {-1,0,1},
{0,1,2,3}, {-3,...,3}. Each of 32 actual solver checks must have the correct
status; SAT witnesses must refer to a profitable case. Six deliberate Python
reference mutants must differ (including a missing case). The harness is
unoptimized Python only because assertions are required; it is not a release
or proof certificate checker.

The independent private review reproduced 3,480 comparisons, all 32 solver
checks, six reference mutants and five source-level Lean compiler mutants.
The prior full baseline suite ran 162 tests, 151 passed and 11 skipped due
to unavailable Carcara. These historical counts are not substitutes for a
fresh local run.

## Remaining trust

Production `compile_property` uses a shared Python EIR evaluator to ground the
numeric witness predicates, and actual SMT adapters encode these grounded
comparisons. This benchmark is differential validation across that bridge,
not a proof of parser/elaborator, enumeration, grounding, SMT encoding or
Carcara proof certificates. Full compiler correctness, composed/sequential
protocols and bounded synthesis proof are still unresolved. Original V1/V2/V3
assurance gates remain unchanged. No universal or empirical market claims.

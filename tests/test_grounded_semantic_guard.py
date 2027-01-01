"""Fail-closed compatibility controls for the finite-grounded auction compiler."""
import itertools
import unittest
from dataclasses import replace
from fractions import Fraction as F

from epv.benchmarks import second_price_auction, double_allocation_mechanism
from epv.compiler import compile_property, Predicate, WitnessCase
from epv.eir import Allocation, Outcome
from epv.properties import check_feasibility, check_allocative_efficiency
from epv.proofs import proof_problem, _violations
from epv.replay import replay_case
from epv.result import Status
from epv.solvers import solve_z3, solve_cvc5, SolverStatus

ALLOC=tuple(Allocation(q) for q in itertools.product((0,1),repeat=2))
BASE=second_price_auction((0,1))
def tabulated(seq,mask,comparators=None):
    profiles=tuple(BASE.domain.report_profiles())
    table=dict(zip(profiles,seq,strict=True))
    def rule(reports):
        return Outcome("table",ALLOC[table[reports]],(F(0),F(0)))
    def feasible(allocation):
        return bool(mask & (1<<ALLOC.index(allocation)))
    return replace(BASE,rule=rule,feasible=feasible,
                   feasible_allocations=tuple(comparators or BASE.feasible_allocations))

class GroundedSemanticGuardTests(unittest.TestCase):
    def test_false_unsat_rejected_before_solver(self):
        m=replace(BASE,feasible=lambda x:sum(x.quantities)==0)
        self.assertIs(check_feasibility(m).status,Status.FALSIFIED)
        self.assertEqual(sum(_violations(m,'feasibility')),4)
        with self.assertRaisesRegex(ValueError,'single-item predicate disagrees'):
            compile_property(m,'feasibility')
    def test_false_sat_rejected_before_solver(self):
        m=replace(double_allocation_mechanism((0,1)),feasible=lambda _:True)
        self.assertIs(check_feasibility(m).status,Status.BOUNDED_VERIFIED)
        self.assertEqual(sum(_violations(m,'feasibility')),0)
        with self.assertRaisesRegex(ValueError,'single-item predicate disagrees'):
            compile_property(m,'feasibility')
    def test_non_boolean_callback_rejected(self):
        m=replace(BASE,feasible=lambda _:1)
        with self.assertRaisesRegex(ValueError,'single-item predicate disagrees'):
            compile_property(m,'feasibility')
    def test_independent_exhaustive_table_contract(self):
        accepted=rejected=cases=0
        for mask in range(16):
            for seq in itertools.product(range(4),repeat=4):
                m=tabulated(seq,mask)
                expected=tuple(not bool(mask&(1<<i)) for i in seq)
                legacy=tuple(i==3 for i in seq)
                self.assertEqual(tuple(_violations(m,'feasibility')),expected)
                if expected!=legacy:
                    with self.assertRaisesRegex(ValueError,'single-item predicate disagrees'):
                        compile_property(m,'feasibility')
                    rejected+=1
                else:
                    problem=compile_property(m,'feasibility')
                    self.assertEqual(tuple(c.predicate.holds() for c in problem.cases),expected)
                    self.assertEqual(tuple(replay_case(m,'feasibility',c) for c in problem.cases),expected)
                    accepted+=1;cases+=len(problem.cases)
        self.assertEqual((accepted,rejected,cases),(680,3416,2720))
    def test_valid_historical_solver_controls(self):
        for m,expected in [(BASE,SolverStatus.UNSAT),(double_allocation_mechanism((0,1)),SolverStatus.SAT)]:
            p=compile_property(m,'feasibility')
            for f in (solve_z3,solve_cvc5):
                result=f(p);self.assertIs(result.status,expected)
                if expected is SolverStatus.SAT:self.assertTrue(replay_case(m,'feasibility',p.cases[result.case_index]))
    def test_comparator_invalid_refuses_all_efficiency_paths(self):
        m=replace(BASE,feasible=lambda x:sum(x.quantities)==1)
        case=WitnessCase(Predicate('>',F(1),F(0)),{'true_types':('1','0'),'alternative_index':0})
        for f in (lambda:check_allocative_efficiency(m),lambda:compile_property(m,'allocative_efficiency'),
                  lambda:proof_problem(m,'allocative_efficiency'),lambda:replay_case(m,'allocative_efficiency',case)):
            with self.assertRaisesRegex(ValueError,'comparison allocation is infeasible'):f()
    def test_invalid_later_comparator_prevalidated_before_early_falsification(self):
        m=replace(second_price_auction((1,2)),rule=lambda _:Outcome('none',Allocation((0,0)),(0,0)),
                  feasible_allocations=(Allocation((1,0)),Allocation((1,1))))
        # On first type profile (1,1), first comparator beats empty outcome; later comparator is invalid.
        for f in (lambda:check_allocative_efficiency(m),lambda:compile_property(m,'allocative_efficiency'),
                  lambda:proof_problem(m,'allocative_efficiency')):
            with self.assertRaisesRegex(ValueError,'comparison allocation is infeasible'):f()
    def test_wrong_arity_comparator(self):
        m=replace(BASE,feasible_allocations=(Allocation((0,)),))
        with self.assertRaisesRegex(ValueError,'invalid arity'):compile_property(m,'allocative_efficiency')
    def test_independent_valid_efficiency_parity(self):
        m=replace(BASE,feasible_allocations=(Allocation((0,0)),Allocation((0,1)),Allocation((1,0))))
        p=compile_property(m,'allocative_efficiency')
        self.assertEqual(tuple(c.predicate.holds() for c in p.cases),tuple(_violations(m,'allocative_efficiency')))
        self.assertEqual(tuple(c.predicate.holds() for c in p.cases),tuple(replay_case(m,'allocative_efficiency',c) for c in p.cases))
        self.assertEqual(check_allocative_efficiency(m).status,Status.BOUNDED_VERIFIED)
    def test_relative_welfare_does_not_certify_feasibility(self):
        # This deliberately invalid historical mechanism has both bidders allocated.
        # Relative welfare is not improved by any single-item comparison at nonnegative types.
        m=double_allocation_mechanism((0,1))
        self.assertIs(check_feasibility(m).status,Status.FALSIFIED)
        self.assertIs(check_allocative_efficiency(m).status,Status.BOUNDED_VERIFIED)
        for prop,expected in [('feasibility',SolverStatus.SAT),('allocative_efficiency',SolverStatus.UNSAT)]:
            problem=compile_property(m,prop)
            truth=tuple(_violations(m,prop))
            self.assertEqual(tuple(case.predicate.holds() for case in problem.cases),truth)
            self.assertEqual(tuple(replay_case(m,prop,case) for case in problem.cases),truth)
            self.assertEqual(any(truth),expected is SolverStatus.SAT)
            for solver in (solve_z3,solve_cvc5):
                self.assertIs(solver(problem).status,expected)

    def test_non_boolean_v1_v3_truthiness_not_cross_assured(self):
        m=replace(BASE,feasible=lambda _:1)
        self.assertIs(check_feasibility(m).status,Status.BOUNDED_VERIFIED)
        self.assertFalse(any(_violations(m,'feasibility')))
        with self.assertRaisesRegex(ValueError,'single-item predicate disagrees'):
            compile_property(m,'feasibility')
        for f in (lambda:check_allocative_efficiency(m),lambda:compile_property(m,'allocative_efficiency'),
                  lambda:proof_problem(m,'allocative_efficiency')):
            with self.assertRaisesRegex(ValueError,'comparison allocation is infeasible'):f()

if __name__=='__main__':unittest.main()

"""Narrow native regression for the separate two-stage research fragment."""
from __future__ import annotations

import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest
from dataclasses import replace
from fractions import Fraction as F

from epv.benchmarks import (
    always_agent_zero_mechanism,
    double_allocation_mechanism,
    first_price_auction,
    second_price_auction,
)

ROOT = Path(__file__).resolve().parents[1]
RESEARCH = ROOT / "research" / "two_stage"
SPEC = importlib.util.spec_from_file_location("epv_two_stage_research_test", RESEARCH / "composition.py")
if SPEC is None or SPEC.loader is None:
    raise RuntimeError("Could not load the research fixture")
MODULE = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)
TwoStage, Stage, Policy = MODULE.TwoStage, MODULE.Stage, MODULE.Policy


class TwoStageResearchTests(unittest.TestCase):
    def test_frozen_stage_is_immutable_and_exact(self):
        stage = Stage.freeze(second_price_auction((0, 1, 2)))
        row = stage.row(0, F(2), F(1))
        self.assertEqual((row.winner, row.transfers), (0, (F(1), F(0))))
        self.assertEqual(stage.payoff(0, F(2), F(2), F(1)), F(1))
        with self.assertRaises(TypeError):
            stage.table[(F(0), F(0))] = row

    def test_repeated_sp_state_independent_opponent(self):
        d = (0, 1, 2, 3)
        model = TwoStage.freeze(second_price_auction(d), (second_price_auction(d), second_price_auction(d)))
        for agent in (0, 1):
            for theta0 in d:
                for theta1 in d:
                    for first in d:
                        for later in d:
                            out = model.compare(agent, theta0, theta1, Policy(F(first), F(later), F(later)))
                            self.assertEqual(out.gain, F(0))

    def test_same_sp_rules_state_dependent_opponent_counterexample(self):
        d = (0, 1)
        model = TwoStage.freeze(second_price_auction(d), (second_price_auction(d), second_price_auction(d)))
        out = model.compare(0, 1, 1, Policy(F(1), F(1), F(0)))
        self.assertEqual((out.truthful, out.optimal, out.gain), (F(0), F(1), F(1)))
        self.assertEqual((out.truthful_state, out.optimal_state, out.first_report), (0, 1, F(0)))

    def test_stagewise_dsic_contingent_rule_counterexample(self):
        d = (0, 1, 2, 3)
        model = TwoStage.freeze(second_price_auction(d), (second_price_auction(d), always_agent_zero_mechanism(d)))
        out = model.compare(0, 2, 2, Policy(F(1), F(3), F(3)))
        self.assertEqual((out.truthful, out.optimal, out.gain), (F(1), F(2), F(1)))
        self.assertEqual((out.truthful_state, out.optimal_state, out.first_report), (0, 1, F(0)))

    def test_second_stage_optimization_separate_capability_control(self):
        # Not part of the unchanged preregistered mutation cohort: a non-DSIC
        # second stage demonstrates that the optimizer cannot force truth there.
        d = (0, 1, 2)
        model = TwoStage.freeze(always_agent_zero_mechanism(d), (first_price_auction(d), first_price_auction(d)))
        out = model.compare(0, 0, 2, Policy(F(0), F(1), F(1)))
        self.assertEqual((out.truthful, out.optimal, out.gain, out.second_report), (F(0), F(1), F(1), F(1)))

    def test_reject_unsupported_stage_semantics_and_invalid_inputs(self):
        d = (0, 1, 2)
        sp = second_price_auction(d)
        for bad in (
            double_allocation_mechanism(d),
            replace(sp, feasible=lambda allocation: 1),
            replace(sp, value=lambda agent, theta, allocation: F(99)),
        ):
            with self.subTest(bad=bad.name):
                with self.assertRaises(ValueError):
                    Stage.freeze(bad)
        with self.assertRaises(ValueError):
            TwoStage.freeze(sp, (sp, second_price_auction((0, 1))))
        model = TwoStage.freeze(sp, (sp, sp))
        with self.assertRaises(ValueError):
            model.compare(0, 1, 1, Policy(F(0), F(3), F(0)))
        with self.assertRaises(TypeError):
            model.compare(0, 1.0, 1, Policy(F(0), F(0), F(0)))

    def test_full_original_research_entrypoint(self):
        env = dict(os.environ, PYTHONPATH=str(ROOT / "src"), PYTHONDONTWRITEBYTECODE="1")
        proc = subprocess.run(
            [sys.executable, "-B", str(RESEARCH / "benchmark.py")], cwd=ROOT,
            env=env, capture_output=True, text=True, timeout=90, check=True,
        )
        output = json.loads(proc.stdout)
        self.assertEqual(output["comparisons"], 10392)
        self.assertEqual(output["exhaustive_deviation_pairs"], 149592)
        self.assertEqual(output["single_stage_comparisons"], 2376)
        self.assertEqual(output["malformed_refusals"], 11)
        self.assertEqual(output["mutant_detected_cases"]["second_truthful_only"], 0)
        self.assertTrue(all(output["mutant_detected_cases"][m] > 0 for m in (
            "ignore_transition", "omit_first_root", "report_value", "transfer_sign")))
        self.assertEqual(sum(v["positive_gains"] for k, v in output["by_family_domain"].items() if k.startswith("independent_sp:")), 168)
        self.assertEqual(sum(v["state_independent_opponent_violations"] for k, v in output["by_family_domain"].items() if k.startswith("independent_sp:")), 0)
        self.assertEqual(sum(v["state_independent_opponent_violations"] for k, v in output["by_family_domain"].items() if k.startswith("contingent_sp_fixed0:")), 59)


if __name__ == "__main__":
    unittest.main()

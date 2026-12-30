"""Malformed certificate metadata must fail closed before genuine proof checking."""
import json
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from epv.benchmarks import second_price_auction
from epv.matching import canonical_market, deferred_acceptance, matching_violations
from epv.proofs import CheckerStatus, validate_bundle, validate_domain_bundle

ROOT = Path(__file__).resolve().parents[1]
CHECKER = ROOT / ".tools" / "carcara-current"


class ManifestStructureTests(unittest.TestCase):
    def _validate(self, family, directory):
        if family == "auction":
            return validate_bundle(second_price_auction(), "dsic", directory, CHECKER)
        market = canonical_market()
        prop = "epv.matching.stability.v1"
        flags = [v for v, _ in matching_violations(market, deferred_acceptance(market), prop)]
        return validate_domain_bundle("matching", market.semantics_version,
                                      market.mechanism_hash("deferred_acceptance"), prop,
                                      flags, directory, CHECKER)

    def _copy(self, family, tmp):
        name = "second_price_dsic" if family == "auction" else "matching_da_stability"
        return Path(shutil.copytree(ROOT / "proofs" / name, Path(tmp) / "bundle"))

    def test_non_object_json_is_rejected_not_uncaught(self):
        for family in ("auction", "matching"):
            for malformed in (None, [], "scalar", 7, True):
                with self.subTest(family=family, value=malformed), tempfile.TemporaryDirectory() as tmp:
                    d = self._copy(family, tmp)
                    (d / "manifest.json").write_text(json.dumps(malformed), encoding="utf-8")
                    with patch("epv.proofs.check_alethe", side_effect=AssertionError("must reject before checker")):
                        self.assertIs(self._validate(family, d).status, CheckerStatus.REJECTED)

    def test_nonhex_commit_provenance_is_rejected_before_checker(self):
        for family in ("auction", "matching"):
            with self.subTest(family=family), tempfile.TemporaryDirectory() as tmp:
                d = self._copy(family, tmp)
                p = d / "manifest.json"
                manifest = json.loads(p.read_text())
                manifest["epv_commit"] = "z" * 40
                p.write_text(json.dumps(manifest), encoding="utf-8")
                with patch("epv.proofs.check_alethe", side_effect=AssertionError("must reject before checker")):
                    self.assertIs(self._validate(family, d).status, CheckerStatus.REJECTED)


class GenuineProofGenerationTests(unittest.TestCase):
    @unittest.skipUnless(CHECKER.is_file(), "pinned Carcara not installed")
    def test_generated_auction_certificate_is_independently_checked(self):
        from epv.proofs import CHECKER_VERSION, write_bundle
        mechanism = second_price_auction()
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            write_bundle(mechanism, "dsic", directory, CHECKER_VERSION,
                         "a0348040b03ebb108bb1cf16541c16af9ca0960c")
            self.assertIs(validate_bundle(mechanism, "dsic", directory, CHECKER).status,
                          CheckerStatus.ACCEPTED)

    @unittest.skipUnless(CHECKER.is_file(), "pinned Carcara not installed")
    def test_generated_domain_certificate_is_independently_checked(self):
        from epv.proofs import write_domain_bundle
        market = canonical_market()
        prop = "epv.matching.stability.v1"
        flags = [v for v, _ in matching_violations(market, deferred_acceptance(market), prop)]
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            semantic_hash = market.mechanism_hash("deferred_acceptance")
            write_domain_bundle("matching", market.semantics_version, semantic_hash, prop, flags,
                                directory, "a0348040b03ebb108bb1cf16541c16af9ca0960c")
            self.assertIs(validate_domain_bundle("matching", market.semantics_version, semantic_hash,
                                                 prop, flags, directory, CHECKER).status,
                          CheckerStatus.ACCEPTED)

    def test_falsified_property_cannot_generate_a_certificate(self):
        from epv.benchmarks import first_price_auction
        from epv.proofs import CHECKER_VERSION, write_bundle
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            with self.assertRaisesRegex(ValueError, "proof exists only for UNSAT"):
                write_bundle(first_price_auction(), "dsic", directory, CHECKER_VERSION,
                             "a0348040b03ebb108bb1cf16541c16af9ca0960c")
            self.assertFalse((directory / "manifest.json").exists())
            self.assertFalse((directory / "proof.alethe").exists())

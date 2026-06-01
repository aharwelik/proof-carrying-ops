import json
import os
import subprocess
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from pco import evaluate, make_receipt, SPEC_VERSION  # noqa: E402


def good_receipt():
    return make_receipt(
        operation="add OAuth callback handler",
        domain="code",
        identity=["src/auth/oauth.py::handle_callback"],
        scope="module",
        severity="medium",
        count=3,
        rollback_plan=["git revert <sha>"],
        checks=[{"name": "unit tests", "result": "pass", "evidence": "12 passed"}],
        rollback_method="git",
    )


class TestEvaluate(unittest.TestCase):
    def test_good_receipt_is_trustworthy(self):
        v = evaluate(good_receipt())
        self.assertTrue(v.trustworthy, v.reasons)
        self.assertEqual(v.status, "trustworthy")
        self.assertEqual(v.reasons, [])

    def test_empty_identity_quarantined(self):
        r = good_receipt()
        r["identity"] = []
        v = evaluate(r)
        self.assertFalse(v.trustworthy)
        self.assertTrue(any("Identity Normalization" in x for x in v.reasons))

    def test_placeholder_identity_quarantined(self):
        r = good_receipt()
        r["identity"] = ["unknown"]
        v = evaluate(r)
        self.assertFalse(v.trustworthy)
        self.assertTrue(any("placeholder" in x for x in v.reasons))

    def test_whitespace_identity_not_canonical(self):
        r = good_receipt()
        r["identity"] = ["  src/x.py  "]
        v = evaluate(r)
        self.assertFalse(v.trustworthy)
        self.assertTrue(any("canonical" in x for x in v.reasons))

    def test_irreversible_quarantined(self):
        r = good_receipt()
        r["rollback"] = {"reversible": False, "plan": [], "method": "none"}
        v = evaluate(r)
        self.assertFalse(v.trustworthy)
        self.assertTrue(any("Reversibility" in x for x in v.reasons))

    def test_reversible_requires_plan(self):
        r = good_receipt()
        r["rollback"] = {"reversible": True, "plan": [], "method": "git"}
        v = evaluate(r)
        self.assertFalse(v.trustworthy)
        self.assertTrue(any("rollback.plan" in x for x in v.reasons))

    def test_verification_must_pass(self):
        r = good_receipt()
        r["verification"]["passed"] = False
        v = evaluate(r)
        self.assertFalse(v.trustworthy)

    def test_failing_check_quarantined(self):
        r = good_receipt()
        r["verification"]["checks"] = [{"name": "lint", "result": "fail", "evidence": "1 error"}]
        r["verification"]["passed"] = False
        v = evaluate(r)
        self.assertFalse(v.trustworthy)
        self.assertTrue(any("failed" in x for x in v.reasons))

    def test_bad_scope(self):
        r = good_receipt()
        r["blast_radius"]["scope"] = "planet"
        v = evaluate(r)
        self.assertFalse(v.trustworthy)

    def test_count_bool_rejected(self):
        r = good_receipt()
        r["blast_radius"]["count"] = True
        v = evaluate(r)
        self.assertFalse(v.trustworthy)

    def test_non_dict_receipt(self):
        v = evaluate(["not", "a", "dict"])
        self.assertFalse(v.trustworthy)

    def test_make_receipt_shape(self):
        r = good_receipt()
        self.assertEqual(r["spec_version"], SPEC_VERSION)
        self.assertIn("blast_radius", r)
        self.assertTrue(r["verification"]["passed"])


class TestCli(unittest.TestCase):
    def _run(self, receipt):
        repo = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
        proc = subprocess.run(
            [sys.executable, "-m", "pco", "verify", "-"],
            input=json.dumps(receipt),
            capture_output=True,
            text=True,
            cwd=repo,
        )
        return proc

    def test_cli_trustworthy_exit_zero(self):
        proc = self._run(good_receipt())
        self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_cli_quarantined_exit_one(self):
        r = good_receipt()
        r["identity"] = []
        proc = self._run(r)
        self.assertEqual(proc.returncode, 1)


if __name__ == "__main__":
    unittest.main()

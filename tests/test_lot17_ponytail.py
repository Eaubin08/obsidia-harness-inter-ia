import pathlib
import tempfile
import unittest

from moteur.lot17_ponytail import (
    evaluate_yagni_complexity,
    find_existing_capability,
    scan_ponytail_debt,
    verify_behavior_preserved,
)


class Lot17PonytailTests(unittest.TestCase):
    def test_debt_scan_and_yagni_preserves_protected_symbols(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = pathlib.Path(tmp) / "mod.py"
            body = "\n".join(["# ponytail: simplify helper later", "def oracle_invariant():"] + ["    x = 1"] * 90 + ["    return x"])
            p.write_text(body, encoding="utf-8")
            debt = scan_ponytail_debt(pathlib.Path(tmp))
            self.assertEqual(debt["count"], 1)
            yagni_unproven = evaluate_yagni_complexity(body, max_function_lines=20)
            self.assertFalse(yagni_unproven["simplification_safe"])
            yagni = evaluate_yagni_complexity(body, max_function_lines=20, behavior_preserved=True)
            self.assertIn("oracle_invariant", yagni["protected_preserved"])
            self.assertEqual(yagni["long_functions"], [])
            self.assertTrue(yagni["simplification_safe"])

    def test_reuse_lookup_and_behavior_probe(self) -> None:
        reg = [{"name": "build_runtime_snapshot", "owner": "obsidia_tooling", "tags": ["snapshot", "ast"]}]
        found = find_existing_capability("Need AST snapshot builder", registry=reg)
        self.assertTrue(found["reuse_found"])
        self.assertEqual(found["matches"][0]["name"], "build_runtime_snapshot")
        self.assertTrue(verify_behavior_preserved(before_outputs=[1, 2], after_outputs=[1, 2])["preserved"])
        self.assertFalse(verify_behavior_preserved(before_outputs=[1, 2], after_outputs=[1, 3])["preserved"])

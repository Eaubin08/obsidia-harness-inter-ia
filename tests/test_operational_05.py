import json
import pathlib
import unittest

from moteur.op05_completeness_audit import build_op05_full_audit

ROOT = pathlib.Path(__file__).resolve().parents[1]


class Operational05Tests(unittest.TestCase):
    def test_op05_completeness_2109_entries_and_92_categories(self) -> None:
        audit_p = ROOT / "104_AUDIT_COMPLETUDE_OP05.json"
        self.assertTrue(audit_p.exists())
        data = json.loads(audit_p.read_text(encoding="utf-8"))
        self.assertEqual(data["cumulative_manifest_entries"], 2109)
        self.assertEqual(data["scientific_categories_count"], 92)
        self.assertEqual(sum(data["patrimonial_classification_counts"].values()), 2109)
        self.assertTrue(data["lot_matrix"]["counts"]["all_importable"])
        self.assertGreaterEqual(len(data["cooperation_matrix"]), 15)


def run_all() -> dict:
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(Operational05Tests)
    res = unittest.TextTestRunner(verbosity=0).run(suite)
    return {"schema": "operational-05/suite/1", "tests_run": res.testsRun, "failures": len(res.failures), "errors": len(res.errors),
            "all_ok": res.wasSuccessful() and res.testsRun > 0}

import pathlib
import tempfile
import unittest

from adaptateurs.inter_ia_adapters import detect_provider_cli, prepare_inter_ia_context_packet
from harness_operational import run_operational_missions_a_to_j
from moteur.lot01_26_completeness import build_lot01_26_completeness_matrix

ROOT = pathlib.Path(__file__).resolve().parents[1]


class Operational01Tests(unittest.TestCase):
    def test_missions_a_to_j_zero_llm(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            rep = run_operational_missions_a_to_j(lab_root=pathlib.Path(tmp) / "op01")
            self.assertTrue(rep["all_ok"])
            self.assertEqual(rep["llm_calls"], 0)
            self.assertEqual(len(rep["missions"]), 10)

    def test_inter_ia_adapters_no_global_mutation(self) -> None:
        for p in ("agy", "claude_code", "codex"):
            det = detect_provider_cli(p)
            self.assertFalse(det["global_config_mutated"])
            pkt = prepare_inter_ia_context_packet(
                provider=p,
                mission_id="M-OP01",
                objective="Test",
                raw_diagnostic="INFO a\nERROR b\n",
            )
            self.assertTrue(pkt["preserved"])
            self.assertEqual(pkt["llm_calls"], 0)

    def test_completeness_matrix_lot01_26(self) -> None:
        m = build_lot01_26_completeness_matrix(ROOT)
        self.assertEqual(m["counts"]["total"], 27)
        self.assertTrue(m["counts"]["all_importable"])


def run_all() -> dict:
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(Operational01Tests)
    res = unittest.TextTestRunner(verbosity=0).run(suite)
    return {
        "schema": "operational-01/suite/1",
        "tests_run": res.testsRun,
        "failures": len(res.failures),
        "errors": len(res.errors),
        "all_ok": res.wasSuccessful() and res.testsRun > 0,
    }

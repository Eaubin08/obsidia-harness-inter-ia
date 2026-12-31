import pathlib
import tempfile
import unittest

from moteur.operational_business_runner import run_business_exploitation

SOURCE_LOT04 = pathlib.Path(r"C:\Users\User\Desktop\LOT04_PATRIMOINE_INTER_IA_20261229")


class Operational03Tests(unittest.TestCase):
    def test_real_business_exploitation_on_isolated_copy(self) -> None:
        self.assertTrue(SOURCE_LOT04.exists(), f"Missing {SOURCE_LOT04}")
        with tempfile.TemporaryDirectory() as tmp:
            rep = run_business_exploitation(source_chantier=SOURCE_LOT04, lab_root=pathlib.Path(tmp) / "op03")
            self.assertTrue(rep["all_ok"], rep)
            self.assertTrue(rep["source_untouched"])
            self.assertEqual(rep["llm_calls"], 0)
            self.assertTrue(rep["phases"]["declaration_only_refused"])
            self.assertTrue(rep["phases"]["premature_repair_p02_denied"])
            self.assertTrue(rep["phases"]["repair_p07_allowed"])
            self.assertTrue(rep["agy_adoption"]["double_exec_blocked"])
            self.assertGreater(rep["external_tools_consumed"]["obsidia_tooling_calls"], 0)

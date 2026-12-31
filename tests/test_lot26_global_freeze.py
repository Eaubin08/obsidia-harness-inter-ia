import pathlib
import unittest

from moteur.lot26_global_freeze import STABILIZATION_LEVELS, build_freeze_decision_dossier


class Lot26FreezeTests(unittest.TestCase):
    def test_freeze_dossier_requires_founder_authority(self) -> None:
        d = build_freeze_decision_dossier(
            runtime_root=pathlib.Path("."),
            lot01_to_15_checks={"checks": 135, "passed": 135, "fail": 0},
            lot16_to_25_checks={"checks": 14, "passed": 14, "fail": 0},
            residual_limitations=["test_packaging_install expects only ['obsidia_tooling'] on main"],
            tooling_remote_sha="abc123",
        )
        self.assertEqual(tuple(d["stabilization_levels_evaluated"]), STABILIZATION_LEVELS)
        self.assertEqual(d["author_qualification_verdict"], "LOT26_READY_FOR_FOUNDER_FREEZE_DECISION")
        self.assertEqual(d["effective_freeze_status"], "PENDING_FOUNDER_AUTHORITY")
        self.assertEqual(d["governance"]["RELEASE"], "HOLD")
        self.assertEqual(d["governance"]["DEPLOYMENT"], "NONE")

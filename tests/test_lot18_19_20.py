import pathlib
import sys
import tempfile
import unittest

from moteur.lot18_floorplan import build_architecture_floorplan
from moteur.lot19_cli_anything import execute_typed_cli, load_cli_registry
from moteur.lot20_tools_audit import evaluate_tool_justification, summarize_lot14_to_lot20_extensions


class Lot18To20Tests(unittest.TestCase):
    def test_lot18_floorplan_scan(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            (root / "moteur").mkdir()
            (root / "moteur" / "api.py").write_text('@app.get("/health")\ndef health():\n    return {"ok": True}\n', encoding="utf-8")
            fp = build_architecture_floorplan(root, include_dirs=("moteur",))
            self.assertEqual(fp["component_count"], 1)
            self.assertEqual(fp["route_count"], 1)
            self.assertEqual(fp["candidate_relations"][0]["attestation_status"], "CANDIDATE_NOT_ATTESTED")
            self.assertEqual(fp["attested_functional_relations"], [])
            self.assertEqual(fp["hygiene_warning_count"], 0)

    def test_lot19_cli_authority_fail_closed(self) -> None:
        denied = execute_typed_cli(capability_id="cli.echo", command=[sys.executable, "-c", "print(1)"], authority_decision="DENY")
        self.assertFalse(denied["executed"])
        self.assertEqual(denied["decision"], "DENY")
        allowed = execute_typed_cli(capability_id="cli.echo", command=[sys.executable, "-c", "print('ok')"], authority_decision="ALLOW")
        self.assertTrue(allowed["executed"])
        self.assertEqual(allowed["exit_code"], 0)
        reg = pathlib.Path(r"C:\Users\User\Desktop\HARNESS_INTER_IA_CANONIQUE_LOT13\vendor\ext_tools_lab\cli-anything\registry.json")
        if reg.exists():
            disc = load_cli_registry(reg, limit=5)
            self.assertGreater(disc["total_available"], 10)
            self.assertTrue(all(x["authority_granted"] is False for x in disc["sampled"]))

    def test_lot20_tool_justification_and_summary(self) -> None:
        rej = evaluate_tool_justification({"name": "redundant-tool", "demonstrated_gap": True, "covered_by_native": True, "license_spdx": "MIT"})
        self.assertEqual(rej["decision"], "REJECT_OR_DEFER")
        bad_lic = evaluate_tool_justification({"name": "gpl-tool", "demonstrated_gap": True, "covered_by_native": False, "license_spdx": "UNKNOWN"})
        self.assertEqual(bad_lic["decision"], "REJECT_OR_DEFER")
        acc = evaluate_tool_justification({"name": "needed-tool", "demonstrated_gap": True, "covered_by_native": False, "supports_deterministic_mode": True, "license_spdx": "Apache-2.0"})
        self.assertEqual(acc["decision"], "ADOPT_ISOLATED")
        self.assertEqual(summarize_lot14_to_lot20_extensions()["extra_unjustified_plugins_installed"], 0)

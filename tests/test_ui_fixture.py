"""原创 UI fixture 的行为验收；未提供引擎时明确跳过。"""
import importlib.util
import os
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests/fixtures/ui-kit"


class UiFixtureTests(unittest.TestCase):
    @unittest.skipUnless(os.environ.get("GODOT_BIN"), "设置 GODOT_BIN 执行 UI fixture 真实引擎与变异测试")
    def test_ui_behaviors_and_mutants(self):
        spec = importlib.util.spec_from_file_location("ui_fixture_runner", FIXTURE / "run_fixture.py")
        runner = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(runner)
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(os.environ.get("UI_FIXTURE_EVIDENCE_DIR", temporary))
            report = runner.run_suite(Path(os.environ["GODOT_BIN"]), output, mutations=True)
            self.assertEqual(report["status"], "pass", report)
            self.assertEqual(len(report["mutations"]), 5)
            self.assertTrue(report["source_unchanged"])
            self.assertTrue(report["source_cache_unchanged"])
            self.assertEqual(report["tested_locales"], ["en", "de"])


if __name__ == "__main__":
    unittest.main()

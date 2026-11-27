"""验证流水线的必需项语义、隔离与证据身份，不启动真实引擎。"""

import importlib.util
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("validation_pipeline", ROOT / "scripts/run_validation.py")
PIPE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(PIPE)


class PipelineTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def test_profile_defaults_and_legacy_export(self):
        args = PIPE.build_parser().parse_args([])
        self.assertEqual(PIPE.profile(args), "static")
        self.assertEqual(PIPE.profile(PIPE.build_parser().parse_args(["--export"])), "release")

    def test_required_optional_exit_precedence(self):
        optional = [{"requirement": "optional", "status": "not-run"}]
        self.assertEqual(PIPE.exit_code(optional), 0)
        self.assertEqual(PIPE.exit_code(optional + [{"requirement": "required", "status": "blocked"}]), 2)
        self.assertEqual(PIPE.exit_code([{"requirement": "required", "status": "blocked"}, {"requirement": "required", "status": "fail"}]), 1)

    def test_provenance_changes_with_source_but_ignores_outputs(self):
        (self.root / "skills").mkdir()
        (self.root / "skills/a.py").write_text("source")
        before = PIPE.source_provenance(self.root)
        (self.root / ".work").mkdir()
        (self.root / ".work/result.json").write_text("output")
        self.assertEqual(before, PIPE.source_provenance(self.root))
        (self.root / "skills/a.py").write_text("changed")
        self.assertNotEqual(before["sha256"], PIPE.source_provenance(self.root)["sha256"])

    def test_toolchain_hash_is_verified_before_use(self):
        engine = self.root / "godot.exe"
        engine.write_bytes(b"engine")
        config = self.root / "toolchain.json"
        config.write_text(json.dumps({"godot": str(engine), "template": None, "version": "4.4.1", "sha256": {str(engine): PIPE.digest(engine)}}))
        data = PIPE.load_toolchain(config)
        self.assertEqual(data["godot"], engine)
        engine.write_bytes(b"tampered")
        with self.assertRaises(ValueError):
            PIPE.load_toolchain(config)

    def test_output_empty_and_environment_isolated(self):
        run = PIPE.Runner(self.root / "run", "static", ROOT)
        env = run.env
        for key in ("APPDATA", "LOCALAPPDATA", "TEMP", "TMP", "XDG_DATA_HOME", "XDG_CONFIG_HOME", "XDG_CACHE_HOME"):
            self.assertTrue(Path(env[key]).is_relative_to(run.output))
        with self.assertRaises(ValueError):
            PIPE.Runner(self.root / "run", "static", ROOT)

    def test_zero_exit_with_engine_error_fails_and_keeps_command(self):
        run = PIPE.Runner(self.root / "run", "engine", ROOT)
        process = subprocess.CompletedProcess(["fake"], 0, "ERROR: invalid resource\n", "")
        with mock.patch.object(PIPE.subprocess, "run", return_value=process):
            ok, _ = run.command("import", ["fake"], engine=True)
        self.assertFalse(ok)
        self.assertEqual(run.results[-1]["status"], "fail")
        self.assertEqual(run.results[-1]["command"][0], "fake")
        self.assertTrue(Path(run.results[-1]["log"]).is_file())

    def test_mutant_needs_failure_marker_and_missing_binary_blocks(self):
        run = PIPE.Runner(self.root / "run", "engine", ROOT)
        with mock.patch.object(PIPE.subprocess, "run", return_value=subprocess.CompletedProcess([], 1, "unrelated crash", "")):
            self.assertFalse(run.command("mutant", ["fake"], marker="EXPECTED", expect_failure=True)[0])
        with mock.patch.object(PIPE.subprocess, "run", side_effect=FileNotFoundError("missing")):
            self.assertFalse(run.command("engine", ["missing"])[0])
        self.assertEqual(run.results[-1]["status"], "blocked")

    def test_summary_binds_commands_files_and_source_identity(self):
        (self.root / "skills").mkdir()
        (self.root / "skills/a.py").write_text("source", encoding="utf-8")
        run = PIPE.Runner(self.root / "run", "static", self.root)
        run.note("optional-render", "not-run", "未运行", "optional")
        with mock.patch.object(PIPE.subprocess, "run", return_value=subprocess.CompletedProcess([], 0, "OK", "")):
            run.command("check", ["checker", "--read-only"])
        self.assertEqual(run.finish(), 0)
        summary = json.loads((run.output / "summary.json").read_text(encoding="utf-8"))
        self.assertEqual(summary["source"]["sha256"], summary["source_after_sha256"])
        self.assertIn("skills/a.py", summary["source"]["files"])
        self.assertEqual(summary["commands"], [["checker", "--read-only"]])
        self.assertTrue(summary["run_id"])
        self.assertIn("python", summary["environment"])
        self.assertIn("jsonschema", summary["environment"]["packages"])
        self.assertTrue(all(Path(path).is_file() for item in summary["results"] for path in item["evidence"]))

    def test_unhashed_template_and_missing_required_results_block(self):
        engine = self.root / "engine"
        template = self.root / "template"
        engine.write_bytes(b"engine")
        template.write_bytes(b"template")
        config = self.root / "toolchain.json"
        config.write_text(json.dumps({"godot": str(engine), "template": str(template), "sha256": {str(engine): PIPE.digest(engine)}}))
        with self.assertRaises(ValueError):
            PIPE.load_toolchain(config)
        self.assertEqual(PIPE.exit_code([{"requirement": "required", "status": "not-run"}]), 2)


if __name__ == "__main__":
    unittest.main()

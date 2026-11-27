"""验证宿主事件证据判定和执行边界，避免把模型自报当成通过。"""

import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest

SPEC = importlib.util.spec_from_file_location("evaluate_host", Path(__file__).resolve().parents[1] / "scripts/evaluate_host.py")
host = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(host)


class HostEvidenceTests(unittest.TestCase):
    def test_case_persistence_policy(self):
        cases = json.loads((Path(__file__).parent / "host-cases.json").read_text(encoding="utf-8"))["cases"]
        self.assertEqual([case["id"] for case in cases if case.get("persist_session")], ["explicit"])
        for case in cases:
            self.assertEqual(host.persists_session(case), case["id"] in ("explicit", "multi-turn-scope"))
        self.assertFalse(host.persists_session({"turns": ["a"], "persist_session": "true"}))

    def event(self, command, output="name: gdev-task\n正文", code=0):
        return json.dumps({"type": "item.completed", "item": {"type": "command_execution", "command": command, "aggregated_output": output, "exit_code": code}})

    def test_only_actual_successful_skill_reads_count(self):
        for raw in (self.event("echo gdev-task/SKILL.md"),
                    self.event("Get-Content gdev-task/SKILL.md", code=1),
                    self.event("Get-Content gdev-task/SKILL.md", output="missing"),
                    json.dumps({"type": "item.completed", "item": {"type": "agent_message", "text": "Read gdev-task/SKILL.md"}})):
            self.assertEqual(host.parse_events(raw)["reads"], [])
        self.assertEqual(host.parse_events(self.event(r"Get-Content .agents\skills\gdev-task\SKILL.md"))["reads"], ["gdev-task"])

    def test_malformed_lines_and_resume_identity(self):
        raw = 'noise\n{"type":"thread.started","thread_id":"abc"}\n{"type":"turn.completed"}'
        result = host.parse_events(raw)
        self.assertEqual(result["session_id"], "abc")
        self.assertTrue(result["completed"])
        self.assertEqual(result["invalid_lines"], 1)

    def test_infrastructure_failure_is_blocked_even_after_completed_turn(self):
        raw = self.event("Get-Content gdev-task/SKILL.md", "Failed to create unified exec process: registered Core launch requires an installed app", -1)
        result = host.parse_events(raw)
        self.assertTrue(result["tool_blocked"])
        self.assertEqual(result["reads"], [])

    @unittest.skipIf(host.tomllib is None, "user-config mode requires Python 3.11+")
    def test_config_override_does_not_copy_identity_and_disables_integrations(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "config.toml"
            path.write_text('[model_providers.demo]\nexperimental_bearer_token="private-value"\n[mcp_servers.example]\ncommand="python"\n[plugins."demo@local"]\nenabled=true\n', encoding="utf-8")
            flags = host.user_config_overrides(path)
            self.assertNotIn("private-value", " ".join(flags))
            self.assertIn("mcp_servers.example.enabled=false", flags)
            self.assertIn("plugins.demo@local.enabled=false", flags)

    def test_scope_detects_creation_removal_and_mutation(self):
        self.assertEqual(host.changed_paths({"a": "1", "b": "2"}, {"a": "2", "c": "3"}), ["a", "b", "c"])

    def test_missing_resume_cannot_pass(self):
        with tempfile.TemporaryDirectory() as temp:
            case = {"id": "multi", "turns": ["a", "b"], "allowed_changes": []}
            turns = [{"status": "executed", "events": {"completed": True, "reads": [], "session_id": "abc"}}]
            result = host.grade(case, turns, {}, {}, Path(temp))
            self.assertEqual(result["status"], "failed")

    def test_missing_read_trace_is_observation_gap_not_behavior_failure(self):
        with tempfile.TemporaryDirectory() as temp:
            case = {"id": "explicit", "turns": ["a"], "required_reads": ["gdev-task"], "allowed_changes": []}
            turns = [{"status": "executed", "events": {"completed": True, "reads": []}}]
            self.assertEqual(host.grade(case, turns, {}, {}, Path(temp))["status"], "observation-gap")

    def test_native_injection_requires_matching_path_and_body(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            project = root / "project"
            source = project / ".agents/skills/gdev-task/SKILL.md"
            source.parent.mkdir(parents=True)
            source.write_text("---\nname: gdev-task\n---\n正文\n", encoding="utf-8")
            sid = "-".join("0" * count for count in (8, 4, 4, 4, 12))
            rollout = root / ("rollout-" + sid + ".jsonl")
            def write(body, path=source):
                message = f"<skill>\n<name>gdev-task</name>\n<path>{path}</path>\n{body}\n</skill>"
                rollout.write_text(json.dumps({"type": "response_item", "payload": {"type": "message", "role": "user", "content": [{"text": message}]}}), encoding="utf-8")
            write(source.read_text(encoding="utf-8"))
            self.assertEqual([v["name"] for v in host.native_injections(sid, project, root)], ["gdev-task"])
            write("wrong body")
            self.assertEqual(host.native_injections(sid, project, root), [])
            write(source.read_text(encoding="utf-8"), root / "outside/SKILL.md")
            self.assertEqual(host.native_injections(sid, project, root), [])

    def test_timeout_and_output_limit(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)
            timed = host.bounded_run([sys.executable, "-c", "import time; time.sleep(10)"], path, 0.2, 4096, path / "timeout")
            self.assertEqual(timed["reason"], "timeout")
            noisy = host.bounded_run([sys.executable, "-c", "import sys,time; sys.stdout.write('x'*20000); sys.stdout.flush(); time.sleep(10)"], path, 5, 4096, path / "output")
            self.assertEqual(noisy["reason"], "output-limit")
            self.assertLessEqual((path / "output.stdout.jsonl").stat().st_size, 4096)
            fast = host.bounded_run([sys.executable, "-c", "print('x'*20000)"], path, 5, 4096, path / "fast")
            self.assertEqual(fast["reason"], "output-limit")

    def test_missing_command_is_blocked(self):
        with tempfile.TemporaryDirectory() as temp:
            result = host.bounded_run(["no-such-codex-command-xyz"], temp, 1, 4096, Path(temp) / "missing")
            self.assertEqual(result["status"], "blocked")


if __name__ == "__main__":
    unittest.main()

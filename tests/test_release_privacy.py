"""用临时仓库和伪造数据验证公开文件门禁、脱敏副本与发布身份。"""

import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile


ROOT = Path(__file__).resolve().parents[1]


class ReleasePrivacyTests(unittest.TestCase):
    def setUp(self):
        spec = importlib.util.spec_from_file_location("release_privacy", ROOT / "scripts/release_privacy.py")
        self.privacy = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.privacy)
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def private_path(self):
        return chr(67) + ":/Users/" + "fixture-owner/work/report.json"

    def test_paths_identities_and_secrets_are_reported_without_values(self):
        samples = {
            "absolute-path": self.private_path(),
            "home-path": "/" + "home/fixture-owner/project",
            "session-id": "12345678-" + "1234-1234-1234-123456789abc",
            "email": "fixture-owner" + "@private.invalid",
            "secret": "ghp_" + "A" * 36,
            "platform-id": "ou_" + "a" * 32,
        }
        for rule, value in samples.items():
            with self.subTest(rule=rule):
                hits = self.privacy.inspect_text(value, "input.txt")
                self.assertTrue(any(h["rule"] == rule for h in hits))
                self.assertNotIn(value, json.dumps(hits))
        escaped = json.dumps({"path": self.private_path().replace("/", "\\")})
        self.assertTrue(self.privacy.inspect_text(escaped, "escaped.json"))

    def test_public_links_relative_paths_and_noreply_are_allowed(self):
        text = 'https://github.com/example/repo scripts/manage.py <USER_HOME>/skills user@users.noreply.github.com noreply@github.com'
        self.assertEqual(self.privacy.inspect_text(text, "README.md"), [])
        self.assertEqual(self.privacy.inspect_text('plugins.example@local.enabled=false', "test.py"), [])

    def test_sanitize_preserves_json_results_and_does_not_hide_credentials(self):
        source = json.dumps({"status": "fail", "exit_code": 1, "path": self.private_path(),
                             "session_id": "12345678-" + "1234-1234-1234-123456789abc", "message": "实际失败"})
        result = self.privacy.sanitize_text(source)
        self.assertEqual(self.privacy.inspect_text(result, "report.json"), [])
        decoded = json.loads(result)
        self.assertEqual((decoded["status"], decoded["exit_code"], decoded["message"]), ("fail", 1, "实际失败"))
        secret = "sk-" + "X" * 32
        self.assertTrue(self.privacy.inspect_text(self.privacy.sanitize_text(secret), "secret.txt"))

    def test_distinct_private_paths_remain_distinct_after_redaction(self):
        first = chr(68) + ":/fixture-a/engine.exe"
        second = chr(68) + ":/fixture-b/template.exe"
        result = json.loads(self.privacy.sanitize_text(json.dumps({first: "engine-hash", second: "template-hash"})))
        self.assertEqual(len(result), 2)
        self.assertEqual(set(result.values()), {"engine-hash", "template-hash"})

    def test_worktree_and_ref_scan_use_git_scope_not_private_backup(self):
        self.git("init", "-q")
        self.git("config", "user.name", "Fixture")
        self.git("config", "user.email", "fixture@users.noreply.github.com")
        (self.root / ".gitignore").write_text(".work/\n", encoding="utf-8")
        (self.root / ".work").mkdir()
        (self.root / ".work/private.txt").write_text(self.private_path(), encoding="utf-8")
        (self.root / "public.txt").write_text("safe", encoding="utf-8")
        self.git("add", ".")
        self.git("commit", "-qm", "test: 初始样本")
        self.assertEqual(self.privacy.check_repository(self.root)["findings"], [])
        (self.root / "public.txt").write_text(self.private_path(), encoding="utf-8")
        self.assertTrue(self.privacy.check_repository(self.root)["findings"])
        self.assertEqual(self.privacy.check_repository(self.root, ref="HEAD", identity=True)["findings"], [])
        self.git("add", ".")
        self.git("commit", "-qm", "test: 违规样本")
        self.assertTrue(self.privacy.check_repository(self.root, ref="HEAD")["findings"])

    def test_new_commit_and_annotated_tag_identity_are_checked(self):
        self.git("init", "-q")
        self.git("config", "user.name", "Fixture")
        self.git("config", "user.email", "fixture" + "@private.invalid")
        (self.root / "safe.txt").write_text("safe", encoding="utf-8")
        self.git("add", ".")
        self.git("commit", "-qm", "test: 身份样本")
        report = self.privacy.check_repository(self.root, ref="HEAD", identity=True)
        self.assertTrue(any(h["rule"] == "email" for h in report["findings"]))
        self.git("config", "user.email", "fixture@users.noreply.github.com")
        self.git("commit", "--amend", "--reset-author", "--no-edit", "-q")
        self.git("-c", "user.email=fixture" + "@private.invalid", "tag", "-a", "v1", "-m", "测试标签")
        self.assertEqual(self.privacy.check_repository(self.root, ref="HEAD", identity=True)["findings"], [])
        self.assertTrue(self.privacy.check_repository(self.root, ref="v1", identity=True)["findings"])

    def test_evidence_export_is_a_new_copy_and_excludes_binaries(self):
        source = self.root / "raw"
        source.mkdir()
        original = json.dumps({"status": "fail", "path": self.private_path(), "exit_code": 1})
        (source / "report.json").write_text(original, encoding="utf-8")
        (source / "game.exe").write_bytes(b"private executable")
        output = self.root / "public"
        report = self.privacy.export_evidence([source], output)
        self.assertEqual(report["status"], "pass")
        self.assertEqual((source / "report.json").read_text(encoding="utf-8"), original)
        self.assertEqual(json.loads((output / "raw/report.json").read_text(encoding="utf-8"))["status"], "fail")
        self.assertFalse((output / "raw/game.exe").exists())
        with self.assertRaises(ValueError):
            self.privacy.export_evidence([source], output)
        with self.assertRaises(ValueError):
            self.privacy.export_evidence([source], source / "nested")

    def test_export_secret_failure_cannot_publish_partial_evidence(self):
        source = self.root / "raw"
        source.mkdir()
        (source / "secret.txt").write_text("ghp_" + "Z" * 36, encoding="utf-8")
        output = self.root / "public"
        report = self.privacy.export_evidence([source], output)
        self.assertEqual(report["status"], "fail")
        self.assertFalse(output.exists())

    def test_zip_scan_rejects_embedded_private_files_and_unsafe_members(self):
        path = self.root / "release.zip"
        with zipfile.ZipFile(path, "w") as archive:
            archive.writestr("GameDevSkills/report.json", json.dumps({"path": self.private_path()}))
        self.assertTrue(self.privacy.check_archive(path)["findings"])
        with zipfile.ZipFile(path, "w") as archive:
            archive.writestr("../escape.txt", "safe")
        self.assertTrue(any(f["rule"] == "archive-path" for f in self.privacy.check_archive(path)["findings"]))

    def git(self, *args):
        return subprocess.run(["git", *args], cwd=self.root, capture_output=True, check=True)


if __name__ == "__main__":
    unittest.main()

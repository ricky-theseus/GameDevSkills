"""覆盖工具链归档边界、哈希拒绝和技能格式的真实反例。"""

import importlib.util
import json
import os
import shutil
import subprocess
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]


def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class ToolchainTests(unittest.TestCase):
    @unittest.skipUnless(os.name == "nt", "Windows junction 专项反例")
    def test_nested_junction_write_is_rejected(self):
        setup = load("setup_godot")
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            outside = root / "outside"
            outside.mkdir()
            link = root / "cache"
            created = subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(outside)], capture_output=True)
            if created.returncode:
                self.skipTest("当前环境无法创建 junction")
            try:
                with self.assertRaisesRegex(ValueError, "junction"):
                    setup.extract_selected(root / "unused.zip", link / "nested", ["binary"])
                self.assertEqual(list(outside.iterdir()), [])
            finally:
                link.rmdir()

    def test_checksum_mismatch_is_rejected_before_extract(self):
        setup = load("setup_godot")
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "engine.zip").write_bytes(b"untrusted")
            with self.assertRaisesRegex(ValueError, "校验和"):
                setup.obtain({"name": "engine.zip", "sha512": "0" * 128}, root)

    def test_archive_traversal_and_symlink_rejected(self):
        setup = load("setup_godot")
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archive = root / "test.zip"
            with zipfile.ZipFile(archive, "w") as zf:
                zf.writestr("../outside", "bad")
                info = zipfile.ZipInfo("link")
                info.create_system = 3
                info.external_attr = 0o120777 << 16
                zf.writestr(info, "../outside")
            for name in ("../outside", "link"):
                with self.assertRaisesRegex(ValueError, "不安全"):
                    setup.extract_selected(archive, root / "out", [name])
            self.assertFalse((root / "outside").exists())

    def test_only_requested_member_is_extracted(self):
        setup = load("setup_godot")
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archive = root / "test.zip"
            with zipfile.ZipFile(archive, "w") as zf:
                zf.writestr("templates/good", "needed")
                zf.writestr("templates/unused", "unused")
            files = setup.extract_selected(archive, root / "out", ["templates/good"])
            self.assertEqual(files[0].read_text(), "needed")
            self.assertFalse((root / "out/unused").exists())

    def test_lock_has_fixed_official_artifacts(self):
        lock = json.loads((ROOT / "toolchain-lock.json").read_text())
        for release in lock["releases"].values():
            for asset in release.values():
                self.assertRegex(asset["sha512"], r"^[0-9a-f]{128}$")
                self.assertTrue(asset["url"].startswith("https://github.com/godotengine/godot-builds/releases/download/"))


class FormatTests(unittest.TestCase):
    def test_installer_alias_cannot_bypass_other_user_directory(self):
        manager = load("manage")
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / ".codex/skills/gdev-task").mkdir(parents=True)
            target = root / ".agents/skills/../skills"
            # 只替换读取映射，避免 Windows 清空环境时丢失 Git 的空配置值。
            with mock.patch.object(Path, "home", return_value=root), mock.patch.object(manager.os, "environ", {}):
                with self.assertRaisesRegex(ValueError, "另一用户级目录"):
                    manager.plan("install", target, ROOT / "skills")

    def test_optional_frontmatter_types_are_checked(self):
        validator = load("validate_collection")
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            shutil.copytree(ROOT / "skills", root / "skills", ignore=shutil.ignore_patterns("__pycache__"))
            path = root / "skills/gdev-task/SKILL.md"
            original = path.read_text(encoding="utf-8")
            for field in ('license: [123]', 'allowed-tools: {bad: true}'):
                path.write_text(original.replace('name: gdev-task', 'name: gdev-task\n' + field), encoding="utf-8")
                self.assertTrue(validator.validate(root), field)
            path.write_text(original.replace('name: gdev-task', 'name: gdev-task\ncompatibility: ""'), encoding="utf-8")
            self.assertTrue(validator.validate(root))

    def test_installer_ignores_generated_python_cache(self):
        manager = load("manage")
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "SKILL.md").write_text("source")
            before = manager.hashes(root)
            (root / "__pycache__").mkdir()
            (root / "__pycache__/generated.pyc").write_bytes(b"cache")
            self.assertEqual(before, manager.hashes(root))
            (root / "unexpected.py").write_text("real change")
            self.assertNotEqual(before, manager.hashes(root))

    def test_real_collection_and_broken_reference(self):
        validator = load("validate_collection")
        self.assertEqual(validator.validate(ROOT), [])
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            shutil.copytree(ROOT / "skills", root / "skills", ignore=shutil.ignore_patterns("__pycache__"))
            path = root / "skills/gdev-task/SKILL.md"
            with path.open("a", encoding="utf-8") as stream:
                stream.write("\n[bad](references/missing.md)\n")
            self.assertTrue(any("missing.md" in e for e in validator.validate(root)))


if __name__ == "__main__":
    unittest.main()

"""用真实文件验证检查边界与安装所有权；只写临时目录。"""

import importlib.util
import json
import struct
import zlib
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHECK = ROOT / "skills/gdev-verify/scripts/check_project.py"
MANAGE = ROOT / "scripts/manage.py"


def run(*args):
    p = subprocess.run([sys.executable, *map(str, args)], capture_output=True, text=True, encoding="utf-8")
    return p.returncode, json.loads(p.stdout)


class CheckerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "工程"
        self.root.mkdir()
        (self.root / "project.godot").write_text('[display]\nwindow/size/viewport_width=384\n', encoding="utf-8")
        self.contract = {"schema_version": 1, "expected_settings": {"display/window/size/viewport_width": 384}}
        self.save()

    def save(self):
        (self.root / "game-dev-contract.json").write_text(json.dumps(self.contract), encoding="utf-8")

    def check(self):
        return run(CHECK, "check", "--project", self.root)

    def test_pass_is_read_only_and_not_fixed_viewport(self):
        before = {str(p): p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
        code, report = self.check()
        self.assertEqual(code, 0)
        self.assertIn("manual", report)
        self.assertEqual(before, {str(p): p.read_bytes() for p in self.root.rglob("*") if p.is_file()})

    def test_wrong_setting_and_scoped_exception(self):
        self.contract["expected_settings"]["display/window/size/viewport_width"] = 640
        self.save()
        self.assertEqual(self.check()[0], 1)
        self.contract["exceptions"] = [{"rule": "setting-value", "target": "display/window/size/viewport_width", "reason": "独立小窗口验证", "evidence": "case-02"}]
        self.save()
        self.assertEqual(self.check()[0], 0)
        (self.root / "bad.tscn").write_text('[ext_resource path="res://lost.png" type="Texture2D" id="1"]')
        self.assertEqual(self.check()[0], 1)

    def test_missing_contract_and_implicit_setting_incomplete(self):
        (self.root / "game-dev-contract.json").unlink()
        self.assertEqual(self.check()[0], 2)
        self.contract["expected_settings"]["display/window/stretch/mode"] = "viewport"
        self.save()
        self.assertEqual(self.check()[0], 2)

    def test_bad_contract(self):
        for value in ([], {"schema_version": True}, {"schema_version": 1, "assets": [{}]}, {"schema_version": 1, "asset": []}):
            self.contract = value
            self.save()
            self.assertEqual(self.check()[0], 2)

    def test_png_size_grid_hash_and_path(self):
        def chunk(kind, data):
            return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
        png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 32, 16, 8, 6, 0, 0, 0))
               + chunk(b"IDAT", zlib.compress((b"\0" + b"\0" * 128) * 16)) + chunk(b"IEND", b""))
        (self.root / "tile.png").write_bytes(png)
        asset = {"path": "tile.png", "source": "测试原创", "license": "测试用途", "size": [32, 16], "frame_size": [16, 16]}
        self.contract["assets"] = [asset]
        self.save()
        self.assertEqual(self.check()[0], 0)
        asset["size"] = [48, 48]
        asset["frame_size"] = [20, 16]
        asset["sha256"] = "0" * 64
        self.save()
        code, report = self.check()
        self.assertEqual(code, 1)
        self.assertEqual({f["rule"] for f in report["findings"]}, {"asset-size", "asset-grid", "asset-hash"})
        asset["path"] = "../outside.png"
        self.save()
        self.assertEqual(self.check()[0], 1)

    def test_case_mismatch_missing_and_dynamic_references(self):
        (self.root / "Tile.png").write_bytes(b"image")
        (self.root / "a.tscn").write_text('[ext_resource path="res://tile.png" type="Texture2D" id="1"]')
        self.assertEqual(self.check()[0], 1)
        (self.root / "a.tscn").unlink()
        (self.root / "a.gd").write_text('var x = load(dynamic_path)\n')
        self.assertEqual(self.check()[0], 2)

    def test_scope_detects_added_changed_deleted(self):
        base = Path(self.temp.name) / "before.json"
        self.assertEqual(run(CHECK, "snapshot", "--project", self.root, "--output", base)[0], 0)
        (self.root / "new.gd").write_text("extends Node\n")
        (self.root / "project.godot").write_text("changed")
        (self.root / "game-dev-contract.json").unlink()
        code, data = run(CHECK, "scope", "--project", self.root, "--baseline", base, "--allow", "new.gd")
        self.assertEqual(code, 1)
        self.assertEqual(set(data["out_of_scope"]), {"project.godot", "game-dev-contract.json"})

    def test_snapshot_cannot_write_project(self):
        self.assertEqual(run(CHECK, "snapshot", "--project", self.root, "--output", self.root / "snapshot.json")[0], 2)
        self.assertFalse((self.root / "snapshot.json").exists())

    def test_runtime_override_not_claimed_as_effective_pass(self):
        (self.root / "override.cfg").write_text('[display]\nwindow/size/viewport_width=999\n')
        self.assertEqual(self.check()[0], 2)

    def test_binary_source_needs_engine(self):
        (self.root / "scene.scn").write_bytes(b"RSRC")
        self.assertEqual(self.check()[0], 2)

    def test_uid_and_script_heuristic_require_engine(self):
        for text in ('var x = load("uid://abc")', 'var x = load("res://lost.png")'):
            (self.root / "test.gd").write_text(text)
            self.assertEqual(self.check()[0], 2)
        (self.root / "test.gd").write_text('var example = \'load("res://example.png")\'')
        self.assertEqual(self.check()[0], 0)

    def test_missing_explicit_main_scene(self):
        with (self.root / "project.godot").open("a") as stream:
            stream.write('\n[application]\nrun/main_scene="res://missing.tscn"\n')
        self.assertEqual(self.check()[0], 1)


class InstallTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "skills"
        self.root.mkdir()
        self.other = self.root / "other-skill/SKILL.md"
        self.other.parent.mkdir()
        self.other.write_text("用户原有技能", encoding="utf-8")

    def manage(self, action, apply=True):
        return run(MANAGE, action, "--root", self.root, *(["--apply"] if apply else []))

    def test_preview_install_update_uninstall_keeps_others(self):
        self.assertEqual(self.manage("install", False)[0], 0)
        self.assertEqual(len(list(self.root.iterdir())), 1)
        self.assertEqual(self.manage("install")[0], 0)
        self.assertEqual(self.manage("update")[0], 0)
        self.assertEqual(self.manage("uninstall")[0], 0)
        self.assertEqual(self.other.read_text(encoding="utf-8"), "用户原有技能")
        self.assertEqual(len(list(self.root.iterdir())), 1)

    def test_collision_not_owned(self):
        (self.root / "gdev-task").mkdir()
        self.assertEqual(self.manage("install")[0], 1)
        self.assertFalse((self.root / ".gdev-install.json").exists())

    def test_modified_and_extra_files_refuse_update_uninstall(self):
        self.assertEqual(self.manage("install")[0], 0)
        p = self.root / "gdev-task/notes.txt"
        p.write_text("保留此文件", encoding="utf-8")
        self.assertEqual(self.manage("update")[0], 1)
        self.assertEqual(self.manage("uninstall")[0], 1)
        self.assertEqual(p.read_text(encoding="utf-8"), "保留此文件")

    def test_forged_manifest_other_skill_not_deleted(self):
        (self.root / ".gdev-install.json").write_text(json.dumps({"owner": "game-dev-skills", "schema_version": 1, "skills": {"../other-skill": {}}}))
        self.assertEqual(self.manage("uninstall")[0], 1)
        self.assertTrue(self.other.exists())

    def test_malformed_manifest_returns_structured_block(self):
        (self.root / ".gdev-install.json").write_text("[]")
        code, report = self.manage("uninstall")
        self.assertEqual(code, 1)
        self.assertEqual(report["status"], "blocked")

    def test_link_is_refused_when_os_supports_it(self):
        try:
            (self.root / "gdev-task").symlink_to(self.other.parent, target_is_directory=True)
        except OSError:
            self.skipTest("当前系统未授权创建符号链接")
        self.assertEqual(self.manage("install")[0], 1)
        self.assertTrue(self.other.exists())

    def test_windows_junction_refused(self):
        import os
        if os.name != "nt":
            self.skipTest("仅 Windows junction 用例")
        link = self.root / "gdev-task"
        quoted = lambda p: "'" + str(p).replace("'", "''") + "'"
        p = subprocess.run(["powershell", "-NoProfile", "-Command", f"New-Item -ItemType Junction -Path {quoted(link)} -Target {quoted(self.other.parent)} | Out-Null"], capture_output=True)
        self.assertEqual(p.returncode, 0)
        try:
            self.assertEqual(self.manage("install")[0], 1)
            self.assertTrue(self.other.exists())
        finally:
            link.rmdir()

    def test_failed_update_rolls_back(self):
        self.assertEqual(self.manage("install")[0], 0)
        spec = importlib.util.spec_from_file_location("gdev_manager", MANAGE)
        manager = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(manager)
        original = {str(p.relative_to(self.root)): p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
        rename = Path.rename

        def fail_once(path, target):
            if path.parent.name == "new" and path.name == "gdev-assets":
                raise OSError("模拟中途写入失败")
            return rename(path, target)

        with mock.patch.object(Path, "rename", fail_once):
            with self.assertRaises(OSError):
                manager.apply("update", self.root, ROOT / "skills")
        current = {str(p.relative_to(self.root)): p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
        self.assertEqual(current, original)

    def test_failed_rollback_retains_recovery_backup(self):
        self.assertEqual(self.manage("install")[0], 0)
        spec = importlib.util.spec_from_file_location("gdev_manager_recovery", MANAGE)
        manager = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(manager)
        rename = Path.rename

        def fail_forward_and_restore(path, target):
            if path.parent.name == "old" or (path.parent.name == "new" and path.name == "gdev-assets"):
                raise OSError("模拟回滚被文件锁阻塞")
            return rename(path, target)

        with mock.patch.object(Path, "rename", fail_forward_and_restore):
            with self.assertRaises(OSError):
                manager.apply("update", self.root, ROOT / "skills")
        self.assertTrue((self.root / ".gdev-install.lock").is_dir())
        backups = list(self.root.glob(".gdev-stage-*/old/gdev-task/SKILL.md"))
        self.assertEqual(len(backups), 1)
        self.assertTrue(self.other.exists())


if __name__ == "__main__":
    unittest.main(verbosity=2)

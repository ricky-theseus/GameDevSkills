"""验证契约的严格边界及真实 PNG，不修改用户工程。"""

import json
import struct
import tempfile
import unittest
import zlib
import sys
from pathlib import Path

from test_tools import CHECK, ROOT, run


def png(width=32, height=16):
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress((b"\0" + b"\0" * width * 4) * height)) + chunk(b"IEND", b""))


class ContractV2Tests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "project.godot").write_text("config_version=5\n", encoding="utf-8")
        self.contract = {"schema_version": 1}

    def check(self, *args):
        (self.root / "game-dev-contract.json").write_text(json.dumps(self.contract), encoding="utf-8")
        return run(CHECK, "check", "--project", self.root, *args)

    def asset(self, content):
        (self.root / "tile.png").write_bytes(content)
        self.contract["assets"] = [{"path": "tile.png", "source": "原创", "license": "测试", "size": [32, 16]}]

    def test_audit_bad_pixel_is_rejected(self):
        self.contract.update(engine_version="99.99.99", pixel={"native_unit_px": "16", "viewport": [-1, 0], "scale_policy": 7})
        self.assertEqual(self.check()[0], 2)
        for pixel in ({"native_unit_px": "16"}, {"native_unit_px": True}, {"viewport": [-1, 0]}, {"scale_policy": 7}, {"font_policy": " "}, {"camera_policy": []}):
            self.contract = {"schema_version": 1, "pixel": pixel}
            self.assertEqual(self.check()[0], 2, pixel)

    def test_audit_truncated_png_is_rejected(self):
        self.asset(png()[:24])
        code, report = self.check()
        self.assertEqual(code, 1)
        self.assertIn("asset-png", {f["rule"] for f in report["findings"]})

    def test_real_png_and_crc_decode_boundaries(self):
        for content, valid in ((png(), True), (png()[:-1], False), (png() + b"extra", False), (png()[:45] + b"oops" + png()[49:], False)):
            self.asset(content)
            self.assertEqual(self.check()[0], 0 if valid else 1)

    def test_strict_fields_and_runtime_contract(self):
        for extra in ({"decisions": [False]}, {"pixel": {"unknown": 2}}, {"runtime": {"scenes": ["../bad"]}}, {"runtime": {"performance": {"scene": "res://a.tscn", "frames": True}}}):
            self.contract = {"schema_version": 1, **extra}
            self.assertEqual(self.check()[0], 2)
        self.contract = {"schema_version": 1, "runtime": {"scenes": ["res://a.tscn"], "ui": [{"scene": "res://a.tscn", "node": "Menu/Button", "locales": ["en"], "require_focus": True, "require_fit": True, "glyphs": "测试"}]}}
        code, data = self.check()
        self.assertEqual(code, 0)
        self.assertTrue(any(c["rule"] == "runtime" and c["status"] == "not-run" for c in data["coverage"]))

    def test_engine_version_is_explicit(self):
        self.contract["engine_version"] = "4.4.1"
        self.assertEqual(self.check()[0], 2)
        self.assertEqual(self.check("--engine-version", "4.4.1.stable.mono.official")[0], 0)
        self.assertEqual(self.check("--engine-version", "4.5.1")[0], 1)

    def test_asset_metadata(self):
        self.asset(png())
        self.contract["assets"][0].update(frames=[{"rect": [20, 0, 16, 16], "duration_ms": 100}], pivot=[0.5, 0.5], source_path="original.png", import_settings={"params/filter": False})
        code, data = self.check()
        self.assertEqual(code, 1)
        self.assertIn("asset-source", {f["rule"] for f in data["findings"]})
        self.assertIn("asset-frame", {f["rule"] for f in data["findings"]})

    def test_po_keys_and_placeholders(self):
        self.contract["translations"] = {"po_files": ["zh.po"], "required_keys": ["Hello {name}"], "check_placeholders": True}
        (self.root / "zh.po").write_text('msgid "Hello {name}"\nmsgstr "你好 {other}"\n', encoding="utf-8")
        code, data = self.check()
        self.assertEqual(code, 1)
        self.assertIn("translation-placeholders", {f["rule"] for f in data["findings"]})

    def test_declared_module_boundaries(self):
        (self.root / "ui").mkdir()
        (self.root / "core").mkdir()
        (self.root / "core/a.gd").write_text('var x = preload("res://ui/a.gd")\n', encoding="utf-8")
        (self.root / "ui/a.gd").write_text("extends Node\n", encoding="utf-8")
        self.contract["dependencies"] = {"modules": [{"name": "core", "path": "core", "allow": []}, {"name": "ui", "path": "ui", "allow": ["core"]}]}
        code, data = self.check()
        self.assertEqual(code, 1)
        self.assertIn("module-dependency", {f["rule"] for f in data["findings"]})

    def test_standard_schema_matches_runtime_and_template(self):
        import jsonschema
        sys.path.insert(0, str(CHECK.parent))
        self.addCleanup(lambda: sys.path.remove(str(CHECK.parent)))
        from contract_schema import SCHEMA, validate
        schema = json.loads((ROOT / "skills/gdev-task/assets/game-dev-contract.schema.json").read_text(encoding="utf-8"))
        self.assertEqual(schema, SCHEMA)
        jsonschema.Draft202012Validator.check_schema(schema)
        validator = jsonschema.Draft202012Validator(schema)
        template = json.loads((ROOT / "skills/gdev-task/assets/game-dev-contract.json").read_text(encoding="utf-8"))
        samples = [template, {"schema_version": 1}, {"schema_version": 1.0}, {"schema_version": True}, {"schema_version": 1, "pixel": {"viewport": [0, 2]}},
                   {"schema_version": 1, "runtime": {"properties": [{"scene": "res://a.tscn", "node": ".", "property": "a", "expected": {"a": [1, "x", None]}}]}},
                   {"schema_version": 1, "assets": [{"path": "a.png", "source": "原创", "license": "测试", "frames": [{"rect": [0, 0, 1, 2], "duration_ms": 0}]}]}]
        for sample in samples:
            try:
                validate(sample)
                accepted = True
            except ValueError:
                accepted = False
            self.assertEqual(accepted, validator.is_valid(sample), sample)

    def test_png_decompression_and_stream_bounds(self):
        def chunk(kind, data):
            return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
        header = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 32, 16, 8, 6, 0, 0, 0))
        for raw in (b"\0", b"\0" * 1000000, (b"\5" + b"\0" * 128) * 16):
            self.asset(header + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))
            self.assertEqual(self.check()[0], 1)
        self.asset(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 1000000, 1000000, 8, 6, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(b"")) + chunk(b"IEND", b""))
        self.assertEqual(self.check()[0], 1)

    def test_optional_checks_off_and_asset_exception_cannot_hide_corruption(self):
        self.asset(png()[:-1])
        self.contract["exceptions"] = [{"rule": "asset-size", "target": "tile.png", "reason": "测试", "evidence": "case"}]
        self.assertEqual(self.check()[0], 1)
        self.contract = {"schema_version": 1}
        code, data = self.check()
        self.assertEqual(code, 0)
        self.assertTrue(any(c["rule"] == "translations" and c["status"] == "not-applicable" for c in data["coverage"]))

    def test_valid_import_and_source_metadata_is_read_only(self):
        self.asset(png())
        (self.root / "original.png").write_bytes(png())
        (self.root / "tile.png.import").write_text('[params]\nfilter=false\n', encoding="utf-8")
        self.contract["assets"][0].update(source_path="original.png", import_settings={"params/filter": False}, frames=[{"rect": [0, 0, 16, 16], "duration_ms": 100}], pivot=[8, 16])
        self.check()
        before = {p.name: p.read_bytes() for p in self.root.iterdir()}
        self.assertEqual(self.check()[0], 0)
        self.assertEqual(before, {p.name: p.read_bytes() for p in self.root.iterdir()})

    def test_valid_po_multiline_context_plural_and_missing_files(self):
        self.contract["translations"] = {"po_files": ["zh.po"], "required_keys": ["Hello {name}"], "check_placeholders": True}
        text = 'msgctxt "menu"\nmsgid "Hello "\n"{name}"\nmsgstr "你好 {name}"\n\nmsgid "%d item"\nmsgid_plural "%d items"\nmsgstr[0] "%d 件"\nmsgstr[1] "%d 件"\n'
        (self.root / "zh.po").write_text(text, encoding="utf-8")
        self.assertEqual(self.check()[0], 0)
        (self.root / "zh.po").unlink()
        self.assertEqual(self.check()[0], 1)

    def test_adjacent_po_contexts_do_not_merge(self):
        self.contract["translations"] = {"po_files": ["zh.po"], "required_keys": ["One", "Two"]}
        (self.root / "zh.po").write_text('msgctxt "a"\nmsgid "One"\nmsgstr "一"\nmsgctxt "b"\nmsgid "Two"\nmsgstr "二"\n', encoding="utf-8")
        self.assertEqual(self.check()[0], 0)

    def test_multiline_literal_loads_obey_module_boundaries(self):
        (self.root / "core").mkdir()
        (self.root / "ui").mkdir()
        (self.root / "ui/a.gd").write_text("extends Node\n", encoding="utf-8")
        self.contract["dependencies"] = {"modules": [{"name": "core", "path": "core", "allow": []}, {"name": "ui", "path": "ui", "allow": []}]}
        for call in ('preload(\n "res://ui/a.gd"\n)', 'load (\n # 真实依赖\n "res://ui/a.gd"\n)'):
            (self.root / "core/a.gd").write_text("const UI = " + call + "\n", encoding="utf-8")
            code, data = self.check()
            self.assertEqual(code, 1, call)
            self.assertIn("module-dependency", {f["rule"] for f in data["findings"]})
        examples = '# preload("res://ui/a.gd")\nconst EXAMPLE = \'load("res://ui/a.gd")\'\nconst DOC = """preload(\n "res://ui/a.gd"\n)"""\n'
        (self.root / "core/a.gd").write_text(examples, encoding="utf-8")
        self.assertEqual(self.check()[0], 0)

    def test_fuzzy_flags_belong_to_next_adjacent_po_entry(self):
        self.contract["translations"] = {"po_files": ["zh.po"], "required_keys": ["Hello"]}
        for prefix in ('msgid ""\nmsgstr ""\n', 'msgid "Previous"\nmsgstr "先前"\n', ''):
            text = prefix + '#, fuzzy\nmsgctxt "menu"\nmsgid "Hello"\nmsgstr "Hi"\n" there"\n'
            (self.root / "zh.po").write_text(text, encoding="utf-8")
            code, data = self.check()
            self.assertEqual(code, 1, prefix)
            self.assertTrue(any(f["rule"] == "translation-key" and "fuzzy" in f["message"] and "Hello" in f["message"] for f in data["findings"]))


if __name__ == "__main__":
    unittest.main()

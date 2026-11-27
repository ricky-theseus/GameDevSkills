"""用真实 PNG 验证可见编码 RGB、透明度与可选策略的检查边界。"""

import copy
import json
import struct
import tempfile
import unittest
import zlib
from pathlib import Path

from test_tools import CHECK, ROOT, run


def chunk(kind, payload):
    return struct.pack(">I", len(payload)) + kind + payload + struct.pack(">I", zlib.crc32(kind + payload))


def png(width, height, raw, color=6, depth=8, palette=None, trns=None, before=(), after=(), interlace=0):
    data = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, depth, color, 0, 0, interlace))
    if palette is not None:
        data += chunk(b"PLTE", bytes(palette))
    if trns is not None:
        data += chunk(b"tRNS", bytes(trns))
    return data + b"".join(chunk(*item) for item in before) + chunk(b"IDAT", zlib.compress(raw)) + b"".join(chunk(*item) for item in after) + chunk(b"IEND", b"")


def rgba(pixels):
    return png(len(pixels), 1, b"\0" + bytes(component for pixel in pixels for component in pixel))


class PixelChecksTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "project.godot").write_text("config_version=5\n", encoding="utf-8")
        self.profile = {"name": "sprites", "palette": ["#FF0000", "#00FF00"], "max_visible_colors": 2, "alpha_policy": "binary"}
        self.contract = {"schema_version": 1, "pixel_profiles": [self.profile], "assets": []}

    def asset(self, content, name="tile.png"):
        (self.root / name).write_bytes(content)
        asset = {"path": name, "source": "原创测试", "license": "测试", "pixel_profile": "sprites"}
        self.contract["assets"].append(asset)
        return asset

    def check(self):
        (self.root / "game-dev-contract.json").write_text(json.dumps(self.contract), encoding="utf-8")
        return run(CHECK, "check", "--project", self.root)

    def stats(self, report, name="tile.png"):
        return next(c["evidence"] for c in report["coverage"] if c["rule"] == "pixel-statistics" and c["target"] == name)

    def test_hidden_rgb_does_not_count_and_check_is_read_only(self):
        self.asset(rgba([(255, 0, 0, 255), (1, 2, 3, 0), (4, 5, 6, 0)]))
        code, report = self.check()
        self.assertEqual(code, 0, report)
        stats = self.stats(report)
        self.assertEqual((stats["visible_colors"], stats["transparent_pixels"], stats["semi_transparent_pixels"]), (1, 2, 0))
        self.assertEqual(stats["rgb_encoding"], "file-encoded-rgb-no-color-management")
        before = {p.name: p.read_bytes() for p in self.root.iterdir()}
        self.assertEqual(self.check()[0], 0)
        self.assertEqual(before, {p.name: p.read_bytes() for p in self.root.iterdir()})
        self.assertEqual(report["evidence"]["tool"], "gdev-static/0.3")

    def test_all_transparent_image_has_zero_visible_colors(self):
        self.asset(rgba([(1, 2, 3, 0), (255, 255, 255, 0)]))
        code, report = self.check()
        self.assertEqual(code, 0, report)
        self.assertEqual(self.stats(report)["visible_colors"], 0)

    def test_alpha_is_independent_of_rgb_and_budget(self):
        self.asset(rgba([(255, 0, 0, 1), (255, 0, 0, 128), (255, 0, 0, 255)]))
        code, report = self.check()
        self.assertEqual(code, 1, report)
        self.assertEqual({f["rule"] for f in report["findings"]}, {"pixel-alpha"})
        self.assertEqual(self.stats(report)["visible_colors"], 1)
        self.assertEqual(self.stats(report)["semi_transparent_pixels"], 2)
        self.profile["alpha_policy"] = "any"
        self.assertEqual(self.check()[0], 0)
        self.profile["alpha_policy"] = "opaque"
        self.assertEqual(self.check()[0], 1)
        (self.root / "tile.png").write_bytes(rgba([(255, 0, 0, 255)]))
        self.assertEqual(self.check()[0], 0)
        (self.root / "tile.png").write_bytes(rgba([(255, 0, 0, 0)]))
        self.assertEqual(self.check()[0], 1)

    def test_palette_and_color_budget_fail_separately_with_bounded_diagnostics(self):
        self.asset(rgba([(i, 2, 3, 255) for i in range(40)]))
        code, report = self.check()
        self.assertEqual(code, 1, report)
        self.assertEqual({f["rule"] for f in report["findings"]}, {"pixel-palette", "pixel-color-budget"})
        stats = self.stats(report)
        self.assertEqual(stats["visible_colors"], 40)
        self.assertEqual(stats["palette_violation_colors"], 40)
        self.assertEqual(stats["palette_violation_pixels"], 40)
        self.assertGreater(len(stats["palette_violation_samples"]), 0)
        self.assertLessEqual(len(stats["palette_violation_samples"]), 8)
        self.assertEqual(stats["palette_violation_samples"][0], {"x": 0, "y": 0, "rgb": "#000203"})

    def test_shared_profile_allows_different_subsets_and_per_file_budgets(self):
        self.profile["palette"] = ["#ff0000", "#00ff00"]
        self.profile["max_visible_colors"] = 1
        self.asset(rgba([(255, 0, 0, 255)]), "a.png")
        self.asset(rgba([(0, 255, 0, 255)]), "b.png")
        self.assertEqual(self.check()[0], 0)
        (self.root / "a.png").write_bytes(rgba([(255, 0, 0, 255), (0, 255, 0, 255)]))
        code, report = self.check()
        self.assertEqual(code, 1, report)
        self.assertEqual({f["rule"] for f in report["findings"]}, {"pixel-color-budget"})

    def test_sheet_budget_is_union_over_all_rows_and_frames(self):
        asset = self.asset(png(1, 2, bytes([0, 255, 0, 0, 255, 0, 0, 255, 0, 255])))
        asset["frames"] = [{"rect": [0, y, 1, 1], "duration_ms": 100} for y in (0, 1)]
        self.profile["max_visible_colors"] = 1
        code, report = self.check()
        self.assertEqual(code, 1, report)
        self.assertEqual(self.stats(report)["visible_colors"], 2)

    def test_rgb_trns_and_unused_palette_entries(self):
        self.asset(png(2, 1, bytes([0, 255, 0, 0, 7, 8, 9]), color=2, trns=struct.pack(">HHH", 7, 8, 9)))
        code, report = self.check()
        self.assertEqual(code, 0, report)
        self.assertEqual(self.stats(report)["transparent_pixels"], 1)
        for depth, packed in ((1, 0b01000000), (2, 0b00010000), (4, 0x01), (8, None)):
            with self.subTest(depth=depth):
                raw = b"\0" + (bytes([0, 1]) if depth == 8 else bytes([packed]))
                (self.root / "tile.png").write_bytes(png(2, 1, raw, color=3, depth=depth, palette=[255, 0, 0, 1, 2, 3], trns=[255, 0]))
                code, report = self.check()
                self.assertEqual(code, 0, report)
                self.assertEqual((self.stats(report)["visible_colors"], self.stats(report)["transparent_pixels"]), (1, 1))

    def test_indexed_partial_trns_defaults_to_opaque_and_checks_semialpha(self):
        self.asset(png(2, 1, b"\0\0\1", color=3, palette=[255, 0, 0, 0, 255, 0], trns=[128]))
        code, report = self.check()
        self.assertEqual(code, 1, report)
        self.assertEqual(self.stats(report)["semi_transparent_pixels"], 1)
        self.assertEqual(self.stats(report)["visible_colors"], 2)
        self.profile["alpha_policy"] = "any"
        self.assertEqual(self.check()[0], 0)

    def test_all_filters_rgb_and_rgba_with_previous_rows(self):
        # 每行还原为同样的两种颜色，字节固定以独立核验过滤器逆变换。
        self.profile["palette"] = ["#0A141E", "#28323C"]
        for color, raw in (
            (2, bytes([0, 10, 20, 30, 40, 50, 60, 1, 10, 20, 30, 30, 30, 30, 2, 0, 0, 0, 0, 0, 0, 3, 5, 10, 15, 15, 15, 15, 4, 0, 0, 0, 0, 0, 0])),
            (6, bytes([0, 10, 20, 30, 255, 40, 50, 60, 255, 1, 10, 20, 30, 255, 30, 30, 30, 0, 2, 0, 0, 0, 0, 0, 0, 0, 0, 3, 5, 10, 15, 128, 15, 15, 15, 0, 4, 0, 0, 0, 0, 0, 0, 0, 0])),
        ):
            with self.subTest(color=color):
                self.contract["assets"] = []
                self.asset(png(2, 5, raw, color=color))
                code, report = self.check()
                self.assertEqual(code, 0, report)
                self.assertEqual(self.stats(report)["visible_colors"], 2)
                self.assertEqual(self.stats(report)["opaque_pixels"], 10)

    def test_packed_indices_filters_and_padding_bits(self):
        self.asset(png(3, 2, bytes([1, 0x1B, 0xE5, 2, 0, 0]), color=3, depth=4, palette=[0, 0, 0] * 12))
        self.profile["palette"] = ["#000000"]
        self.assertEqual(self.check()[0], 0)
        # 第一行还原为 0x1B00；有效索引 1/B/0，尾部填充不会当成第 4 像素。

    def test_paeth_uses_all_three_neighbors_and_byte_wraparound(self):
        self.profile["palette"] = ["#1464C8", "#1E28D2", "#0A50FA", "#3214F0"]
        self.profile["max_visible_colors"] = 4
        self.asset(png(2, 2, bytes([0, 20, 100, 200, 30, 40, 210, 4, 246, 236, 50, 30, 236, 246]), color=2))
        code, report = self.check()
        self.assertEqual(code, 0, report)
        self.assertEqual(self.stats(report)["visible_colors"], 4)

    def test_unused_indexed_palette_slots_do_not_count(self):
        self.profile["max_visible_colors"] = 1
        self.asset(png(1, 1, b"\0\0", color=3, depth=2, palette=[255, 0, 0, 0, 255, 0, 11, 12, 13, 14, 15, 16]))
        code, report = self.check()
        self.assertEqual(code, 0, report)
        self.assertEqual(self.stats(report)["visible_colors"], 1)

    def test_unsupported_encoding_and_apng_are_incomplete(self):
        contents = [png(1, 1, b"\0" + b"\0" * 8, depth=16), png(1, 1, b"\0\0", color=0),
                    png(1, 1, b"\0" + b"\0" * 4, interlace=1),
                    png(1, 1, b"\0" + b"\0" * 4, before=[(b"acTL", struct.pack(">II", 1, 0)),
                        (b"fcTL", struct.pack(">IIIIIHHBB", 0, 1, 1, 0, 0, 1, 10, 0, 0))])]
        for content in contents:
            with self.subTest(content=content[:33]):
                self.contract["assets"] = []
                self.asset(content)
                code, report = self.check()
                self.assertEqual(code, 2, report)
                self.assertIn("pixel-format", {f["rule"] for f in report["findings"]})
                self.assertFalse(any(c["rule"] == "pixel-statistics" and c["status"] == "checked" for c in report["coverage"]))

    def test_non_png_profile_is_incomplete(self):
        self.asset(b"not decoded", "tile.webp")
        code, report = self.check()
        self.assertEqual(code, 2, report)
        self.assertIn("pixel-format", {f["rule"] for f in report["findings"]})

    def test_corrupt_png_and_bad_index_fail(self):
        good = rgba([(255, 0, 0, 255)])
        contents = [good[:-1], good[:-9] + b"!" + good[-8:],
                    png(1, 1, b"\0\2", color=3, palette=[255, 0, 0]),
                    png(1, 1, b"\5\0\0\0\0"), png(1, 1, b"\0")]
        for content in contents:
            with self.subTest(content=content):
                self.contract["assets"] = []
                self.asset(content)
                code, report = self.check()
                self.assertEqual(code, 1, report)

    def test_invalid_trns_fails(self):
        contents = [png(1, 1, b"\0\0\0\0\0", trns=[0]),
                    png(1, 1, b"\0\0", color=3, palette=[255, 0, 0], trns=[0, 255]),
                    png(1, 1, b"\0\0", color=3, palette=[255, 0, 0], trns=[]),
                    png(1, 1, b"\0\0\0\0", color=2, trns=[0]),
                    png(1, 1, b"\0\0\0\0", color=2, after=[(b"tRNS", b"\0" * 6)]),
                    png(1, 1, b"\0\0\0\0", color=2, trns=b"\0" * 6, before=[(b"tRNS", b"\0" * 6)])]
        for content in contents:
            self.contract["assets"] = []
            self.asset(content)
            self.assertEqual(self.check()[0], 1)

    def test_rgb_trns_ignores_high_bits_for_eight_bit_samples(self):
        self.asset(png(2, 1, bytes([0, 7, 8, 9, 255, 0, 0]), color=2, trns=struct.pack(">HHH", 0x107, 0x208, 0x309)))
        code, report = self.check()
        self.assertEqual(code, 0, report)
        self.assertEqual(self.stats(report)["transparent_pixels"], 1)
        self.assertEqual(self.stats(report)["visible_colors"], 1)

    def test_profiles_schema_and_references(self):
        self.asset(rgba([(255, 0, 0, 255)]))
        valid = copy.deepcopy(self.contract)
        mutations = [lambda c: c["pixel_profiles"].append(copy.deepcopy(c["pixel_profiles"][0])),
                     lambda c: c["assets"][0].update(pixel_profile="unknown")]
        for field in ("name", "palette", "max_visible_colors", "alpha_policy"):
            mutations.append(lambda c, field=field: c["pixel_profiles"][0].pop(field))
        for field, value in (("palette", ["red"]), ("palette", []), ("palette", ["#12345678"]),
                             ("max_visible_colors", 0), ("max_visible_colors", True), ("max_visible_colors", 1.5),
                             ("alpha_policy", "almost"), ("name", " ")):
            mutations.append(lambda c, field=field, value=value: c["pixel_profiles"][0].update({field: value}))
        for mutate in mutations:
            self.contract = copy.deepcopy(valid)
            mutate(self.contract)
            self.assertEqual(self.check()[0], 2, self.contract)

    def test_old_contract_does_not_opt_in(self):
        asset = self.asset(rgba([(1, 2, 3, 128)]))
        del asset["pixel_profile"]
        self.contract.pop("pixel_profiles")
        code, report = self.check()
        self.assertEqual(code, 0, report)
        self.assertTrue(any(c["rule"] == "pixel-profile" and c["status"] == "not-applicable" for c in report["coverage"]))

    def test_palette_rejects_trailing_newline_in_hex_color(self):
        self.profile["palette"] = ["#FF0000\n"]
        self.asset(rgba([(255, 0, 0, 255)]))
        self.assertEqual(self.check()[0], 2)

    def test_valid_pixel_limit_returns_incomplete_without_counts(self):
        width = 4 * 1024 * 1024 + 1
        self.asset(png(width, 1, b"\0" + bytes((width + 7) // 8), color=3, depth=1, palette=[255, 0, 0]))
        code, report = self.check()
        self.assertEqual(code, 2, report)
        self.assertEqual(report["status"], "incomplete")
        self.assertEqual({f["rule"] for f in report["findings"]}, {"pixel-format"})

    def test_color_metadata_does_not_transform_encoded_rgb(self):
        self.asset(png(1, 1, b"\0\xff\0\0\xff", before=[(b"gAMA", struct.pack(">I", 100000))]))
        code, report = self.check()
        self.assertEqual(code, 0, report)
        self.assertEqual(self.stats(report)["visible_colors"], 1)
        self.assertEqual(self.stats(report)["rgb_encoding"], "file-encoded-rgb-no-color-management")

    def test_schema_matches_pixel_profile_structure(self):
        import jsonschema
        schema = json.loads((ROOT / "skills/gdev-task/assets/game-dev-contract.schema.json").read_text(encoding="utf-8"))
        self.asset(rgba([(255, 0, 0, 255)]))
        validator = jsonschema.Draft202012Validator(schema)
        self.assertTrue(validator.is_valid(self.contract))
        for value in ("#FF0000\n", "red", "#FF000000"):
            self.profile["palette"] = [value]
            self.assertFalse(validator.is_valid(self.contract))
            self.assertEqual(self.check()[0], 2)

    def test_local_skill_configs_excluded_only_from_discovery(self):
        self.contract = {"schema_version": 1}
        for directory in (".agents/skills", ".codex/skills"):
            target = self.root / directory / "tool.gd"
            target.parent.mkdir(parents=True)
            target.write_text("var x = load(dynamic_path)\n", encoding="utf-8")
        self.assertEqual(self.check()[0], 0)
        (self.root / "scene.tscn").write_text('[ext_resource path="res://.agents/missing.png" type="Texture2D" id="1"]\n', encoding="utf-8")
        self.assertEqual(self.check()[0], 1)
        (self.root / "scene.tscn").unlink()
        self.contract["assets"] = [{"path": ".codex/missing.png", "source": "test", "license": "test"}]
        self.assertEqual(self.check()[0], 1)
        self.contract.pop("assets")
        (self.root / ".game").mkdir()
        (self.root / ".game/real.gd").write_text("var x = load(dynamic_path)\n", encoding="utf-8")
        self.assertEqual(self.check()[0], 2)


if __name__ == "__main__":
    unittest.main()

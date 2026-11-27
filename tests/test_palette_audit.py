"""用真实 PNG 和 CLI 验证近色候选、跨文件用途与退役色回流门禁。"""

import copy
import unittest

import test_pixel_checks as pixel_fixtures
from test_pixel_checks import rgba, png


class PaletteAuditTests(unittest.TestCase):
    asset = pixel_fixtures.PixelChecksTests.asset
    check = pixel_fixtures.PixelChecksTests.check
    stats = pixel_fixtures.PixelChecksTests.stats

    def setUp(self):
        pixel_fixtures.PixelChecksTests.setUp(self)
        self.profile.update(palette=["#FCECD3", "#FCECD4", "#0A0A0A", "#0C0A0A"], max_visible_colors=8,
                            palette_audit={"max_channel_delta": 3, "protected_colors": [
                                {"color": "#0C0A0A", "reason": "眼睛识别色"}]})

    def audit(self, report, name="sprites"):
        return next(c["evidence"] for c in report["coverage"] if c["rule"] == "palette-audit" and c["target"] == name)

    def test_near_colors_are_advisory_with_usage_and_protection(self):
        self.asset(rgba([(252, 236, 211, 255), (252, 236, 212, 255), (12, 10, 10, 255), (10, 10, 10, 0)]))
        self.asset(rgba([(252, 236, 212, 255)]), "next.png")
        code, report = self.check()
        self.assertEqual(code, 0, report)
        audit = self.audit(report)
        self.assertTrue(audit["coverage_complete"])
        self.assertEqual(audit["near_pair_count"], 2)
        self.assertEqual(audit["decision"], "manual-review")
        colors = {c["rgb"]: c for c in audit["colors"]}
        self.assertEqual((colors["#FCECD4"]["pixels"], colors["#FCECD4"]["asset_count"]), (2, 2))
        self.assertEqual(colors["#0C0A0A"]["protected_reason"], "眼睛识别色")
        self.assertEqual(audit["unused_palette_colors"], ["#0A0A0A"])
        self.assertEqual({f["level"] for f in report["findings"]}, {"warning"})
        before = {p.name: p.read_bytes() for p in self.root.iterdir()}
        self.assertEqual(self.check()[0], 0)
        self.assertEqual(before, {p.name: p.read_bytes() for p in self.root.iterdir()})

    def test_pairs_do_not_form_transitive_merge_clusters(self):
        self.profile.update(palette=["#000000", "#030000", "#060000"], palette_audit={"max_channel_delta": 3})
        self.asset(rgba([(0, 0, 0, 255), (3, 0, 0, 255), (6, 0, 0, 255)]))
        code, report = self.check()
        self.assertEqual(code, 0, report)
        pairs = self.audit(report)["near_pair_samples"]
        self.assertEqual({(p["a"], p["b"]) for p in pairs}, {("#000000", "#030000"), ("#030000", "#060000")})
        self.assertTrue(all(p["decision"] == "manual-review" for p in pairs))

    def test_groups_alpha_and_indexed_unused_slots_are_separate(self):
        self.profile["alpha_policy"] = "any"
        self.asset(png(2, 1, b"\0\0\1", color=3, depth=8,
                       palette=[252, 236, 211, 252, 236, 212, 12, 10, 10], trns=[0, 128, 255]))
        other = copy.deepcopy(self.profile)
        other["name"] = "ui"
        self.contract["pixel_profiles"].append(other)
        self.asset(rgba([(252, 236, 212, 255)]), "ui.png")["pixel_profile"] = "ui"
        code, report = self.check()
        self.assertEqual(code, 0, report)
        colors = {c["rgb"]: c for c in self.audit(report)["colors"]}
        self.assertEqual((colors["#FCECD4"]["pixels"], colors["#FCECD4"]["semi_transparent_pixels"]), (1, 1))
        self.assertEqual(colors["#0C0A0A"]["pixels"], 0)
        self.assertEqual(colors["#FCECD3"]["pixels"], 0)
        self.assertEqual(self.audit(report, "ui")["checked_assets"], 1)

    def test_failed_or_missing_assets_prevent_unused_claim(self):
        self.asset(rgba([(252, 236, 211, 255)]))
        self.asset(b"broken", "bad.png")
        self.asset(b"missing", "missing.png")
        (self.root / "missing.png").unlink()
        code, report = self.check()
        self.assertEqual(code, 1, report)
        audit = self.audit(report)
        self.assertFalse(audit["coverage_complete"])
        self.assertIsNone(audit["unused_palette_colors"])
        self.assertEqual(audit["unverified_assets"], ["bad.png", "missing.png"])

    def test_empty_group_has_no_unused_or_visual_pass_claim(self):
        code, report = self.check()
        self.assertEqual(code, 0, report)
        self.assertFalse(self.audit(report)["coverage_complete"])
        self.assertIsNone(self.audit(report)["unused_palette_colors"])

    def test_case_duplicates_and_pair_diagnostics_are_bounded(self):
        self.profile.update(palette=["#abcdef", "#ABCDEF"] + [f"#{v:06X}" for v in range(100)],
                            palette_audit={"max_channel_delta": 255})
        self.asset(rgba([(0, 0, 0, 255)]))
        code, report = self.check()
        self.assertEqual(code, 0, report)
        audit = self.audit(report)
        self.assertEqual(audit["duplicate_rgb_entries"], [{"rgb": "#ABCDEF", "entries": 2}])
        self.assertEqual(audit["near_pair_count"], 5050)
        self.assertEqual(len(audit["near_pair_samples"]), 64)
        self.assertTrue(audit["pairs_truncated"])

    def test_large_audit_is_incomplete_not_silently_truncated(self):
        self.profile.update(palette=[f"#{v:06X}" for v in range(513)], palette_audit={"max_channel_delta": 3})
        self.asset(rgba([(0, 0, 0, 255)]))
        code, report = self.check()
        self.assertEqual(code, 2, report)
        self.assertTrue(any(f["rule"] == "palette-audit-limit" for f in report["findings"]))

    def test_retired_color_reintroduction_fails_without_changing_other_group(self):
        self.profile["palette"].remove("#FCECD4")
        self.profile["approved_remaps"] = [{"from": "#fcecd4", "to": "#FCECD3", "reason": "项目已确认统一毛色"}]
        self.asset(rgba([(252, 236, 212, 255)]))
        other = {"name": "ui", "palette": ["#FCECD4"], "max_visible_colors": 8, "alpha_policy": "binary"}
        self.contract["pixel_profiles"].append(other)
        self.asset(rgba([(252, 236, 212, 255)]), "ui.png")["pixel_profile"] = "ui"
        code, report = self.check()
        self.assertEqual(code, 1, report)
        self.assertTrue(any(f["rule"] == "pixel-retired-color" and f["target"] == "tile.png" for f in report["findings"]))
        self.assertFalse(any(f["target"] == "ui.png" for f in report["findings"]))
        self.assertEqual(self.stats(report)["retired_color_samples"], [{"rgb": "#FCECD4", "to": "#FCECD3", "pixels": 1}])
        (self.root / "tile.png").write_bytes(rgba([(252, 236, 211, 255), (252, 236, 212, 0)]))
        self.assertEqual(self.check()[0], 0)

    def test_remaps_alone_work_without_near_color_audit(self):
        self.profile.pop("palette_audit")
        self.profile["palette"].remove("#FCECD4")
        self.profile["approved_remaps"] = [{"from": "#FCECD4", "to": "#FCECD3", "reason": "已确认"}]
        self.asset(rgba([(252, 236, 212, 128)]))
        self.assertTrue(any(f["rule"] == "pixel-retired-color" for f in self.check()[1]["findings"]))

    def test_invalid_audit_and_mapping_contracts_are_blocked(self):
        good = copy.deepcopy(self.profile)
        variants = [{"palette_audit": {"max_channel_delta": v}} for v in (-1, 256, True, 0.5)]
        variants += [{"palette_audit": {"max_channel_delta": 3, "protected_colors": [{"color": "#FFFFFF", "reason": "不存在"}]}}]
        variants += [{"approved_remaps": maps} for maps in (
            [{"from": "#FCECD4", "to": "#FCECD3", "reason": "旧色仍在允许色板"}],
            [{"from": "#FFFFFF", "to": "#FFFFFF", "reason": "自映射"}],
            [{"from": "#FFFFFF", "to": "#ABCDEF", "reason": "目标不在允许色板"}],
            [{"from": "#FFFFFF", "to": "#FFFFFE", "reason": "链"}, {"from": "#FFFFFE", "to": "#FCECD3", "reason": "链"}],
            [{"from": "#FFFFFF", "to": "#FCECD3", "reason": "重复"}, {"from": "#ffffff", "to": "#FCECD3", "reason": "重复"}],
        )]
        for variant in variants:
            with self.subTest(variant=variant):
                self.profile.clear()
                self.profile.update(copy.deepcopy(good))
                self.profile.update(variant)
                self.assertEqual(self.check()[0], 2)

    def test_new_schema_limits_match_standard_validator(self):
        import sys
        import jsonschema
        from test_tools import ROOT
        sys.path.insert(0, str(ROOT / "skills/gdev-verify/scripts"))
        from contract_schema import SCHEMA, validate
        validator = jsonschema.Draft202012Validator(SCHEMA)
        for threshold in (0, 3, 255, 256, -1, True, 3.5):
            self.profile["palette_audit"]["max_channel_delta"] = threshold
            try:
                validate(self.contract)
                accepted = True
            except ValueError:
                accepted = False
            self.assertEqual(accepted, validator.is_valid(self.contract))
            self.assertEqual(accepted, type(threshold) is int and 0 <= threshold <= 255)

    def test_reusable_fixture_audits_real_files_without_mutation(self):
        import shutil
        from test_tools import ROOT
        fixture = ROOT / "tests/fixtures/palette-audit"
        shutil.copytree(fixture, self.root, dirs_exist_ok=True)
        before = {p.name: p.read_bytes() for p in self.root.iterdir()}
        from test_tools import CHECK, run
        code, report = run(CHECK, "check", "--project", self.root)
        self.assertEqual(code, 0, report)
        self.assertEqual(self.audit(report, "world")["near_pair_count"], 2)
        self.assertEqual(self.audit(report, "world")["checked_assets"], 2)
        self.assertEqual(self.audit(report, "ui")["checked_assets"], 1)
        self.assertEqual(before, {p.name: p.read_bytes() for p in self.root.iterdir()})


if __name__ == "__main__":
    unittest.main()

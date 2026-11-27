"""隔离运行检查器的边界和真实引擎反例。"""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'skills/gdev-verify/scripts/inspect_project.py'
FIXTURE = ROOT / 'tests/fixtures/engineering'


class RuntimeTests(unittest.TestCase):
    def test_links_are_rejected_before_engine_start(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            project = root / 'project'
            project.mkdir()
            (project / 'project.godot').write_text('config_version=5')
            try:
                (project / 'escape').symlink_to(root, target_is_directory=True)
            except OSError:
                self.skipTest('当前 Windows 用户没有创建符号链接权限')
            p = subprocess.run([sys.executable, str(SCRIPT), '--project', str(project),
                                '--godot', 'missing-godot', '--output', str(root / 'output')],
                               capture_output=True, text=True, encoding='utf-8')
            self.assertEqual(p.returncode, 2)
            self.assertIn('junction', p.stdout)

    def test_output_cannot_be_inside_project(self):
        p = subprocess.run([sys.executable, str(SCRIPT), '--project', str(FIXTURE),
                            '--godot', 'missing-godot', '--output', str(FIXTURE / 'output')],
                           capture_output=True, text=True)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn('output', p.stdout)

    def test_full_contract_structure_is_checked_before_engine_start(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            project = root / 'project'
            project.mkdir()
            (project / 'project.godot').write_text('config_version=5')
            for contract in ({'schema_version': 99}, {'schema_version': 1, 'unknown': True},
                             {'schema_version': 1, 'pixel': {'viewport': 'wrong'}}):
                with self.subTest(contract=contract):
                    (project / 'game-dev-contract.json').write_text(json.dumps(contract), encoding='utf-8')
                    p = subprocess.run([sys.executable, str(SCRIPT), '--project', str(project), '--godot',
                                        'missing-godot', '--output', str(root / 'output')],
                                       capture_output=True, text=True, encoding='utf-8')
                    self.assertEqual(p.returncode, 2)
                    self.assertEqual(json.loads(p.stdout)['commands'], [])
                    self.assertFalse((root / 'output').exists())

    @unittest.skipUnless(os.environ.get('GODOT_BIN'), '设置 GODOT_BIN 执行真实引擎版本检查')
    def test_real_engine_contract_version_gate(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            project = root / 'project'
            project.mkdir()
            (project / 'project.godot').write_text('config_version=5')
            actual = subprocess.run([os.environ['GODOT_BIN'], '--version'], capture_output=True,
                                    text=True, encoding='utf-8', check=True).stdout.strip()
            matching = actual.split('.stable')[0]
            evidence = Path(os.environ['RUNTIME_EVIDENCE_DIR']) if os.environ.get('RUNTIME_EVIDENCE_DIR') else root
            for wanted, expected in [(matching, 0), ('4.5.1' if matching != '4.5.1' else '4.4.1', 1)]:
                with self.subTest(wanted=wanted, actual=actual):
                    contract = {'schema_version': 1, 'engine_version': wanted,
                                'expected_settings': {'display/window/size/viewport_width': 987}}
                    (project / 'game-dev-contract.json').write_text(json.dumps(contract), encoding='utf-8')
                    output = evidence / ('version-match' if expected == 0 else 'version-mismatch')
                    p = subprocess.run([sys.executable, str(SCRIPT), '--project', str(project), '--godot',
                                        os.environ['GODOT_BIN'], '--output', str(output)],
                                       capture_output=True, text=True, encoding='utf-8', timeout=180)
                    report = json.loads(p.stdout)
                    self.assertEqual(p.returncode, expected, report)
                    self.assertTrue(any(r['rule'] == 'engine-version' and r['target'] == 'engine_version'
                                        and r['status'] == ('pass' if expected == 0 else 'fail')
                                        for r in report['results']), report)
                    if expected:
                        self.assertEqual(len(report['commands']), 1, report)
                        self.assertFalse((output / 'import.log').exists())

    @unittest.skipUnless(os.environ.get('GODOT_BIN'), '设置 GODOT_BIN 执行真实引擎检查')
    def test_real_engine_and_mutations(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            project = base / 'project'
            shutil.copytree(FIXTURE, project)
            before = {str(p.relative_to(project)): p.read_bytes() for p in project.rglob('*') if p.is_file()}

            def run(name):
                output = Path(os.environ['RUNTIME_EVIDENCE_DIR']) / name if os.environ.get('RUNTIME_EVIDENCE_DIR') else base / name
                p = subprocess.run([sys.executable, str(SCRIPT), '--project', str(project),
                                    '--godot', os.environ['GODOT_BIN'], '--output', str(output)],
                                   capture_output=True, text=True, encoding='utf-8', timeout=180)
                report = json.loads(p.stdout)
                return p.returncode, report

            code, report = run('good')
            self.assertEqual(code, 0, report)
            self.assertTrue(any(r['rule'] == 'runtime-property' for r in report['results']))
            self.assertEqual(before, {str(p.relative_to(project)): p.read_bytes() for p in project.rglob('*') if p.is_file()})
            self.assertIn('target-device', report['manual'])
            path = project / 'main.gd'
            original = path.read_text(encoding='utf-8')
            anchor = 'func _process(_delta: float) -> void:\n'
            self.assertIn(anchor, original)
            path.write_text(original.replace(anchor, anchor + '\tif samples == 0:\n\t\tOS.delay_msec(100)\n'), encoding='utf-8')
            try:
                code, report = run('slow-first-frame')
                self.assertEqual(code, 0, report)
                self.assertTrue(any(r['rule'] == 'runtime-property' and r['target'] == 'res://main.tscn:.:camera_sample_safe'
                                    and r['status'] == 'pass' for r in report['results']), report)
            finally:
                path.write_text(original, encoding='utf-8')
            mutations = {
                'filter': ('main.tscn', 'texture_filter = 1', 'texture_filter = 2'),
                'shared': ('main.gd', 'source.duplicate(true)', 'source'),
                'cancel': ('main.gd', 'if token == generation:', 'if true:'),
                'migration': ('main.gd', 'old.get("coins", 0)', 'old.get("missing", 0)'),
                'focus': ('main.tscn', 'focus_mode = 2', 'focus_mode = 0'),
                'layout': ('main.tscn', 'offset_right = 600.0', 'offset_right = 40.0'),
                'camera': ('main.gd', '$Camera2D.position = (world * 0.5).round()', '$Camera2D.position = world * 0.5'),
                'corrupt': ('main.gd', 'return {"version": 2, "currency": 0}', 'return {"version": 2, "currency": -1}'),
                'glyph': ('game-dev-contract.json', '"glyphs":"Continue"', '"glyphs":"\\udbff\\udfff"'),
                'budget': ('game-dev-contract.json', '"max_memory_mb":256.0', '"max_memory_mb":0.001'),
            }
            expected_failures = {
                'filter': ('runtime-property', 'res://main.tscn:Pixel:texture_filter'),
                'shared': ('runtime-property', 'res://main.tscn:.:nested_isolated'),
                'cancel': ('runtime-property', 'res://main.tscn:.:cancelled_safe'),
                'migration': ('runtime-property', 'res://main.tscn:.:migration_safe'),
                'focus': ('runtime-ui-focus', 'res://main.tscn:Menu/Modal/Button:en'),
                'layout': ('runtime-ui-fit', 'res://main.tscn:Menu/Modal/Button:en'),
                'camera': ('runtime-property', 'res://main.tscn:.:camera_sample_safe'),
                'corrupt': ('runtime-property', 'res://main.tscn:.:corrupt_save_safe'),
                'glyph': ('runtime-ui-glyph', 'res://main.tscn:Menu/Modal/Button:en'),
                'budget': ('runtime-performance-memory', 'res://main.tscn'),
            }
            for name, (file, old, new) in mutations.items():
                with self.subTest(mutation=name):
                    path = project / file
                    original = path.read_text(encoding='utf-8')
                    self.assertIn(old, original)
                    path.write_text(original.replace(old, new), encoding='utf-8')
                    try:
                        code, report = run(name)
                        self.assertEqual(code, 1, (name, report))
                        rule, target = expected_failures[name]
                        self.assertTrue(any(r['status'] == 'fail' and r['rule'] == rule and r['target'] == target
                                            for r in report['results']), (name, rule, target, report))
                    finally:
                        path.write_text(original, encoding='utf-8')


if __name__ == '__main__':
    unittest.main()

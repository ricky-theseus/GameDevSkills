"""在独立副本与用户目录中验证原创 UI，保留原始报告和错误变体证据。"""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

SOURCE = Path(__file__).resolve().parent
ROOT = SOURCE.parents[2]
INSPECTOR = ROOT / "skills/gdev-verify/scripts/inspect_project.py"
IGNORED = {".godot", "__pycache__", ".git", ".work"}


def snapshot(folder):
    result = {}
    for path in sorted(folder.rglob("*")):
        if any(part in IGNORED for part in path.relative_to(folder).parts):
            continue
        if path.is_symlink() or getattr(path.lstat(), "st_file_attributes", 0) & 0x400:
            raise ValueError("拒绝链接或 junction: " + str(path))
        if path.is_file():
            result[path.relative_to(folder).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return result


def run_suite(godot, output, mutations=False, render=False):
    godot, output = godot.resolve(), output.resolve()
    if not godot.is_file():
        raise ValueError("缺少明确可用的 Godot 引擎，未执行")
    if output.is_relative_to(SOURCE) or SOURCE.is_relative_to(output):
        raise ValueError("证据目录不得与来源工程重叠")
    if output.exists() and any(output.iterdir()):
        raise ValueError("证据目录必须为全新或空目录")
    if sys.platform not in ("win32", "linux"):
        raise ValueError("当前隔离实现只验证 Windows/Linux")
    before = snapshot(SOURCE)
    cache_before = (SOURCE / ".godot").exists()
    output.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    for key in ("APPDATA", "LOCALAPPDATA", "XDG_DATA_HOME", "XDG_CONFIG_HOME", "XDG_CACHE_HOME", "TMPDIR", "TMP", "TEMP"):
        target = output / "user" / key
        target.mkdir(parents=True, exist_ok=True)
        env[key] = str(target)
    report = {"status": "fail", "commands": [], "mutations": [], "tested_locales": ["en", "de"],
              "source_sha256": before, "captures": [], "not_tested": ["CJK", "RTL", "physical keyboard/gamepad/touch", "target device"],
              "engine": {"path": str(godot), "sha256": hashlib.sha256(godot.read_bytes()).hexdigest()}}

    def command(name, args):
        args = list(map(str, args))
        process = subprocess.run(args, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180)
        log = process.stdout + process.stderr
        (output / (name + ".log")).write_text(log, encoding="utf-8")
        report["commands"].append({"name": name, "argv": args, "exit_code": process.returncode})
        return process.returncode, log

    def clone(name):
        project = output / name
        shutil.copytree(SOURCE, project, ignore=shutil.ignore_patterns(*IGNORED))
        (project / "override.cfg").write_text('[application]\nconfig/use_custom_user_dir=false\nconfig/custom_user_dir_name="ui-fixture"\n', encoding="utf-8")
        return project

    def engine_check(project, name):
        code, log = command(name + "-import", [godot, "--headless", "--path", project, "--editor", "--import", "--quit", "--log-file", output / (name + "-import.engine.log")])
        if code or any(mark in log for mark in ("SCRIPT ERROR:", "ERROR:")):
            raise ValueError(name + " 导入失败，不能把解析错误当作变异检出")
        result_file = output / (name + ".json")
        code, log = command(name, [godot, "--headless", "--path", project, "--log-file", output / (name + ".engine.log"), "--script", "res://validate.gd", "--", result_file])
        if any(mark in log for mark in ("SCRIPT ERROR:", "ERROR:")) or not result_file.is_file():
            raise ValueError(name + " 未产生有效行为报告")
        data = json.loads(result_file.read_text(encoding="utf-8"))
        if not Path(data["user_data_dir"]).resolve().is_relative_to(output / "user"):
            raise ValueError("Godot user:// 未落在隔离目录")
        return code, data

    try:
        version_code, version_log = command("version", [godot, "--version"])
        if version_code:
            raise ValueError("无法取得引擎版本")
        report["engine"]["version"] = version_log.strip()
        # 图像可重建检查只比较内存内容，不向来源工程重写文件。
        spec = importlib.util.spec_from_file_location("ui_kit_generator", SOURCE / "generate_kit.py")
        generator = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(generator)
        if any((SOURCE / "kit" / name).read_bytes() != content for name, content in generator.build().items()):
            raise ValueError("原始 PNG 与几何生成来源不一致")
        project = clone("baseline")
        code, data = engine_check(project, "behavior")
        if code or data["failures"]:
            raise ValueError("基线 UI 行为检查失败，见 behavior.json")
        report["behavior_checks"] = len(data["checks"])
        inspector_code, _ = command("runtime-contract", [sys.executable, INSPECTOR, "--project", SOURCE, "--godot", godot, "--output", output / "runtime"])
        if inspector_code:
            raise ValueError("运行契约未通过，见 runtime/report.json")
        if mutations:
            cases = [
                ("missing-theme", "main.tscn", 'theme = ExtResource("2")', "theme = null", "theme-assigned"),
                ("image-replaces-text", "main.tscn", '[node name="Flavor" type="Label"', '[node name="Flavor" type="TextureRect"', "text-control:Panel/Columns/Body/Details/Flavor"),
                ("wrong-translation-key", "main.gd", 'tr("BURN")', 'tr("BURN_MISSING")', "translation:en:Panel/Columns/Body/Details/Mechanics"),
                ("wrong-mechanics", "main.gd", 'int(data.blade.damage)', '99', "translation:en:Panel/Columns/Body/Details/Mechanics"),
                ("wrong-focus", "main.gd", "blade.grab_focus.call_deferred()", "back.grab_focus.call_deferred()", "initial-focus"),
            ]
            for name, filename, old, new, expected in cases:
                mutant = clone(name)
                path = mutant / filename
                content = path.read_text(encoding="utf-8")
                if content.count(old) != 1:
                    raise ValueError(name + " 变异锚点不唯一")
                content = content.replace(old, new)
                if name == "image-replaces-text":
                    start = content.index('[node name="Flavor"')
                    end = content.index('[node name="Actions"', start)
                    block = content[start:end].replace('text = "FLAVOR"\n', '').replace('autowrap_mode = 2\n', '')
                    block += 'texture = ExtResource("3")\nexpand_mode = 1\ncustom_minimum_size = Vector2(32, 32)\n\n'
                    content = content[:start] + block + content[end:]
                path.write_text(content, encoding="utf-8")
                code, data = engine_check(mutant, name)
                detected = code == 1 and any(check["name"] == expected and not check["pass"] for check in data["checks"])
                report["mutations"].append({"name": name, "expected_failure": expected, "detected": detected})
                if not detected:
                    raise ValueError(name + " 没有检出预期行为错误")
        if render:
            for locale in ("en", "de"):
                capture = output / (locale + ".png")
                code, log = command("capture-" + locale, [godot, "--path", project, "--position", "-10000,-10000", "--log-file", output / ("capture-" + locale + ".engine.log"), "--script", "res://capture.gd", "--", capture, locale])
                if code or "UI_CAPTURE_RESULT: 0" not in log or not capture.is_file() or any(mark in log for mark in ("SCRIPT ERROR:", "ERROR:")):
                    raise ValueError(locale + " 截图未完成")
                report["captures"].append({"path": str(capture), "sha256": hashlib.sha256(capture.read_bytes()).hexdigest()})
        report["status"] = "pass"
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        report["error"] = str(error)
    report["source_cache_unchanged"] = (SOURCE / ".godot").exists() == cache_before
    report["source_unchanged"] = snapshot(SOURCE) == before and report["source_cache_unchanged"]
    if not report["source_unchanged"]:
        report["status"] = "fail"
        report["error"] = "来源文件哈希发生变化"
    (output / "summary.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--mutations", action="store_true")
    parser.add_argument("--render", action="store_true")
    args = parser.parse_args()
    try:
        report = run_suite(args.godot, args.output, args.mutations, args.render)
    except (OSError, ValueError) as error:
        print(json.dumps({"status": "blocked", "error": str(error)}, ensure_ascii=False))
        return 2
    print(json.dumps({"status": report["status"], "summary": str(args.output / "summary.json"), "error": report.get("error")}, ensure_ascii=False))
    return 0 if report["status"] == "pass" else 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())

"""按验证层级运行隔离回归；每次执行保存独立、可追溯的证据。"""

import argparse
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import uuid

ROOT = Path(__file__).resolve().parents[1]
BASELINES = {"4.4.1", "4.5.1"}
IGNORED = {".godot", ".git", "__pycache__", ".work"}
ERROR = re.compile(r"SCRIPT ERROR|Parse Error|^ERROR:", re.MULTILINE)


def digest(path):
    result = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            result.update(block)
    return result.hexdigest()


def source_provenance(root):
    """只收集作为输入的源码、fixture、测试和工具链声明，排除运行输出。"""
    inputs = [root / name for name in ("skills", "scripts", "tests/fixtures", ".github")]
    inputs += [root / name for name in ("requirements-dev.txt", "toolchain-lock.json", "tests/host-cases.json",
                                       "tests/run_art_ui_behavior.py", "tests/art-ui-cases.json")]
    inputs += list((root / "tests").glob("test*.py"))
    inputs += [root / "tests/results" / label / "project" for label in ("with-skills", "repair")]
    inputs += [root / "tests/results/with-skills/evidence/coexist_smoke.gd"]
    files = {}
    for item in inputs:
        candidates = item.rglob("*") if item.is_dir() else [item]
        for path in candidates:
            if any(part in IGNORED for part in path.relative_to(root).parts) or path.suffix in {".log", ".tmp", ".pyc"}:
                continue
            if path.is_symlink() or (path.exists() and getattr(path.lstat(), "st_file_attributes", 0) & 0x400):
                raise ValueError("来源输入包含链接：" + str(path))
            if path.is_file():
                files[path.relative_to(root).as_posix()] = digest(path)
    serialized = json.dumps(files, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return {"sha256": hashlib.sha256(serialized).hexdigest(), "files": dict(sorted(files.items()))}


def load_toolchain(path):
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict) or not isinstance(data.get("sha256"), dict) or not data.get("godot"):
        raise ValueError("工具链文件必须声明 godot 与 sha256 映射")
    hashes = {}
    for name, expected in data["sha256"].items():
        candidate = Path(name)
        candidate = (path.parent / candidate).resolve() if not candidate.is_absolute() else candidate.resolve()
        if not isinstance(expected, str) or not re.fullmatch("[0-9a-f]{64}", expected) or not candidate.is_file() or digest(candidate) != expected:
            raise ValueError("工具链文件缺失或哈希不匹配：" + str(candidate))
        hashes[str(candidate)] = expected
    result = dict(data)
    for key in ("godot", "template"):
        if data.get(key):
            candidate = Path(data[key])
            candidate = (path.parent / candidate).resolve() if not candidate.is_absolute() else candidate.resolve()
            if str(candidate) not in hashes:
                raise ValueError("工具链未锁定 " + key + " 的哈希")
            result[key] = candidate
        else:
            result[key] = None
    result["sha256"] = hashes
    result["manifest"] = {"path": str(path.resolve()), "sha256": digest(path)}
    return result


def exit_code(results):
    required = [r["status"] for r in results if r["requirement"] == "required"]
    if "fail" in required:
        return 1
    return 2 if any(status != "pass" for status in required) else 0


def build_parser():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", choices=("static", "engine", "release"), default="static")
    parser.add_argument("--toolchain", type=Path)
    parser.add_argument("--godot", type=Path)
    parser.add_argument("--template", type=Path)
    parser.add_argument("--skill-validator", type=Path)
    parser.add_argument("--capture", action="store_true")
    parser.add_argument("--export", action="store_true", help="兼容旧参数，等同 --profile release")
    parser.add_argument("--output", type=Path, help="独立空目录；默认 .work/ci/<UTC+uuid>")
    return parser


def profile(args):
    return "release" if args.export else args.profile


class Runner:
    def __init__(self, output, selected_profile, root=ROOT):
        self.root = root.resolve()
        absolute = output.absolute()
        for parent in (absolute, *absolute.parents):
            if parent.is_symlink() or (parent.exists() and getattr(parent.lstat(), "st_file_attributes", 0) & 0x400):
                raise ValueError("输出路径不能经过链接：" + str(parent))
        self.output = output.resolve()
        if self.output == self.root or any(self.output.is_relative_to(self.root / name) for name in ("skills", "scripts", "tests", ".github")):
            raise ValueError("输出不能放在来源目录中")
        if self.output.exists() and (not self.output.is_dir() or any(self.output.iterdir())):
            raise ValueError("输出目录必须全新或为空")
        self.output.mkdir(parents=True, exist_ok=True)
        self.run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ-") + uuid.uuid4().hex[:12]
        self.selected_profile = selected_profile
        self.results = []
        self.evidence = {"engine": None, "template": None, "adaptations": []}
        self.env = os.environ.copy()
        for key in ("APPDATA", "LOCALAPPDATA", "TEMP", "TMP", "XDG_DATA_HOME", "XDG_CONFIG_HOME", "XDG_CACHE_HOME", "XDG_STATE_HOME", "XDG_RUNTIME_DIR"):
            folder = self.output / "runtime" / key.lower()
            folder.mkdir(parents=True, exist_ok=True)
            if key == "XDG_RUNTIME_DIR" and os.name != "nt":
                folder.chmod(0o700)
            self.env[key] = str(folder)
        self.initial_source = source_provenance(self.root)

    def note(self, name, status, reason, requirement="required"):
        log = self.output / (name + ".log")
        log.write_text(reason + "\n", encoding="utf-8")
        entry = {"name": name, "requirement": requirement, "status": status, "reason": reason, "command": [], "log": str(log), "evidence": [str(log)]}
        self.results.append(entry)
        return entry

    def command(self, name, command, marker=None, expect_failure=False, seconds=120, requirement="required", engine=False, emit=True):
        command = list(map(str, command))
        engine_log = self.output / (name + ".engine.log")
        if engine and "--version" not in command:
            index = command.index("--") if "--" in command else len(command)
            command[index:index] = ["--log-file", str(engine_log)]
        try:
            process = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=seconds, cwd=self.root, env=self.env)
            log = process.stdout + process.stderr
            code = process.returncode
            # 预期失败必须同时具备非零退出和指定断言，不能让任意崩溃冒充变异检出。
            passed = (code != 0 if expect_failure else code == 0 and ERROR.search(log) is None)
            if marker:
                passed = passed and marker in log
            status = "pass" if passed else "fail"
        except subprocess.TimeoutExpired as error:
            captured = error.stdout or b""
            captured += error.stderr or b""
            if isinstance(captured, bytes):
                captured = captured.decode("utf-8", errors="replace")
            log, code, status = captured + "\n超时：" + str(error), None, "blocked"
        except OSError as error:
            log, code, status = str(error), None, "blocked"
        log_path = self.output / (name + ".log")
        log_path.write_text(log, encoding="utf-8")
        evidence = [str(log_path)] + ([str(engine_log)] if engine_log.is_file() else [])
        self.results.append({"name": name, "requirement": requirement, "status": status, "command": command, "exit_code": code, "expected_failure": expect_failure, "marker": marker, "log": str(log_path), "evidence": evidence})
        if emit:
            print(name + ": " + status, flush=True)
        return status == "pass", log

    def copy_project(self, source, name):
        if not source.is_dir():
            raise ValueError("缺少回归工程：" + str(source))
        for item in source.rglob("*"):
            if any(part in IGNORED for part in item.relative_to(source).parts):
                continue
            if item.is_symlink() or (item.exists() and getattr(item.lstat(), "st_file_attributes", 0) & 0x400):
                raise ValueError("回归工程含链接：" + str(item))
        destination = self.output / "projects" / name
        shutil.copytree(source, destination, ignore=shutil.ignore_patterns(*IGNORED, "*.log"))
        return destination

    def finish(self):
        after = source_provenance(self.root)
        unchanged = after == self.initial_source
        self.note("source-unchanged", "pass" if unchanged else "fail", "来源工程及工具输入哈希保持一致" if unchanged else "运行期间来源输入发生变化；本次证据不能绑定单一版本")
        code = exit_code(self.results)
        report = {"schema_version": 1, "run_id": self.run_id, "profile": self.selected_profile, "status": {0: "pass", 1: "fail", 2: "blocked"}[code], "work": str(self.output), "source": self.initial_source, "source_after_sha256": after["sha256"], "engine": self.evidence["engine"], "template": self.evidence["template"], "evidence": self.evidence, "commands": [r["command"] for r in self.results if r["command"]], "results": self.results, "limitations": ["静态通过不代表引擎/视觉/物理设备验证", "headless 帧时间仅作逻辑回归", "本机可执行导出不代表签名、认证或商店审核"]}
        report["environment"] = {"python": sys.version, "platform": sys.platform, "os": os.name, "packages": {}}
        for package in ("PyYAML", "jsonschema", "attrs", "jsonschema-specifications", "referencing", "rpds-py"):
            try:
                report["environment"]["packages"][package] = importlib.metadata.version(package)
            except importlib.metadata.PackageNotFoundError:
                report["environment"]["packages"][package] = "unavailable"
        (self.output / "summary.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(json.dumps({"run_id": self.run_id, "status": report["status"], "summary": str(self.output / "summary.json")}, ensure_ascii=False))
        return code


def static_contract(runner, project, engine_version):
    command = [sys.executable, ROOT / "skills/gdev-verify/scripts/check_project.py", "check", "--project", project]
    if engine_version:
        command += ["--engine-version", engine_version]
    _, log = runner.command("contract", command, emit=False)
    contract_result = runner.results[-1]
    if not engine_version:
        try:
            report = json.loads(log)
            if report["status"] == "incomplete" and report["findings"] and all(f["rule"] == "engine-version" and f["level"] == "review" for f in report["findings"]):
                runner.results[-1]["status"] = "pass"
                runner.results[-1]["reason"] = "已声明静态规则通过；版本核验归入单独的可选未运行项"
                runner.note("contract-engine-version", "not-run", "未提供真实引擎版本，未验证契约版本", "optional")
        except (ValueError, KeyError, TypeError):
            pass
    print("contract: " + contract_result["status"], flush=True)


def engine_suite(runner, godot, project, capture):
    def engine(name, folder, arguments, **kwargs):
        return runner.command(name, [godot, "--headless", "--path", folder, *arguments], engine=True, **kwargs)
    imported, _ = engine("engine-import", project, ["--editor", "--import", "--quit"])
    if imported:
        engine("engine-runtime", project, ["--script", "res://validate.gd"], marker="RESULT: 0 failure(s)")
        engine("asset-import", project, ["--script", "res://check_asset.gd"], marker="ASSET_IMPORT_PASS")
    else:
        runner.note("engine-runtime", "blocked", "reward 导入未通过")
        runner.note("asset-import", "blocked", "reward 导入未通过")
    for label, script, marker in (("with-skills", "res://tests/smoke.gd", "RESULT: 56 checks; 0 failures"), ("repair", "res://validate.gd", "RESULT: 0 failure(s)")):
        replay = runner.copy_project(ROOT / "tests/results" / label / "project", label)
        ok, _ = engine(label + "-import", replay, ["--editor", "--import", "--quit"])
        if ok:
            engine(label + "-runtime", replay, ["--script", script], marker=marker)
            if label == "with-skills":
                engine("coexist-runtime", replay, ["--script", ROOT / "tests/results/with-skills/evidence/coexist_smoke.gd"], marker="RESULT: 11 checks; PASS")
                if capture:
                    shutil.copy2(ROOT / "tests/fixtures/reward/capture.gd", replay / "capture.gd")
                    runner.command("with-skills-capture", [godot, "--path", replay, "--position", "-10000,-10000", "--script", "res://capture.gd", "--", runner.output / "with-skills-zh.png", "zh"], marker="CAPTURE_RESULT 0", engine=True)
        else:
            runner.note(label + "-runtime", "blocked", "回归工程导入失败")
    inspector = ROOT / "skills/gdev-verify/scripts/inspect_project.py"
    engineering = ROOT / "tests/fixtures/engineering"
    runner.command("engineering-headless", [sys.executable, inspector, "--project", engineering, "--godot", godot, "--output", runner.output / "engineering-headless"], seconds=180)
    ui_command = [sys.executable, ROOT / "tests/fixtures/ui-kit/run_fixture.py", "--godot", godot,
                  "--output", runner.output / "ui-kit", "--mutations"]
    if capture:
        ui_command.append("--render")
    runner.command("ui-kit-behavior", ui_command, marker='"status": "pass"', seconds=300)
    if capture:
        runner.command("engineering-render", [sys.executable, inspector, "--project", engineering, "--godot", godot, "--output", runner.output / "engineering-render", "--render"], seconds=180)
        runner.command("render-capture", [godot, "--path", project, "--position", "-10000,-10000", "--script", "res://capture.gd", "--", runner.output / "render.png"], marker="CAPTURE_RESULT 0", engine=True)
        for filename in ("render.png", "with-skills-zh.png"):
            if (runner.output / filename).is_file():
                runner.evidence.setdefault("captures", []).append({"path": str(runner.output / filename), "sha256": digest(runner.output / filename)})
            else:
                runner.note("missing-" + filename, "fail", "capture 命令未生成截图")
    else:
        runner.note("render-capture", "not-run", "未请求桌面渲染；无截图或渲染验证通过声明", "optional")
    mutant = runner.copy_project(project, "mutant-shared-state")
    script = mutant / "reward.gd"
    before = script.read_text(encoding="utf-8")
    replacement = "var is_claimed: bool:\n\tget:\n\t\treturn data.was_claimed\n\tset(value):\n\t\tdata.was_claimed = value"
    after = before.replace("var is_claimed: bool = false", replacement)
    if before == after:
        runner.note("mutant-shared-state", "blocked", "变异锚点已变化；未运行假阳性断言")
    else:
        script.write_text(after, encoding="utf-8")
        data = mutant / "reward_data.gd"
        data.write_text(data.read_text(encoding="utf-8") + "\nvar was_claimed: bool = false\n", encoding="utf-8")
        imported, _ = engine("mutant-import", mutant, ["--editor", "--import", "--quit"])
        if imported:
            engine("mutant-shared-state", mutant, ["--script", "res://validate.gd"], marker="FAIL: Enter claims only focused reward", expect_failure=True)
        else:
            runner.note("mutant-shared-state", "blocked", "变异工程未通过导入，不能将解析失败当作行为错误检出")


def export_fixture(runner, godot, template, project):
    if template is None or not template.is_file():
        runner.note("export", "blocked", "release profile 缺少明确提供并记录哈希的导出模板")
        runner.note("export-startup", "blocked", "未生成可执行文件")
        return
    if os.name not in {"nt", "posix"} or (os.name == "posix" and not sys.platform.startswith("linux")):
        runner.note("export", "blocked", "当前宿主不是 Windows/Linux 导出验收平台")
        return
    platform = "Windows Desktop" if os.name == "nt" else "Linux"
    target = runner.output / "export" / ("reward.exe" if os.name == "nt" else "reward.x86_64")
    target.parent.mkdir()
    # 只在隔离原创 fixture 自建预设，绝不读取或安装用户全局模板。
    preset = '[preset.0]\nname="CI Test"\nplatform=' + json.dumps(platform) + '\nrunnable=true\nexport_filter="all_resources"\ninclude_filter=""\nexclude_filter=""\nexport_path=""\n[preset.0.options]\ncustom_template/debug=' + json.dumps(str(template.resolve()).replace("\\", "/")) + '\ncustom_template/release=""\nbinary_format/embed_pck=true\nbinary_format/architecture="x86_64"\ncodesign/enable=false\napplication/modify_resources=false\n'
    (project / "export_presets.cfg").write_text(preset, encoding="utf-8")
    ok, _ = runner.command("export", [godot, "--headless", "--path", project, "--export-debug", "CI Test", target], engine=True, seconds=180)
    if ok and target.is_file():
        target.chmod(target.stat().st_mode | 0o111)
        runner.evidence["export"] = {"path": str(target), "sha256": digest(target), "platform": platform}
        runner.command("export-startup", [target, "--headless", "--quit-after", "20"], engine=True)
    else:
        if ok:
            runner.note("export-file", "fail", "引擎退出 0 但没有生成导出程序")
        runner.note("export-startup", "blocked", "未生成通过导出检查的可执行文件")


def execute(args):
    selected = profile(args)
    default_name = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ-") + uuid.uuid4().hex[:12]
    runner = Runner(args.output or ROOT / ".work/ci" / default_name, selected)
    try:
        toolchain = load_toolchain(args.toolchain.resolve()) if args.toolchain else None
        godot = args.godot.resolve() if args.godot else toolchain["godot"] if toolchain else None
        template = args.template.resolve() if args.template else toolchain["template"] if toolchain else None
        if toolchain:
            for key, value in (("godot", godot), ("template", template)):
                if value and str(value) not in toolchain["sha256"]:
                    raise ValueError("显式 " + key + " 未包含在工具链哈希映射中")
            runner.evidence["toolchain"] = {k: v for k, v in toolchain.items() if k not in {"godot", "template"}}
        for key, value in (("engine", godot), ("template", template)):
            if value and value.is_file():
                runner.evidence[key] = {"path": str(value), "sha256": digest(value), "verification": "manifest-sha256" if toolchain else "manual-file-hash"}
        runner.command("unit", [sys.executable, "-X", "utf8", "-m", "unittest", "discover", "-s", "tests", "-v"], marker="OK", seconds=180)
        runner.command("collection", [sys.executable, ROOT / "scripts/validate_collection.py"], seconds=60)
        runner.command("publication-privacy", [sys.executable, ROOT / "scripts/release_privacy.py", "check"], seconds=60)
        if args.skill_validator:
            for skill in sorted((ROOT / "skills").iterdir()):
                if skill.is_dir():
                    runner.command("format-" + skill.name, [sys.executable, "-X", "utf8", args.skill_validator, skill], marker="Skill is valid!")
        else:
            runner.note("skill-validator", "not-run", "未指定外部官方校验器；仓库标准校验由 collection 执行", "optional")
        project = runner.copy_project(ROOT / "tests/fixtures/reward", "reward")
        version_output, version = None, None
        if selected != "static":
            if godot and godot.is_file():
                ok, output = runner.command("engine-version", [godot, "--version"], engine=True)
                match = re.search(r"(?m)^(\d+\.\d+\.\d+)[^\r\n]*", output)
                if ok and match:
                    version, version_output = match.group(1), match.group()
                    runner.evidence["engine"]["version"] = version_output
                    if toolchain and toolchain.get("version") != version:
                        raise ValueError("引擎实际版本与工具链声明不一致")
                else:
                    runner.note("engine-suite", "blocked", "无法取得引擎实际版本")
            else:
                runner.note("engine-suite", "blocked", "engine/release profile 缺少可用 --godot 或 --toolchain")
        if version in BASELINES:
            contract_file = project / "game-dev-contract.json"
            contract = json.loads(contract_file.read_text(encoding="utf-8"))
            original = contract.get("engine_version")
            contract["engine_version"] = version
            contract_file.write_text(json.dumps(contract, ensure_ascii=False, indent=2), encoding="utf-8")
            runner.evidence["adaptations"].append({"target": str(contract_file), "field": "engine_version", "from": original, "to": version, "reason": "仅隔离原创 fixture 的矩阵基线版本；来源工程不变"})
        static_contract(runner, project, version_output)
        if version in BASELINES:
            engine_suite(runner, godot, project, args.capture)
            if selected == "release":
                export_fixture(runner, godot, template, project)
            else:
                runner.note("export", "not-run", "engine profile 未请求 release 验收", "optional")
        elif version:
            runner.note("engine-suite", "blocked", "原创 CI fixture 只接受已声明矩阵 4.4.1/4.5.1；不自动迁移其他版本")
        elif selected == "static":
            runner.note("engine-suite", "not-run", "static profile 未执行引擎", "not-applicable")
            runner.note("export", "not-run", "static profile 未执行导出", "not-applicable")
            runner.note("render-capture", "not-run", "static profile 未执行渲染", "not-applicable")
        if selected == "release" and version not in BASELINES:
            runner.note("export", "blocked", "引擎版本尚未通过矩阵前置检查")
    except (OSError, ValueError, TypeError, KeyError) as error:
        runner.note("pipeline-input", "blocked", str(error))
    return runner.finish()


def main():
    args = build_parser().parse_args()
    try:
        return execute(args)
    except (OSError, ValueError, TypeError, KeyError) as error:
        print(json.dumps({"status": "blocked", "error": str(error)}, ensure_ascii=False))
        return 2


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())

"""只读检查显式项目契约；无法可靠判断的内容单独报告。"""

import argparse
import fnmatch
import hashlib
import json
import re
import sys
from pathlib import Path

from contract_schema import validate
from static_assets import png_dimensions, check_metadata, check_translations, check_modules, gdscript_references
from pixel_checks import check_pixels
from palette_audit import audit_profiles, validate_palette_policy

IGNORED = {".git", ".godot", "__pycache__"}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def linked(path):
    return path.is_symlink() or bool(getattr(path.lstat(), "st_file_attributes", 0) & 0x400)


def safe_file(root, relative):
    if not isinstance(relative, str) or not relative or "\\" in relative:
        raise ValueError("路径必须是非空、正斜杠分隔的项目相对路径")
    parts = relative.split("/")
    if any(p in ("", ".", "..") or ":" in p for p in parts):
        raise ValueError("路径越界或包含无效段")
    current = root
    for part in parts:
        current = current / part
        if current.exists() or current.is_symlink():
            if linked(current):
                raise ValueError("不跟随符号链接或 junction")
            if part not in [p.name for p in current.parent.iterdir()]:
                raise ValueError("路径大小写不匹配，可能导致跨平台失败")
    if not current.resolve().is_relative_to(root.resolve()):
        raise ValueError("路径越界")
    return current


def files(root, *, discover_resources=False):
    for path in sorted(root.rglob("*")):
        rel = path.relative_to(root)
        if any(p in IGNORED for p in rel.parts):
            continue
        # 项目内安装的代理工具不是游戏源码；显式资产和资源引用仍经 safe_file 检查。
        if discover_resources and any(p in {".agents", ".codex"} for p in rel.parts):
            continue
        if any(linked(p) for p in [path, *path.parents] if p != root and p.is_relative_to(root)):
            raise ValueError(f"工程包含链接，需明确审查：{rel.as_posix()}")
        if path.is_file():
            yield path


def snapshot(root):
    return {p.relative_to(root).as_posix(): digest(p) for p in files(root)}


def settings(root):
    section, result = "", {}
    for line in (root / "project.godot").read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if line.startswith("[") and line.endswith("]"):
            section = line[1:-1]
        elif section and "=" in line and not line.startswith(";"):
            key, value = line.split("=", 1)
            result[section + "/" + key.strip()] = value.strip()
    return result


def validate_contract(c):
    validate(c)
    paths = [a["path"] for a in c.get("assets", [])]
    if len(paths) != len(set(paths)):
        raise ValueError("资产路径重复")
    names = [profile["name"] for profile in c.get("pixel_profiles", [])]
    if len(names) != len(set(names)):
        raise ValueError("像素策略名称重复")
    for profile in c.get("pixel_profiles", []):
        validate_palette_policy(profile)
    for asset in c.get("assets", []):
        if "pixel_profile" in asset and asset["pixel_profile"] not in names:
            raise ValueError("资产引用了未知像素策略：" + asset["pixel_profile"])


def check(root, contract_path, engine_version=None, coverage=None):
    findings = []
    contract = {}
    coverage = coverage if coverage is not None else []

    def cover(rule, target, status, evidence):
        coverage.append(dict(rule=rule, target=target, applicability="declared" if status != "not-applicable" else "not-declared", status=status, evidence=evidence, tool="gdev-static/0.3"))

    def add(level, rule, target, message):
        if level == "error":
            for e in contract.get("exceptions", []):
                if e["rule"] == rule and e["target"] == target:
                    level, message = "exception", message + "；" + e["reason"] + "；证据：" + e["evidence"]
        findings.append(dict(level=level, rule=rule, target=target, message=message, applicability="declared-or-discovered", evidence=message, tool="gdev-static/0.3"))
        cover(rule, target, {"error": "failed", "review": "not-run", "exception": "exception", "warning": "needs-review"}.get(level, "checked"), message)

    if not (root / "project.godot").is_file():
        add("error", "project-missing", "project.godot", "不是 Godot 工程根")
        return findings
    if not contract_path.is_file():
        add("review", "contract-missing", str(contract_path), "缺少契约，只检查有限静态引用；不推测项目参数")
    else:
        contract = json.loads(contract_path.read_text(encoding="utf-8-sig"))
        validate_contract(contract)
    cover("contract-schema", str(contract_path), "checked" if contract else "not-run", "schema_version=1；严格字段结构")
    wanted = contract.get("engine_version")
    if wanted:
        if engine_version is None:
            add("review", "engine-version", "engine_version", "只有契约版本记录；请传 --engine-version 提供实际引擎版本")
        elif engine_version != wanted and not engine_version.startswith(wanted + "."):
            add("error", "engine-version", "engine_version", f"预期 {wanted}，显式实际版本 {engine_version}")
    cover("engine-version", "engine_version", "checked" if wanted and engine_version else "not-run" if wanted else "not-applicable", f"contract={wanted!r}; supplied={engine_version!r}；显式版本声明，不代表引擎执行")
    for rule in ("pixel", "decisions"):
        cover(rule, rule, "metadata-only" if contract.get(rule) else "not-applicable", "只验证设计记录结构；有效设置需 expected_settings 或引擎探针")
    cover("runtime", "runtime", "not-run", "静态工具不执行引擎；资源解码、运行属性、UI与性能由 inspect_project 验证")
    profiles = {profile["name"]: profile for profile in contract.get("pixel_profiles", [])}
    pixel_results = {}
    cover("pixel-profiles", "pixel_profiles", "metadata-only" if profiles else "not-applicable", "命名策略仅对显式引用资产生效；色板比较文件原始编码 RGB，不执行色彩管理，不证明视觉一致")
    actual = settings(root)
    if "application/run/main_scene" in actual:
        try:
            main_scene = json.loads(actual["application/run/main_scene"])
            if isinstance(main_scene, str) and main_scene.startswith("res://"):
                if not safe_file(root, main_scene[6:]).is_file():
                    add("error", "main-scene-missing", "project.godot", main_scene)
            else:
                add("review", "main-scene-resolution", "project.godot", "入口需要引擎解析")
        except ValueError as e:
            add("review", "main-scene-resolution", "project.godot", str(e))
    if (root / "override.cfg").exists() or "application/config/project_settings_override" in actual:
        add("review", "settings-override", "project.godot", "存在运行时设置覆盖；静态比较不代表最终有效值")
    for key, value in contract.get("expected_settings", {}).items():
        if any(k.startswith(key + ".") for k in actual):
            add("review", "feature-override", key, "存在平台/feature 覆盖，需在目标环境验证")
        if key not in actual:
            add("review", "setting-implicit", key, "未显式配置，需核对该引擎版本默认值")
            continue
        try:
            got = json.loads(actual[key])
        except (ValueError, TypeError):
            add("review", "setting-syntax", key, "非 JSON 标量语法，交由引擎确认")
            continue
        if type(got) is not type(value) or got != value:
            add("error", "setting-value", key, f"预期 {value!r}，实际 {got!r}")
        else:
            cover("setting-value", key, "checked", f"project.godot 显式值 {got!r}；有效运行值仍需引擎确认")
    for asset in contract.get("assets", []):
        rel = asset["path"]
        profile = profiles.get(asset.get("pixel_profile"))
        if profile is None:
            cover("pixel-profile", rel, "not-applicable", "未声明 pixel_profile，不推测色板、预算或 alpha 策略")
        try:
            path = safe_file(root, rel)
        except ValueError as e:
            add("error", "asset-path", rel, str(e))
            continue
        if not path.is_file():
            add("error", "asset-missing", rel, "交付文件不存在")
            continue
        cover("asset-path", rel, "checked", "文件存在、大小写匹配、路径在工程内且不经过链接")
        if "sha256" in asset and digest(path) != asset["sha256"]:
            add("error", "asset-hash", rel, "文件与锁定交付内容不同")
        elif "sha256" in asset:
            cover("asset-hash", rel, "checked", asset["sha256"])
        dimensions = None
        pixel_image = None
        if path.suffix.lower() == ".png":
            try:
                if profile is not None:
                    pixel_image = png_dimensions(path, decoded=True)
                    dimensions = (pixel_image["width"], pixel_image["height"])
                else:
                    dimensions = png_dimensions(path)
                cover("asset-png", rel, "checked", "完整块序列、CRC、受限解压和扫描行结构；像素策略需 pixel_profile，引擎导入另行验证")
            except ValueError as e:
                add("error", "asset-png", rel, str(e))
        elif any(k in asset for k in ("size", "frame_size", "frames")):
            add("review", "asset-format", rel, "尺寸静态检查仅支持 PNG；需真实导入验证")
        if profile is not None:
            if path.suffix.lower() != ".png":
                add("review", "pixel-format", rel, "像素策略静态检查仅支持 PNG；此格式未解码")
            elif pixel_image is not None:
                result = check_pixels(pixel_image, profile, rel, add, cover)
                if result is not None:
                    pixel_results[rel] = result
            else:
                cover("pixel-profile", rel, "not-run", "PNG 结构验证失败，未执行像素策略")
        if dimensions:
            width, height = dimensions
            if "size" in asset and [width, height] != asset["size"]:
                add("error", "asset-size", rel, f"实际尺寸 {width}x{height} 与契约不一致")
            elif "size" in asset:
                cover("asset-size", rel, "checked", f"IHDR={width}x{height}")
            if "frame_size" in asset:
                fw, fh = asset["frame_size"]
                if width % fw or height % fh:
                    add("error", "asset-grid", rel, "无间距规则图集不能被帧尺寸整除")
                else:
                    cover("asset-grid", rel, "checked", f"IHDR={width}x{height}; frame={fw}x{fh}")
        check_metadata(root, asset, dimensions, safe_file, add, cover)
    audit_profiles(profiles, contract.get("assets", []), pixel_results, add, cover)
    check_translations(root, contract.get("translations"), safe_file, add, cover)
    modules = check_modules(root, contract.get("dependencies"), safe_file, add, cover)
    cover("asset-license", "assets", "not-run", "source/license 是声明，授权证据需人工复核")
    cover("static-references", "project", "checked", "仅扫描文本 ext_resource 和字面量 load/preload；自动发现排除 .agents/.codex 工具目录，显式路径仍检查；动态/UID/二进制不在静态覆盖内")
    for rule in ("expected_settings", "assets"):
        cover(rule, rule, "checked" if contract.get(rule) else "not-applicable", "仅验证显式契约；不会推测默认值")
    for path in files(root, discover_resources=True):
        rel = path.relative_to(root).as_posix()
        if path.suffix in {".scn", ".res", ".cs"}:
            add("review", "unsupported-source", rel, "需要对应引擎/编译器验证")
            continue
        if path.suffix not in {".tscn", ".tres", ".gd"}:
            continue
        content = path.read_text(encoding="utf-8-sig")
        refs = []
        if path.suffix == ".gd":
            refs, reviews = gdscript_references(content)
            for rule in sorted(reviews):
                message = {"uid-reference": "GDScript UID 引用需引擎解析", "dynamic-reference": "动态路径或非单字面参数需运行验证", "script-lexical": "字符串语法无法可靠静态解析，需引擎验证"}[rule]
                add("review", rule, rel, message)
        else:
            for line in content.splitlines():
                if line.lstrip().startswith("[ext_resource"):
                    refs.extend(re.findall(r'\bpath="(res://[^"]+)"', line))
                    if "uid=" in line and not re.search(r'\bpath="res://', line):
                        add("review", "uid-reference", rel, "UID-only 引用需引擎解析")
        for ref in refs:
            source_module = next((m for m in modules if rel.startswith(m["path"] + "/")), None)
            target_module = next((m for m in modules if ref[6:].startswith(m["path"] + "/")), None)
            if source_module and target_module and source_module != target_module and target_module["name"] not in source_module["allow"]:
                add("error", "module-dependency", rel, f"{source_module['name']} 不允许依赖 {target_module['name']}：{ref}")
            try:
                target = safe_file(root, ref[6:])
                if not target.is_file():
                    add("review" if path.suffix == ".gd" else "error", "reference-missing", rel, ref)
            except ValueError as e:
                add("review" if path.suffix == ".gd" else "error", "reference-path", rel, f"{ref}：{e}")
    return findings


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("check", "snapshot", "scope"):
        p = sub.add_parser(name)
        p.add_argument("--project", required=True, type=Path)
        if name == "check":
            p.add_argument("--contract", type=Path)
            p.add_argument("--engine-version", help="实际引擎 --version 输出；只比较版本，不运行引擎")
        elif name == "snapshot":
            p.add_argument("--output", required=True, type=Path)
        else:
            p.add_argument("--baseline", required=True, type=Path)
            p.add_argument("--allow", action="append", default=[])
    args = parser.parse_args()
    try:
        root = args.project.resolve(strict=True)
        if args.command == "snapshot":
            if args.output.resolve().is_relative_to(root):
                raise ValueError("快照必须放在工程外")
            data = {"schema_version": 1, "root": str(root), "files": snapshot(root)}
            args.output.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
            print(json.dumps({"status": "captured", "files": len(data["files"])}))
            return 0
        if args.command == "scope":
            before = json.loads(args.baseline.read_text(encoding="utf-8"))
            if before.get("schema_version") != 1 or before.get("root") != str(root):
                raise ValueError("快照版本或项目根不匹配")
            after = snapshot(root)
            changed = sorted(k for k in before["files"].keys() | after.keys() if before["files"].get(k) != after.get(k))
            denied = [k for k in changed if not any(fnmatch.fnmatchcase(k, a) for a in args.allow)]
            print(json.dumps({"status": "fail" if denied else "pass", "changed": changed, "out_of_scope": denied}, ensure_ascii=False, indent=2))
            return int(bool(denied))
        coverage = []
        findings = check(root, args.contract or root / "game-dev-contract.json", args.engine_version, coverage)
        code = 1 if any(f["level"] == "error" for f in findings) else 2 if any(f["level"] == "review" for f in findings) else 0
        print(json.dumps({"status": {0: "pass", 1: "fail", 2: "incomplete"}[code], "scope": "explicit-contract-and-limited-static-references", "findings": findings, "coverage": coverage, "evidence": {"tool": "gdev-static/0.3", "python": sys.version.split()[0], "engine_version_supplied": args.engine_version}, "manual": ["引擎解析/运行", "视觉、运动与交互复核", "来源授权证据", "按风险选择目标设备与导出"]}, ensure_ascii=False, indent=2))
        return code
    except (OSError, ValueError, TypeError, KeyError) as e:
        print(json.dumps({"status": "incomplete", "error": str(e), "findings": [], "coverage": [{"rule": "check-input", "target": "project-or-contract", "applicability": "required", "status": "blocked", "evidence": str(e), "tool": "gdev-static/0.3"}], "evidence": {"tool": "gdev-static/0.3", "python": sys.version.split()[0]}, "manual": ["修正输入后重新检查；当前未完成验证"]}, ensure_ascii=False))
        return 2


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())

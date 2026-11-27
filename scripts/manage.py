"""仅管理 gdev 合集；默认预览，显式 --apply 才修改安装目录。"""

import argparse
import hashlib
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
NAMES = tuple("gdev-" + s for s in ("task", "godot", "assets", "pixel", "ui", "verify"))
OWNER = "game-dev-skills"
MANIFEST = ".gdev-install.json"
VERSION = "1.0.0"


def reject_links(path):
    for p in (path, *path.parents):
        if p.is_symlink() or (p.exists() and getattr(p.lstat(), "st_file_attributes", 0) & 0x400):
            raise ValueError(f"拒绝链接或 junction：{p}")


def hashes(directory):
    reject_links(directory)
    result = {}
    for p in sorted(directory.rglob("*")):
        reject_links(p)
        if "__pycache__" in p.relative_to(directory).parts or p.suffix == ".pyc":
            continue
        if p.is_file():
            result[p.relative_to(directory).as_posix()] = hashlib.sha256(p.read_bytes()).hexdigest()
    return result


def load_manifest(root):
    p = root / MANIFEST
    reject_links(p)
    if not p.exists():
        return None
    data = json.loads(p.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("owner") != OWNER or data.get("schema_version") != 1 or not isinstance(data.get("skills"), dict) or set(data["skills"]) != set(NAMES):
        raise ValueError("安装清单无效或不属于本合集")
    for name, expected in data["skills"].items():
        if not isinstance(expected, dict) or not expected or any(not isinstance(k, str) or any(s in ("", ".", "..") or ":" in s for s in k.split("/")) or "\\" in k for k in expected):
            raise ValueError("安装清单含无效路径")
        if not (root / name).is_dir() or hashes(root / name) != expected:
            raise ValueError(f"已安装文件被修改、缺失或新增：{name}；请先备份并人工核对，不会覆盖")
    return data


def plan(action, root, source):
    reject_links(root)
    root = root.resolve()
    installed = load_manifest(root)
    if action == "install" and installed:
        raise ValueError("本合集已安装，请使用 update")
    if action in ("update", "uninstall") and not installed:
        raise ValueError("没有本合集的有效管理清单")
    if not installed:
        for name in NAMES:
            p = root / name
            if p.exists() or p.is_symlink():
                raise ValueError(f"同名目录冲突，拒绝接管：{p}")
    if action != "uninstall":
        for name in NAMES:
            p = source / name
            if not (p / "SKILL.md").is_file():
                raise ValueError(f"缺少技能源码：{name}")
            hashes(p)
    # 用户级双目录共存时阻止安装第二份同名技能。
    defaults = [Path.home() / ".agents/skills", Path(os.environ.get("CODEX_HOME", str(Path.home() / ".codex"))) / "skills"]
    if root in [p.resolve() for p in defaults] and action != "uninstall":
        for other in defaults:
            if other.resolve() != root:
                collisions = [n for n in NAMES if (other / n).exists()]
                if collisions:
                    raise ValueError(f"另一用户级目录已有同名技能：{other} {collisions}")
    entries = [{"name": n, "target": str(root / n), "files": len(hashes(source / n)) if action != "uninstall" else len(installed["skills"][n])} for n in NAMES]
    return {"owner": OWNER, "version": VERSION, "action": action, "root": str(root), "skills": entries, "manifest": str(root / MANIFEST), "mode": "preview"}


def apply(action, root, source):
    root.mkdir(parents=True, exist_ok=True)
    lock = root / ".gdev-install.lock"
    lock.mkdir()
    stage = None
    cleanup = True
    moved, added = [], []
    old_manifest = (root / MANIFEST).read_bytes() if (root / MANIFEST).exists() else None
    try:
        plan(action, root, source)
        stage = Path(tempfile.mkdtemp(prefix=".gdev-stage-", dir=root))
        new_data = {"schema_version": 1, "owner": OWNER, "version": VERSION, "skills": {}}
        if action != "uninstall":
            for name in NAMES:
                target = stage / "new" / name
                shutil.copytree(source / name, target, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
                new_data["skills"][name] = hashes(target)
        cleanup = False
        for name in NAMES:
            target = root / name
            if target.exists():
                backup = stage / "old" / name
                backup.parent.mkdir(parents=True, exist_ok=True)
                target.rename(backup)
                moved.append(name)
            if action != "uninstall":
                (stage / "new" / name).rename(target)
                added.append(name)
        if action == "uninstall":
            (root / MANIFEST).unlink()
        else:
            temp_manifest = stage / "manifest.json"
            temp_manifest.write_text(json.dumps(new_data, ensure_ascii=False, indent=2), encoding="utf-8")
            os.replace(temp_manifest, root / MANIFEST)
        cleanup = True
    except BaseException:
        for name in reversed(added):
            reject_links(root / name)
            shutil.rmtree(root / name)
        for name in reversed(moved):
            (stage / "old" / name).rename(root / name)
        if old_manifest is not None:
            (root / MANIFEST).write_bytes(old_manifest)
        elif (root / MANIFEST).exists():
            (root / MANIFEST).unlink()
        cleanup = True
        raise
    finally:
        if stage is not None and cleanup:
            reject_links(stage)
            if stage.parent != root or not stage.name.startswith(".gdev-stage-"):
                raise ValueError("临时目录边界错误，保留现场")
            shutil.rmtree(stage)
        if cleanup:
            lock.rmdir()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=["install", "update", "uninstall"])
    p.add_argument("--root", type=Path, default=Path.home() / ".agents/skills")
    p.add_argument("--apply", action="store_true")
    args = p.parse_args()
    root = args.root.absolute()
    try:
        reject_links(root)
        root = root.resolve()
        result = plan(args.action, root, REPO / "skills")
        if args.apply:
            apply(args.action, root, REPO / "skills")
            result["mode"] = "applied"
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except (OSError, ValueError, TypeError, KeyError) as e:
        print(json.dumps({"status": "blocked", "error": str(e)}, ensure_ascii=False))
        return 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())

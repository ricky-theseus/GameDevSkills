"""按仓库锁定的官方校验和准备独立工具链，不写入用户引擎或模板目录。"""

import argparse
import hashlib
import json
import os
import shutil
import sys
import urllib.request
import zipfile
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]


def reject_links(path):
    for candidate in (path.absolute(), *path.absolute().parents):
        if candidate.is_symlink() or (candidate.exists() and getattr(candidate.lstat(), "st_file_attributes", 0) & 0x400):
            raise ValueError(f"拒绝链接或 junction：{candidate}")


def digest(path, algorithm="sha512"):
    h = hashlib.new(algorithm)
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def obtain(asset, cache, archive_cache=None):
    reject_links(cache)
    cache.mkdir(parents=True, exist_ok=True)
    target = cache / asset["name"]
    candidate = archive_cache / asset["name"] if archive_cache else target
    reject_links(candidate)
    reject_links(target)
    if candidate.is_file():
        if digest(candidate) != asset["sha512"]:
            raise ValueError(f"归档校验和不符：{candidate}")
        return candidate
    if not target.exists():
        partial = target.with_suffix(target.suffix + ".part")
        reject_links(partial)
        try:
            with urllib.request.urlopen(asset["url"], timeout=60) as response, partial.open("wb") as stream:
                shutil.copyfileobj(response, stream, 1024 * 1024)
            if digest(partial) != asset["sha512"]:
                raise ValueError(f"下载校验和不符：{asset['name']}")
            partial.replace(target)
        finally:
            partial.unlink(missing_ok=True)
    if digest(target) != asset["sha512"]:
        raise ValueError(f"缓存校验和不符：{target}")
    return target


def extract_selected(archive, destination, names):
    reject_links(destination)
    destination.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive) as zf:
        for name in names:
            member = zf.getinfo(name)
            parts = PurePosixPath(name).parts
            if ".." in parts or name.startswith("/") or "\\" in name or ":" in name or (member.external_attr >> 16) & 0o170000 == 0o120000:
                raise ValueError(f"不安全归档路径：{name}")
            target = destination / parts[-1]
            reject_links(target)
            with zf.open(member) as stream, target.open("wb") as output:
                shutil.copyfileobj(stream, output)
            target.chmod(target.stat().st_mode | 0o111)
    return [destination / PurePosixPath(name).name for name in names]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", required=True, choices=["4.4.1", "4.5.1"])
    parser.add_argument("--platform", choices=["windows", "linux"], default="windows" if os.name == "nt" else "linux")
    parser.add_argument("--cache", type=Path, default=ROOT / ".work/toolchain")
    parser.add_argument("--archive-cache", type=Path)
    parser.add_argument("--templates", action="store_true")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    try:
        lock = json.loads((ROOT / "toolchain-lock.json").read_text(encoding="utf-8"))
        release = lock["releases"][args.version]
        reject_links(args.cache)
        cache = args.cache.resolve()
        asset = release[args.platform]
        archive = obtain(asset, cache / "archives", args.archive_cache)
        engine_files = extract_selected(archive, cache / args.version / args.platform / "engine", asset["members"])
        result = {"version": args.version, "platform": args.platform, "godot": str(engine_files[-1]), "archives": [{"name": asset["name"], "sha512": asset["sha512"]}], "template": None}
        if args.templates:
            asset = release["templates"]
            archive = obtain(asset, cache / "archives", args.archive_cache)
            member = "templates/" + ("windows_debug_x86_64.exe" if args.platform == "windows" else "linux_debug.x86_64")
            template = extract_selected(archive, cache / args.version / args.platform / "templates", [member])[0]
            result["template"] = str(template)
            result["archives"].append({"name": asset["name"], "sha512": asset["sha512"]})
        result["sha256"] = {str(p): digest(p, "sha256") for p in engine_files}
        if result["template"]:
            result["sha256"][result["template"]] = digest(Path(result["template"]), "sha256")
        text = json.dumps(result, ensure_ascii=False, indent=2)
        output = args.output or cache / f"{args.version}-{args.platform}.json"
        reject_links(output)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(text + "\n", encoding="utf-8")
        print(text)
        return 0
    except (OSError, ValueError, KeyError, zipfile.BadZipFile) as error:
        print(json.dumps({"status": "blocked", "reason": str(error)}, ensure_ascii=False))
        return 2


if __name__ == "__main__":
    sys.exit(main())

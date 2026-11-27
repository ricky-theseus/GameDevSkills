"""检查公开快照及发布身份，另存脱敏证据；不重写历史或修改原始记录。"""

import argparse
import hashlib
import json
import re
import struct
import subprocess
import sys
from pathlib import Path, PurePosixPath
import zipfile


ROOT = Path(__file__).resolve().parents[1]
MAX_FILE = 8 * 1024 * 1024
PUBLIC_SUFFIXES = {".json", ".log", ".txt", ".md", ".png"}
PATTERNS = {
    "absolute-path": re.compile(r"(?<![\w])[A-Za-z]:(?:\\+|/)[^\s\"'<>|]+"),
    "home-path": re.compile(r"(?<![\w:])/(?:home|Users|mnt|tmp|private/var|var/folders)/[^\s\"'<>]+"),
    "session-id": re.compile(r"\b[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}\b", re.I),
    "email": re.compile(r"(?<![\w.])[A-Za-z0-9_.+%-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"),
    "secret": re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{30,}|sk-(?:proj-|ant-)?[A-Za-z0-9_-]{20,}|AIza[A-Za-z0-9_-]{30,}|AKIA[A-Z0-9]{16}|LTAI[A-Za-z0-9]{16,}|eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,})\b|-----BEGIN (?:RSA |EC |OPENSSH |ENCRYPTED )?PRIVATE KEY-----"),
    "secret-assignment": re.compile(r"(?i)(?:api[_-]?key|app[_-]?secret|client[_-]?secret|access[_-]?token|refresh[_-]?token|password)[\"']?\s*[:=]\s*[\"'][^\"'\s]{12,}[\"']|\bBearer\s+(?![<$\[{])[A-Za-z0-9._+/=-]{20,}"),
    "platform-id": re.compile(r"\b(?:cli_[a-f0-9]{16}|ou_[a-f0-9]{32})\b"),
}


def allowed_email(value):
    return value.endswith("@users.noreply.github.com") or value == "noreply@github.com" or value.endswith(".enabled")


def inspect_text(text, path):
    """仅输出规则及位置，避免在 CI 诊断中再次打印疑似秘密。"""
    findings = []
    for rule, pattern in PATTERNS.items():
        for match in pattern.finditer(text):
            if rule == "email" and allowed_email(match.group()):
                continue
            findings.append(dict(rule=rule, path=path, line=text.count("\n", 0, match.start()) + 1))
    return findings


def inspect_bytes(data, path):
    if len(data) > MAX_FILE:
        return [dict(rule="file-limit", path=path, line=0)]
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        pos = 8
        while pos + 12 <= len(data):
            size = struct.unpack(">I", data[pos:pos + 4])[0]
            kind = data[pos + 4:pos + 8]
            if kind in (b"tEXt", b"zTXt", b"iTXt", b"eXIf"):
                return [dict(rule="image-metadata", path=path, line=0)]
            pos += size + 12
        return []
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        return inspect_text(data.decode("utf-16"), path)
    if b"\0" in data:
        return [dict(rule="unreviewed-binary", path=path, line=0)]
    return inspect_text(data.decode("utf-8-sig", errors="replace"), path)


def sanitize_text(text, mappings=None):
    """公开副本替换路径及身份；真正凭据保留为阻断项，不伪装为已安全发布。"""
    roots = {str(ROOT): "<PROJECT_ROOT>", str(Path.home()): "<USER_HOME>"}
    roots.update(mappings or {})

    def anonymous(label, value):
        return "<" + label + "_" + hashlib.sha256(value.encode()).hexdigest()[:12] + ">"

    def redact(value):
        for original, replacement in sorted(roots.items(), key=lambda item: -len(item[0])):
            forward = original.replace("\\", "/").rstrip("/")
            for variant in (forward.replace("/", "\\\\"), forward.replace("/", "\\"), forward):
                value = re.sub(re.escape(variant), lambda _: replacement, value, flags=re.I)
        for rule in ("absolute-path", "home-path"):
            value = PATTERNS[rule].sub(lambda m: anonymous("LOCAL_PATH", m.group()), value)
        value = PATTERNS["session-id"].sub(lambda m: anonymous("SESSION", m.group()), value)
        value = PATTERNS["email"].sub(lambda m: m.group() if allowed_email(m.group()) else anonymous("EMAIL", m.group()), value)
        return re.sub(r"\b(plugins|mcp_servers)\.[A-Za-z0-9_@.\-]+\.enabled",
                      lambda m: m[1] + "." + anonymous("INTEGRATION", m.group()) + ".enabled", value)

    def walk(value):
        if isinstance(value, str):
            return redact(value)
        if isinstance(value, list):
            return [walk(item) for item in value]
        if isinstance(value, dict):
            return {redact(key): walk(item) for key, item in value.items()}
        return value

    try:
        value = json.loads(text)
    except ValueError:
        return redact(text)
    return json.dumps(walk(value), ensure_ascii=False, indent=2) + "\n"


def git(root, *args):
    return subprocess.check_output(["git", *args], cwd=root, stderr=subprocess.PIPE)


def summary(findings, count):
    return dict(status="fail" if findings else "pass", files_checked=count, findings=findings,
                scope="selected-public-files-not-git-history", limitations=["规则扫描不能证明所有形式的秘密均不存在；图片观感需人工复核"])


def check_repository(root, ref=None, identity=False):
    root = root.resolve()
    findings, count = [], 0
    if ref:
        entries = [row.split(b"\t", 1) for row in git(root, "ls-tree", "-rz", ref).split(b"\0") if row]
        oids = [meta.split()[-1].decode() for meta, _ in entries]
        process = subprocess.run(["git", "cat-file", "--batch"], cwd=root,
                                 input=("\n".join(oids) + "\n").encode(), capture_output=True, check=True)
        cursor = 0
        for meta, encoded in entries:
            end = process.stdout.index(b"\n", cursor)
            size = int(process.stdout[cursor:end].split()[-1])
            data = process.stdout[end + 1:end + 1 + size]
            cursor = end + size + 2
            path = encoded.decode("utf-8")
            if meta.startswith(b"120000") or b" commit " in meta:
                findings.append(dict(rule="linked-input", path=path, line=0))
            else:
                findings.extend(inspect_bytes(data, path))
            count += 1
    else:
        paths = git(root, "ls-files", "-cz", "--others", "--exclude-standard").split(b"\0")
        for encoded in paths:
            if not encoded:
                continue
            path = encoded.decode("utf-8")
            file = root / path
            if file.is_symlink() or (file.exists() and getattr(file.lstat(), "st_file_attributes", 0) & 0x400):
                findings.append(dict(rule="linked-input", path=path, line=0))
            elif file.is_file():
                findings.extend(inspect_bytes(file.read_bytes(), path))
                count += 1
    if identity:
        selected = ref or "HEAD"
        metadata = git(root, "show", "-s", "--format=%an%n%ae%n%cn%n%ce%n%B", selected + "^{commit}")
        findings.extend(inspect_text(metadata.decode("utf-8"), "git/commit-identity"))
        if git(root, "cat-file", "-t", selected).strip() == b"tag":
            findings.extend(inspect_text(git(root, "cat-file", "tag", selected).decode("utf-8"), "git/tag-identity"))
    return summary(findings, count)


def check_archive(path):
    findings, count, total = [], 0, 0
    with zipfile.ZipFile(path) as archive:
        for item in archive.infolist():
            if item.is_dir():
                continue
            name = PurePosixPath(item.filename)
            if name.is_absolute() or ".." in name.parts or "\\" in item.filename or ":" in item.filename:
                findings.append(dict(rule="archive-path", path="archive/member", line=0))
                continue
            total += item.file_size
            if item.file_size > MAX_FILE or total > 64 * 1024 * 1024:
                findings.append(dict(rule="archive-limit", path=item.filename, line=0))
                continue
            findings.extend(inspect_bytes(archive.read(item), item.filename))
            count += 1
    return summary(findings, count)


def export_evidence(inputs, output):
    """只复制文字及 PNG 证据，全部通过后才创建新输出目录；原始记录不改动。"""
    inputs = [path.resolve() for path in inputs]
    output = output.resolve()
    if output.exists() or any(output.is_relative_to(path) for path in inputs):
        raise ValueError("公开证据必须使用输入目录以外的新输出目录")
    if len({path.name for path in inputs}) != len(inputs):
        raise ValueError("输入目录名称重复")
    files, findings, originals, excluded = {}, [], {}, 0
    for source in inputs:
        if not source.is_dir():
            raise ValueError("证据输入目录不存在")
        for path in sorted(source.rglob("*")):
            name = source.name + "/" + path.relative_to(source).as_posix()
            if path.is_symlink() or getattr(path.lstat(), "st_file_attributes", 0) & 0x400:
                findings.append(dict(rule="linked-input", path=name, line=0))
                continue
            if not path.is_file():
                continue
            if path.suffix not in PUBLIC_SUFFIXES:
                excluded += 1
                continue
            if path.stat().st_size > MAX_FILE:
                findings.append(dict(rule="file-limit", path=name, line=0))
                continue
            data = path.read_bytes()
            originals[name] = hashlib.sha256(data).hexdigest()
            if path.suffix != ".png":
                encoding = "utf-16" if data.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig"
                data = sanitize_text(data.decode(encoding, errors="replace")).encode("utf-8")
            findings.extend(inspect_bytes(data, name))
            files[name] = data
    report = summary(findings, len(files))
    if findings:
        return report
    output.mkdir(parents=True)
    for name, data in files.items():
        destination = output / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(data)
    manifest = dict(redacted_copy=True, source_sha256=originals, excluded_binary_or_source_files=excluded,
                    note="原始证据留在本机；路径、身份及集成配置已脱敏，原始哈希不等于公开副本哈希。")
    (output / "publication.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    check = sub.add_parser("check")
    check.add_argument("--root", type=Path, default=ROOT)
    check.add_argument("--ref")
    check.add_argument("--identity", action="store_true")
    archive = sub.add_parser("archive")
    archive.add_argument("path", type=Path)
    export = sub.add_parser("export-evidence")
    export.add_argument("--input", type=Path, action="append", required=True)
    export.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.command == "check":
            report = check_repository(args.root, args.ref, args.identity)
        elif args.command == "archive":
            report = check_archive(args.path)
        else:
            report = export_evidence(args.input, args.output)
    except (OSError, ValueError, subprocess.SubprocessError, zipfile.BadZipFile):
        report = dict(status="blocked", error="无法完成读取；未输出可能含私人信息的原始异常", findings=[])
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return {"pass": 0, "fail": 1, "blocked": 2}[report["status"]]


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())

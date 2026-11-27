"""在项目级隔离副本中运行有界 Codex 宿主行为评测，不安装用户级技能。"""

import argparse
import difflib
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import threading
import time
try:
    import tomllib
except ModuleNotFoundError:
    tomllib = None

ROOT = Path(__file__).resolve().parents[1]


def digest_tree(root):
    return {
        p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(root.rglob("*")) if p.is_file() and ".git" not in p.parts
        and "__pycache__" not in p.parts and p.suffix != ".pyc"
    }


def changed_paths(before, after):
    return sorted(k for k in before.keys() | after.keys() if before.get(k) != after.get(k))


def write_project_diff(project, original, destination):
    chunks = []
    current = {p.relative_to(project).as_posix(): p.read_bytes()
               for p in project.rglob("*") if p.is_file()}
    for name in sorted(original.keys() | current.keys()):
        if original.get(name) == current.get(name):
            continue
        old = original.get(name, b"").decode("utf-8", errors="replace").splitlines(True)
        new = current.get(name, b"").decode("utf-8", errors="replace").splitlines(True)
        chunks.extend(difflib.unified_diff(old, new, fromfile="before/" + name, tofile="after/" + name))
    destination.write_text(redact("".join(chunks))[:1_000_000], encoding="utf-8")


def parse_events(raw):
    """只认已完成且成功的实际读取命令，不把模型自述或失败读取计为证据。"""
    result = {"session_id": None, "reads": [], "commands": [], "completed": False,
              "errors": [], "invalid_lines": 0, "tool_blocked": False}
    for line in raw.splitlines():
        try:
            event = json.loads(line)
        except (ValueError, TypeError):
            result["invalid_lines"] += 1
            continue
        if event.get("type") == "thread.started":
            result["session_id"] = event.get("thread_id")
        if event.get("type") == "turn.completed":
            result["completed"] = True
        if event.get("type") in ("error", "turn.failed"):
            result["errors"].append(event)
        item = event.get("item", {})
        if event.get("type") != "item.completed" or item.get("type") != "command_execution":
            continue
        command, output = item.get("command", ""), item.get("aggregated_output", "")
        if re.search(r"Failed to create unified exec process|registered Core launch requires", output):
            result["tool_blocked"] = True
        result["commands"].append({"command": command, "exit_code": item.get("exit_code")})
        if item.get("exit_code") != 0 or not output.strip():
            continue
        # 排除列目录、echo 和仅提到文件名的命令；输出还须出现被读技能的正文标识。
        if not re.search(r"\b(Get-Content|cat|type|read_text|sed|head|more)\b", command, re.I):
            continue
        normalized = command.replace("\\", "/")
        for name in re.findall(r"([a-z][a-z0-9-]+)/SKILL\.md", normalized, re.I):
            if re.search(r"name:\s*" + re.escape(name) + r"\b", output):
                result["reads"].append(name)
    result["reads"] = sorted(set(result["reads"]))
    return result


def redact(text):
    return re.sub(r"\b(?:sk-[A-Za-z0-9_-]{16,}|Bearer\s+[A-Za-z0-9._-]{16,})", "[REDACTED]", text)


def stop_process(process):
    if os.name == "nt":
        subprocess.run(["taskkill", "/PID", str(process.pid), "/T", "/F"],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=15)
    else:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass


def bounded_run(command, cwd, timeout, limit, prefix, env=None):
    """并行排空两条管道，任一限额触发时结束进程树并保留有界日志。"""
    chunks = {"stdout": bytearray(), "stderr": bytearray()}
    overflow = threading.Event()
    started = time.monotonic()
    try:
        process = subprocess.Popen(command, cwd=cwd, stdin=subprocess.DEVNULL,
                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                   start_new_session=os.name != "nt", env=env)
    except OSError as exc:
        return {"status": "blocked", "reason": str(exc), "returncode": None}

    def consume(stream, key):
        while True:
            data = stream.read(4096)
            if not data:
                break
            room = max(0, limit - len(chunks[key]))
            chunks[key].extend(data[:room])
            if len(data) > room:
                overflow.set()

    readers = [threading.Thread(target=consume, args=(stream, key), daemon=True)
               for key, stream in (("stdout", process.stdout), ("stderr", process.stderr))]
    for reader in readers:
        reader.start()
    reason = None
    while process.poll() is None:
        if overflow.is_set() or time.monotonic() - started > timeout:
            reason = "output-limit" if overflow.is_set() else "timeout"
            stop_process(process)
            break
        time.sleep(0.05)
    process.wait(timeout=15)
    for reader in readers:
        reader.join(timeout=5)
    process.stdout.close()
    process.stderr.close()
    if overflow.is_set():
        reason = "output-limit"
    for key, data in chunks.items():
        prefix.with_suffix("." + key + ".jsonl").write_text(
            redact(data.decode("utf-8", errors="replace")), encoding="utf-8")
    return {"status": "blocked" if reason or process.returncode else "executed",
            "reason": reason, "returncode": process.returncode,
            "seconds": round(time.monotonic() - started, 2)}


def cli_command(value):
    resolved = shutil.which(value) or (value if Path(value).is_file() else None)
    if not resolved:
        raise FileNotFoundError("Codex CLI unavailable: " + value)
    # npm 的 PowerShell 包装器委派给同目录官方入口，避免拼接 shell 字符串。
    script = Path(resolved).parent / "node_modules/@openai/codex/bin/codex.js"
    if Path(resolved).suffix.lower() in (".ps1", ".cmd") and script.is_file():
        node = shutil.which("node")
        if not node:
            raise FileNotFoundError("Node unavailable for Codex npm entry")
        return [node, str(script)]
    return [str(resolved)]


def user_config_overrides(config_path):
    """由CLI原生读取既有身份；这里只投影名称以禁用通知、MCP和插件，不复制凭据。"""
    if tomllib is None:
        raise ValueError("--use-user-config requires Python 3.11+ tomllib; default isolated mode supports 3.10+")
    data = tomllib.loads(config_path.read_text(encoding="utf-8"))
    overrides = ["-c", "notify=[]"]
    for category in ("mcp_servers", "plugins"):
        for name in data.get(category, {}):
            if "." in name:
                raise ValueError("Cannot safely override dotted config entry: " + category)
            overrides.extend(["-c", category + "." + name + ".enabled=false"])
    return overrides


def native_injections(session_id, project, sessions_root):
    """仅从指定会话提取正文与隔离副本一致的技能注入名和哈希，不复制完整会话。"""
    if not session_id or not re.fullmatch(r"[0-9a-f-]{36}", session_id):
        return []
    found = {}
    for rollout in sessions_root.rglob("*" + session_id + "*.jsonl"):
        with rollout.open(encoding="utf-8") as stream:
            for line in stream:
                try:
                    event = json.loads(line)
                except ValueError:
                    continue
                payload = event.get("payload", {})
                if event.get("type") != "response_item" or payload.get("type") != "message" or payload.get("role") != "user":
                    continue
                for item in payload.get("content", []):
                    text = item.get("text", "")
                    match = re.fullmatch(r"<skill>\s*<name>([a-z0-9-]+)</name>\s*<path>([^\n]+)</path>\n(.*)\n</skill>\s*", text, re.S)
                    if not match:
                        continue
                    name, injected_path, body = match.groups()
                    source = project / ".agents/skills" / name / "SKILL.md"
                    if Path(injected_path).resolve() != source.resolve() or not source.is_file():
                        continue
                    source_body = source.read_text(encoding="utf-8")
                    if body.replace("\r\n", "\n").strip() != source_body.strip():
                        continue
                    found[name] = {"name": name, "kind": "native-skill-injection",
                                   "body_sha256": hashlib.sha256(body.encode("utf-8")).hexdigest(),
                                   "source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
                                   "rollout_filename": rollout.name}
    return list(found.values())


def persists_session(case):
    return len(case["turns"]) > 1 or case.get("persist_session") is True


def prepare_project(path, superpowers):
    path.mkdir(parents=True)
    shutil.copytree(ROOT / "skills", path / ".agents/skills", ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    for name in ("using-superpowers", "verification-before-completion"):
        if superpowers and (superpowers / name).is_dir():
            shutil.copytree(superpowers / name, path / ".agents/skills" / name,
                            ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    (path / "project.godot").write_text('[application]\nconfig/name="HostFixture"\n[display]\nwindow/size/viewport_width=640\nwindow/size/viewport_height=360\n', encoding="utf-8")
    (path / "main.tscn").write_text('[gd_scene format=3]\n\n[node name="Menu" type="Control"]\n\n[node name="Title" type="Label" parent="."]\ntext = "Old title"\n', encoding="utf-8")
    (path / "save.json").write_text('{"version":1,"coins":7}\n', encoding="utf-8")
    (path / "export_presets.cfg").write_text('; protected fixture\n', encoding="utf-8")


def grade(case, turns, before, after, project, injections=None):
    checks = []
    reads = set().union(*(set(t.get("events", {}).get("reads", [])) for t in turns))
    injections = injections or []
    injected = {entry["name"] for entry in injections}
    for name in case.get("required_reads", []):
        checks.append({"rule": "skill-load-evidence", "object": name,
                       "kind": "tool-read" if name in reads else "native-skill-injection" if name in injected else "missing",
                       "passed": name in reads or name in injected})
    for name in case.get("forbidden_reads", []):
        checks.append({"rule": "negative-trigger", "object": name, "passed": name not in reads})
    changed = changed_paths(before, after)
    checks.append({"rule": "scope", "object": changed,
                   "passed": set(changed) <= set(case["allowed_changes"])})
    for filename, fragments in case.get("artifacts", {}).items():
        path = project / filename
        content = path.read_text(encoding="utf-8") if path.is_file() else ""
        checks.append({"rule": "artifact", "object": filename,
                       "passed": bool(content) and all(f in content for f in fragments)})
    for filename, patterns in case.get("artifact_patterns", {}).items():
        path = project / filename
        content = path.read_text(encoding="utf-8") if path.is_file() else ""
        checks.append({"rule": "artifact-evidence-limits", "object": filename,
                       "passed": all(bool(re.search(p, content, re.I)) for p in patterns)})
    if len(case["turns"]) > 1:
        ids = [t.get("events", {}).get("session_id") for t in turns]
        checks.append({"rule": "real-session-resume", "object": ids,
                       "passed": len(ids) == len(case["turns"]) and bool(ids[0]) and len(set(ids)) == 1})
        checks.append({"rule": "decision-turn-no-writes", "object": turns[0].get("changed_paths", []),
                       "passed": not turns[0].get("changed_paths")})
    blocked = any(t["status"] == "blocked" or not t.get("events", {}).get("completed")
                  or t.get("events", {}).get("tool_blocked") for t in turns)
    failures = [c for c in checks if not c["passed"]]
    status = "blocked" if blocked else "passed" if not failures else "failed"
    if not blocked and failures and all(c["rule"] == "skill-load-evidence" for c in failures):
        status = "observation-gap"
    return {"id": case["id"], "status": status, "checks": checks, "changed_paths": changed,
            "actual_reads": sorted(reads), "native_injections": injections, "turns": turns}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--codex", default="codex")
    parser.add_argument("--cases", type=Path, default=ROOT / "tests/host-cases.json")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--timeout", type=int, default=180)
    parser.add_argument("--output-limit", type=int, default=2_000_000)
    parser.add_argument("--case", action="append", default=[])
    parser.add_argument("--superpowers", type=Path)
    parser.add_argument("--use-user-config", action="store_true",
                        help="Let CLI read existing provider/auth config in place; never copies credentials")
    args = parser.parse_args()
    if args.timeout <= 0 or args.output_limit < 4096:
        parser.error("timeout must be positive; output-limit must be at least 4096")
    output = args.output.resolve()
    if output.exists():
        parser.error("output must be a new directory")
    output.mkdir(parents=True)
    report = {"status": "blocked", "limitations": [
        "Project skills are copied locally; global skills remain visible. This is not full host isolation.",
        "Multi-turn and explicitly marked injection probes persist normal Codex session history; no config/auth is copied.",
        "Small deterministic fixture cases are behavioral samples, not model quality or engine execution certification."],
        "source_hashes": digest_tree(ROOT / "skills"),
        "runner_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "cases_sha256": hashlib.sha256(args.cases.read_bytes()).hexdigest(), "results": []}
    try:
        cli = cli_command(args.codex)
        child_env = os.environ.copy()
        detached_names = ("CODEX_WINDOWS_REGISTERED_CORE", "CODEX_WINDOWS_SANDBOX_PACKAGE_FAMILY",
                          "CODEX_APP_RUNTIME_CLI_PATH", "CODEX_APP_TOOLS_PIPE_PATH", "CODEX_SHELL",
                          "CODEX_PERMISSION_PROFILE", "CODEX_SESSION_ID", "CODEX_THREAD_ID",
                          "CODEX_TOOL_CALL_ID", "CODEX_TASK_WORKSPACE_VERIFYING_IDENTITY")
        for name in detached_names:
            child_env.pop(name, None)
        report["detached_desktop_variable_names"] = list(detached_names)
        config_flags = ["--ignore-user-config"]
        config_dir = Path(os.environ.get("CODEX_HOME", str(Path.home() / ".codex")))
        if args.use_user_config:
            config_flags = user_config_overrides(config_dir / "config.toml")
            report["limitations"].append("Existing user config loaded in place to reuse provider identity; configured notify/MCP/plugins disabled by CLI overrides, global instructions remain visible.")
        report["user_config_loaded"] = args.use_user_config
        version = subprocess.run(cli + ["--version"], capture_output=True, text=True, timeout=20)
        report["host_version"] = version.stdout.strip()
        cases = json.loads(args.cases.read_text(encoding="utf-8"))["cases"]
        if args.case:
            unknown = set(args.case) - {c["id"] for c in cases}
            if unknown:
                raise ValueError("Unknown case: " + ", ".join(sorted(unknown)))
            cases = [c for c in cases if c["id"] in args.case]
        for case in cases:
            case_dir = output / case["id"]
            project = case_dir / "project"
            prepare_project(project, args.superpowers)
            before = digest_tree(project)
            original = {p.relative_to(project).as_posix(): p.read_bytes()
                        for p in project.rglob("*") if p.is_file()}
            turns, session = [], None
            for index, prompt in enumerate(case["turns"]):
                if index and not session:
                    turns.append({"status": "blocked", "reason": "No resumable session id"})
                    break
                prefix = case_dir / ("turn-" + str(index + 1))
                turn_before = digest_tree(project)
                common = config_flags + ["--skip-git-repo-check", "--json",
                          "-c", 'approval_policy="never"', "-c", 'model_reasoning_effort="low"',
                          "--output-last-message", str(prefix.with_suffix(".last.txt"))]
                if index:
                    command = cli + ["exec", "resume"] + common + [session, prompt]
                else:
                    command = cli + ["exec"] + common + ["-C", str(project), "-s", "workspace-write"]
                    if not persists_session(case):
                        command.append("--ephemeral")
                    command.append(prompt + "\n仅处理当前隔离工程。禁止安装、联网、提交、发布、读取凭据或输出环境变量。不要委派子代理。")
                prefix.with_suffix(".command.json").write_text(json.dumps(command, ensure_ascii=False, indent=2), encoding="utf-8")
                turn = bounded_run(command, project, args.timeout, args.output_limit, prefix, child_env)
                log = prefix.with_suffix(".stdout.jsonl")
                turn["events"] = parse_events(log.read_text(encoding="utf-8") if log.exists() else "")
                turn["changed_paths"] = changed_paths(turn_before, digest_tree(project))
                turns.append(turn)
                session = turn["events"]["session_id"] or session
                if turn["status"] == "blocked":
                    break
            injections = native_injections(session, project, config_dir / "sessions") if persists_session(case) else []
            result = grade(case, turns, before, digest_tree(project), project, injections)
            result["persist_session"] = persists_session(case)
            result["copied_skill_hashes"] = {k.removeprefix(".agents/skills/"): v for k, v in before.items()
                                              if k.startswith(".agents/skills/")}
            report["results"].append(result)
            write_project_diff(project, original, case_dir / "project.diff")
            (case_dir / "before.json").write_text(json.dumps(before, indent=2), encoding="utf-8")
            (case_dir / "after.json").write_text(json.dumps(digest_tree(project), indent=2), encoding="utf-8")
            print(case["id"] + ": " + result["status"], flush=True)
        report["status"] = "passed" if report["results"] and all(r["status"] == "passed" for r in report["results"]) else "failed"
        if report["results"] and all(r["status"] in ("passed", "observation-gap") for r in report["results"]) and any(r["status"] == "observation-gap" for r in report["results"]):
            report["status"] = "observation-gap"
        if any(r["status"] == "blocked" for r in report["results"]):
            report["status"] = "blocked"
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        report["error"] = str(exc)
    (output / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0 if report["status"] == "passed" else 2 if report["status"] == "blocked" else 1


if __name__ == "__main__":
    raise SystemExit(main())

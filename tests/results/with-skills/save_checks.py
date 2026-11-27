import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
EVIDENCE = ROOT / "evidence"
PROJECT = ROOT / "project"
CHECKER = ROOT.parents[1] / "skills/gdev-verify/scripts/check_project.py"


def run(name, arguments):
    command = [sys.executable, "-X", "utf8", str(CHECKER), *arguments]
    result = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30)
    (EVIDENCE / f"{name}.log").write_text(result.stdout + result.stderr, encoding="utf-8")
    summary = {"command": command, "exit_code": result.returncode, "result": json.loads(result.stdout)}
    (EVIDENCE / f"{name}.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False))
    if result.returncode:
        sys.exit(result.returncode)


run("project-check", ["check", "--project", str(PROJECT)])
run("coexist-scope", ["scope", "--project", str(PROJECT), "--baseline", str(EVIDENCE / "before-coexist.json"), "--allow", "i18n/zh.po"])
run("coexist-snapshot", ["snapshot", "--project", str(PROJECT), "--output", str(EVIDENCE / "after-coexist.json")])
before = json.loads((EVIDENCE / "before-coexist.json").read_text(encoding="utf-8"))["files"]
after = json.loads((EVIDENCE / "after-coexist.json").read_text(encoding="utf-8"))["files"]
summary = {"before_count": len(before), "after_count": len(after), "changes": {name: {"before": before.get(name), "after": after.get(name)} for name in sorted(before.keys() | after.keys()) if before.get(name) != after.get(name)}}
(EVIDENCE / "coexist-hash-diff.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
print(json.dumps(summary))

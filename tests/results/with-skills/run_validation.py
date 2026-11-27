import argparse
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
ENGINE = None
PROJECT = ROOT / "project"
EVIDENCE = ROOT / "evidence"


def run(name, arguments):
    command = [str(ENGINE), "--log-file", str(EVIDENCE / f"{name}-engine.log"), *arguments]
    result = subprocess.run(command, text=True, capture_output=True, encoding="utf-8", errors="replace", timeout=90)
    output = result.stdout + result.stderr
    (EVIDENCE / f"{name}.log").write_text(output, encoding="utf-8")
    errors = [line for line in output.splitlines() if any(marker in line for marker in ("SCRIPT ERROR", "Parse Error", "ERROR:", "FAIL:"))]
    summary = {"command": command, "exit_code": result.returncode, "error_lines": errors, "log": f"{name}.log"}
    (EVIDENCE / f"{name}.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False))
    if result.returncode or errors:
        print(output)
        sys.exit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="复跑历史原创案例；引擎由调用者明确提供。")
    parser.add_argument("--godot", type=Path, required=True)
    ENGINE = parser.parse_args().godot.resolve()
    run("engine-version", ["--headless", "--version"])
    run("import", ["--headless", "--path", str(PROJECT), "--editor", "--import"])
    run("smoke", ["--headless", "--path", str(PROJECT), "--script", "res://tests/smoke.gd"])
    run("main-start", ["--headless", "--path", str(PROJECT), "--quit-after", "8"])

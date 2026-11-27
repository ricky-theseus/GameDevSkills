import json
from pathlib import Path
import shutil
import subprocess
import sys


OUT = Path(__file__).resolve().parent
REPO = OUT.parents[2]
SOURCE = OUT.parent / "project"
CHECKER = REPO / "skills/gdev-verify/scripts/check_project.py"
commands = []


def run(name, *args):
    argv = [sys.executable, "-B", str(CHECKER), *map(str, args)]
    result = subprocess.run(argv, capture_output=True, text=True, encoding="utf-8")
    (OUT / (name + ".json")).write_text(result.stdout, encoding="utf-8")
    (OUT / (name + ".stderr.txt")).write_text(result.stderr, encoding="utf-8")
    commands.append({"name": name, "argv": argv, "exit_code": result.returncode,
                     "stdout": name + ".json", "stderr": name + ".stderr.txt"})
    (OUT / "commands.json").write_text(json.dumps(commands, ensure_ascii=False, indent=2), encoding="utf-8")
    print(name, result.returncode)
    return json.loads(result.stdout)


def save_contract(project, contract):
    (project / "game-dev-contract.json").write_text(json.dumps(contract, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


run("source-snapshot", "snapshot", "--project", SOURCE, "--output", OUT / "source.before.json")
for name in ("audit-project", "simulated-retirement-project"):
    project = OUT / name
    shutil.copytree(SOURCE, project)
    run(name + "-original-snapshot", "snapshot", "--project", project, "--output", OUT / (name + ".original.json"))
    contract = json.loads((project / "game-dev-contract.json").read_text(encoding="utf-8"))
    for profile in contract["pixel_profiles"]:
        profile["palette_audit"] = {"max_channel_delta": 3}
        if profile["name"] == "world":
            profile["palette_audit"]["protected_colors"] = [{"color": "#0C0A0A", "reason": "项目已确认的眼睛识别色，必须保留"}]
            if name == "simulated-retirement-project":
                profile["palette"] = [rgb for rgb in profile["palette"] if rgb != "#FCECD4"]
                profile["approved_remaps"] = [{"from": "#FCECD4", "to": "#FCECD3", "reason": "仅在临时副本模拟已批准 world 退役；不代表现实用户批准，不改图片"}]
    if name == "simulated-retirement-project":
        contract["decisions"].append("本副本仅用于防回流门禁模拟，模拟批准不代表现实项目获准合并；图片保留原样。")
    save_contract(project, contract)
    run(name + "-ready-snapshot", "snapshot", "--project", project, "--output", OUT / (name + ".ready.json"))
    run(name + "-check", "check", "--project", project)
    run(name + "-checker-zero-change", "scope", "--project", project, "--baseline", OUT / (name + ".ready.json"))
    run(name + "-contract-only", "scope", "--project", project, "--baseline", OUT / (name + ".original.json"), "--allow", "game-dev-contract.json")
run("source-zero-change", "scope", "--project", SOURCE, "--baseline", OUT / "source.before.json")

"""验证 Agent Skills 格式、产品元数据、局部引用及本合集项目契约。"""

import argparse
import json
import re
import sys
from pathlib import Path

import jsonschema
import yaml

ROOT = Path(__file__).resolve().parents[1]


def validate(root):
    errors = []
    required = {"gdev-" + n for n in ("task", "godot", "assets", "pixel", "ui", "verify")}
    found = {p.name for p in (root / "skills").iterdir() if p.is_dir()}
    if found != required:
        errors.append("六技能入口清单不匹配")
    for name in sorted(found):
        base = root / "skills" / name
        try:
            content = (base / "SKILL.md").read_text(encoding="utf-8")
            match = re.match(r"\A---\r?\n(.*?)\r?\n---\r?\n", content, re.S)
            if not match:
                raise ValueError("缺少开头 YAML frontmatter")
            data = yaml.safe_load(match.group(1))
            if not isinstance(data, dict) or set(data) - {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}:
                raise ValueError("frontmatter 非映射或含标准外字段")
            if data.get("name") != name or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name) or len(name) > 64:
                raise ValueError("技能名称无效或与目录不匹配")
            desc = data.get("description")
            if not isinstance(desc, str) or not 1 <= len(desc) <= 1024:
                raise ValueError("description 必须是 1–1024 字符")
            if "compatibility" in data and (not isinstance(data["compatibility"], str) or not 1 <= len(data["compatibility"]) <= 500):
                raise ValueError("compatibility 字段无效")
            for key in ("license", "allowed-tools"):
                if key in data and not isinstance(data[key], str):
                    raise ValueError(f"{key} 必须是字符串")
            if "metadata" in data and (not isinstance(data["metadata"], dict) or any(not isinstance(k, str) or not isinstance(v, str) for k, v in data["metadata"].items())):
                raise ValueError("metadata 必须为字符串映射")
            if len(content.splitlines()) > 500:
                raise ValueError("本合集要求 SKILL.md 不超过 500 行，详细资料应渐进加载")
            ui = yaml.safe_load((base / "agents/openai.yaml").read_text(encoding="utf-8"))
            interface = ui["interface"]
            if not 25 <= len(interface["short_description"]) <= 64 or "$" + name not in interface["default_prompt"]:
                raise ValueError("产品描述长度或 default_prompt 技能名无效")
            if ui["policy"]["allow_implicit_invocation"] is not True:
                raise ValueError("本合集默认允许隐式选择")
            for doc in base.rglob("*.md"):
                for link in re.findall(r"\[[^\]]*\]\(([^)]+)\)", doc.read_text(encoding="utf-8")):
                    if re.match(r"https?://|#", link):
                        continue
                    target = (doc.parent / link.split("#", 1)[0]).resolve()
                    if not target.is_relative_to((root / "skills").resolve()) or not target.exists():
                        errors.append(f"{doc.relative_to(root)}: 无效或越界引用 {link}")
        except (OSError, ValueError, KeyError, TypeError, yaml.YAMLError) as error:
            errors.append(f"{name}: {error}")
    schema_path = root / "skills/gdev-task/assets/game-dev-contract.schema.json"
    try:
        schema = json.loads(schema_path.read_text(encoding="utf-8"))
        jsonschema.Draft202012Validator.check_schema(schema)
        validator = jsonschema.Draft202012Validator(schema)
        paths = [root / "skills/gdev-task/assets/game-dev-contract.json", *(root / "tests/fixtures").rglob("game-dev-contract.json")]
        for path in paths:
            for error in validator.iter_errors(json.loads(path.read_text(encoding="utf-8"))):
                errors.append(f"{path.relative_to(root)} {list(error.path)}: {error.message}")
    except (OSError, ValueError, jsonschema.SchemaError) as error:
        errors.append(f"schema: {error}")
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args()
    errors = validate(args.root.resolve())
    print(json.dumps({"status": "fail" if errors else "pass", "errors": errors}, ensure_ascii=False, indent=2))
    return bool(errors)


if __name__ == "__main__":
    sys.exit(main())

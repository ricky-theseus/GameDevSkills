"""契约的唯一结构定义；生成标准 JSON Schema，运行时只需标准库。"""

import math
import re


def obj(properties, required=()):
    return {"type": "object", "properties": properties, "required": list(required), "additionalProperties": False}


def array(items, **limits):
    return {"type": "array", "items": items, **limits}


TEXT = {"type": "string", "minLength": 1, "pattern": r"\S"}
NUMBER = {"type": "number"}
POSITIVE = {"type": "integer", "minimum": 1}
NONNEGATIVE = {"type": "integer", "minimum": 0}
BOOL = {"type": "boolean"}
RGB = {"type": "string", "pattern": r"^#[0-9A-Fa-f]{6}$", "maxLength": 7}
PAIR = array(POSITIVE, minItems=2, maxItems=2)
RES = {"type": "string", "pattern": r"^res://(?:[^./\\:\s][^/\\:]*?/)*[^./\\:\s][^/\\:]*$"}
SCALAR = {"type": ["string", "number", "boolean"]}
SETTINGS = {"type": "object", "propertyNames": {"type": "string", "pattern": r"^[^/\s]+/.+$"}, "additionalProperties": SCALAR}


def nullable(schema):
    return {"anyOf": [schema, {"type": "null"}]}


SCHEMA = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "$id": "https://gamedevskills.local/game-dev-contract.schema.json",
    "title": "GameDevSkills 项目契约 v1（0.3 扩展）",
    **obj({
        "schema_version": {"type": "integer", "const": 1},
        "engine_version": nullable({"type": "string", "pattern": r"^4\.[0-9]+\.[0-9]+(?:[.-][A-Za-z0-9_.+-]+)?$"}),
        "expected_settings": SETTINGS,
        "pixel": obj({"native_unit_px": nullable(POSITIVE), "viewport": nullable(PAIR), **{k: nullable(TEXT) for k in ("scale_policy", "font_policy", "camera_policy")}}),
        "pixel_profiles": array(obj({
            "name": TEXT,
            "palette": array(RGB, minItems=1, uniqueItems=True),
            "max_visible_colors": POSITIVE,
            "alpha_policy": {"enum": ["binary", "opaque", "any"]},
            "palette_audit": obj({
                "max_channel_delta": {"type": "integer", "minimum": 0, "maximum": 255},
                "protected_colors": array(obj({"color": RGB, "reason": TEXT}, ("color", "reason")), maxItems=512),
            }, ("max_channel_delta",)),
            "approved_remaps": array(obj({"from": RGB, "to": RGB, "reason": TEXT}, ("from", "to", "reason")), maxItems=512),
        }, ("name", "palette", "max_visible_colors", "alpha_policy"))),
        "assets": array(obj({
            "path": TEXT, "source": TEXT, "license": TEXT, "size": PAIR, "frame_size": PAIR,
            "pixel_profile": TEXT,
            "sha256": {"type": "string", "pattern": "^[0-9a-f]{64}$"}, "source_path": TEXT,
            "pivot": array(NUMBER, minItems=2, maxItems=2), "import_settings": SETTINGS,
            "frames": array(obj({"rect": {"type": "array", "prefixItems": [NONNEGATIVE, NONNEGATIVE, POSITIVE, POSITIVE], "items": False, "minItems": 4, "maxItems": 4}, "duration_ms": {"type": "number", "exclusiveMinimum": 0}}, ("rect", "duration_ms")), minItems=1),
        }, ("path", "source", "license"))),
        "exceptions": array(obj({"rule": {"enum": ["setting-value", "asset-size", "asset-grid"]}, "target": TEXT, "reason": TEXT, "evidence": TEXT}, ("rule", "target", "reason", "evidence"))),
        "decisions": array(TEXT),
        "translations": obj({"po_files": array(TEXT, minItems=1, uniqueItems=True), "required_keys": array(TEXT, uniqueItems=True), "check_placeholders": BOOL}, ("po_files",)),
        "dependencies": obj({"modules": array(obj({"name": TEXT, "path": TEXT, "allow": array(TEXT, uniqueItems=True)}, ("name", "path", "allow")), minItems=1)}, ("modules",)),
        "runtime": obj({
            "scenes": array(RES, uniqueItems=True),
            "properties": array(obj({"scene": RES, "node": TEXT, "property": TEXT, "expected": {}}, ("scene", "node", "property", "expected"))),
            "ui": array(obj({"scene": RES, "node": TEXT, "locales": array(TEXT, minItems=1, uniqueItems=True), "require_focus": BOOL, "require_fit": BOOL, "glyphs": {"type": "string"}}, ("scene", "node"))),
            "performance": obj({"scene": RES, "frames": POSITIVE, "warmup_frames": NONNEGATIVE, "max_frame_p95_ms": {"type": "number", "exclusiveMinimum": 0}, "max_memory_mb": {"type": "number", "exclusiveMinimum": 0}}, ("scene",)),
        }),
    }, ("schema_version",)),
}


def validate(value, schema=SCHEMA, location="contract"):
    """解释本文件实际采用的标准 Schema 关键字，不执行隐式类型转换。"""
    if isinstance(value, float) and not math.isfinite(value):
        raise ValueError(location + " 不接受 NaN/Infinity")
    if "anyOf" in schema:
        for candidate in schema["anyOf"]:
            try:
                validate(value, candidate, location)
                return
            except ValueError:
                pass
        raise ValueError(location + " 类型或取值不符合契约")
    types = schema.get("type", [])
    types = [types] if isinstance(types, str) else types
    matches = {"object": isinstance(value, dict), "array": isinstance(value, list), "integer": type(value) is int or (type(value) is float and value.is_integer()), "number": type(value) in (int, float), "string": isinstance(value, str), "boolean": type(value) is bool, "null": value is None}
    if types and not any(matches[t] for t in types):
        raise ValueError(location + " 类型错误")
    if "const" in schema and (type(value) is bool or value != schema["const"]):
        raise ValueError(location + " 值错误")
    if "enum" in schema and value not in schema["enum"]:
        raise ValueError(location + " 不在允许值内")
    if isinstance(value, str):
        if not schema.get("minLength", 0) <= len(value) <= schema.get("maxLength", math.inf) or ("pattern" in schema and re.search(schema["pattern"], value) is None):
            raise ValueError(location + " 字符串格式错误")
    if type(value) in (int, float):
        if value < schema.get("minimum", -math.inf) or value <= schema.get("exclusiveMinimum", -math.inf):
            raise ValueError(location + " 小于允许下界")
        if value > schema.get("maximum", math.inf):
            raise ValueError(location + " 大于允许上界")
    if isinstance(value, dict):
        for key in schema.get("required", []):
            if key not in value:
                raise ValueError(location + " 缺少字段 " + key)
        for key, item in value.items():
            if "propertyNames" in schema:
                validate(key, schema["propertyNames"], location)
            child = schema.get("properties", {}).get(key, schema.get("additionalProperties", {}))
            if child is False:
                raise ValueError(location + " 未知字段 " + key)
            validate(item, child, location + "." + key)
    if isinstance(value, list):
        if not schema.get("minItems", 0) <= len(value) <= schema.get("maxItems", math.inf):
            raise ValueError(location + " 数组长度错误")
        if schema.get("uniqueItems") and any(item in value[:i] for i, item in enumerate(value)):
            raise ValueError(location + " 存在重复项")
        for i, item in enumerate(value):
            prefix = schema.get("prefixItems", [])
            child = prefix[i] if i < len(prefix) else schema.get("items", {})
            if child is False:
                raise ValueError(location + " 多余数组项")
            validate(item, child, location + f"[{i}]")

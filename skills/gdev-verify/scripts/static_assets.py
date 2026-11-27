"""受限 PNG 结构、资源元数据和显式 PO/依赖检查，不执行项目代码。"""

import ast
import json
import re
import string
import struct
import zlib
from collections import Counter


MAX_PNG_BYTES = 64 * 1024 * 1024


def gdscript_references(content):
    """识别真实调用中的字面路径；注释与字符串中的代码样例不参与依赖判断。"""
    tokens, reviews, refs = [], set(), []
    offset = 0
    while offset < len(content):
        char = content[offset]
        if char.isspace() or content.startswith("\\\n", offset):
            offset += 2 if content.startswith("\\\n", offset) else 1
            continue
        if char == "#":
            newline = content.find("\n", offset)
            offset = len(content) if newline == -1 else newline + 1
            continue
        raw = char == "r" and offset + 1 < len(content) and content[offset + 1] in "\"'"
        if char in "\"'" or raw:
            start = offset
            quote_start = offset + int(raw)
            quote = content[quote_start]
            delimiter = quote * (3 if content.startswith(quote * 3, quote_start) else 1)
            offset = quote_start + len(delimiter)
            while offset < len(content) and not content.startswith(delimiter, offset):
                offset += 2 if content[offset] == "\\" else 1
            if offset >= len(content):
                reviews.add("script-lexical")
                break
            offset += len(delimiter)
            try:
                value = ast.literal_eval(content[start:offset])
            except (SyntaxError, ValueError):
                value = None
                reviews.add("script-lexical")
            tokens.append(("string", value))
            continue
        if char.isalpha() or char == "_":
            start = offset
            while offset < len(content) and (content[offset].isalnum() or content[offset] == "_"):
                offset += 1
            tokens.append(("identifier", content[start:offset]))
            continue
        tokens.append(("punctuation", char))
        offset += 1
    for i, token in enumerate(tokens):
        if token not in (("identifier", "load"), ("identifier", "preload")) or i + 1 >= len(tokens) or tokens[i + 1] != ("punctuation", "("):
            continue
        argument = tokens[i + 2] if i + 2 < len(tokens) else None
        closing = tokens[i + 3] if i + 3 < len(tokens) else None
        if argument and argument[0] == "string" and isinstance(argument[1], str) and closing == ("punctuation", ")"):
            if argument[1].startswith("res://"):
                refs.append(argument[1])
            elif argument[1].startswith("uid://"):
                reviews.add("uid-reference")
            else:
                reviews.add("dynamic-reference")
        else:
            reviews.add("dynamic-reference")
    return refs, reviews


def png_dimensions(path, *, decoded=False):
    """验证 PNG 容器和扫描行边界；可返回最多 64 MiB 的扫描行供像素检查复用。

    默认仅返回尺寸；decoded=True 返回结构和原始过滤扫描行，不代表像素规则通过。
    """
    if path.stat().st_size > MAX_PNG_BYTES:
        raise ValueError("PNG 超出 64 MiB 静态检查上限")
    data = path.read_bytes()
    if not data.startswith(b"\x89PNG\r\n\x1a\n"):
        raise ValueError("PNG 签名错误")
    offset, chunks, compressed = 8, [], bytearray()
    width = height = depth = color = interlace = None
    palette_entries = 0
    palette, transparency = b"", None
    while offset < len(data):
        if len(chunks) >= 100000:
            raise ValueError("PNG 块数量超出静态检查安全边界")
        if offset + 12 > len(data):
            raise ValueError("PNG 块被截断")
        length, = struct.unpack_from(">I", data, offset)
        kind = data[offset + 4:offset + 8]
        end = offset + 12 + length
        if end > len(data) or not re.fullmatch(b"[A-Za-z]{4}", kind) or kind[2] & 32:
            raise ValueError("PNG 块长度或类型无效")
        payload = data[offset + 8:offset + 8 + length]
        crc, = struct.unpack_from(">I", data, end - 4)
        if crc != zlib.crc32(kind + payload):
            raise ValueError("PNG CRC 不匹配")
        if not chunks and kind != b"IHDR":
            raise ValueError("PNG 首块必须为 IHDR")
        if kind == b"IHDR":
            if chunks or length != 13:
                raise ValueError("PNG IHDR 重复或长度无效")
            width, height, depth, color, compression, filtering, interlace = struct.unpack(">IIBBBBB", payload)
            allowed = {0: (1, 2, 4, 8, 16), 2: (8, 16), 3: (1, 2, 4, 8), 4: (8, 16), 6: (8, 16)}
            if not 0 < width <= 0x7fffffff or not 0 < height <= 0x7fffffff or depth not in allowed.get(color, ()) or compression or filtering or interlace not in (0, 1):
                raise ValueError("PNG IHDR 参数无效")
        elif kind == b"PLTE":
            if b"PLTE" in chunks or b"IDAT" in chunks or b"tRNS" in chunks or color in (0, 4) or not length or length % 3 or length > 768:
                raise ValueError("PNG 调色板无效")
            palette = payload
            palette_entries = length // 3
            if color == 3 and palette_entries > 2 ** depth:
                raise ValueError("PNG 调色板超出位深")
        elif kind == b"tRNS":
            if b"tRNS" in chunks or b"IDAT" in chunks or color not in (0, 2, 3):
                raise ValueError("PNG tRNS 重复、顺序或颜色类型无效")
            if color == 3:
                if not palette_entries or not 0 < length <= palette_entries:
                    raise ValueError("PNG tRNS 索引透明度长度无效")
            else:
                if length != (2 if color == 0 else 6):
                    raise ValueError("PNG tRNS 透明色长度无效")
            transparency = payload
        elif kind == b"IDAT":
            if color == 3 and not palette_entries:
                raise ValueError("索引 PNG 缺少调色板")
            if b"IDAT" in chunks and chunks[-1] != b"IDAT":
                raise ValueError("PNG IDAT 必须连续")
            compressed.extend(payload)
        elif kind == b"IEND":
            if length or b"IDAT" not in chunks or end != len(data):
                raise ValueError("PNG IEND 无效、缺少图像数据或有尾随字节")
        elif not kind[0] & 32:
            raise ValueError("未知 PNG 关键块")
        chunks.append(kind)
        offset = end
    if not chunks or chunks[-1] != b"IEND":
        raise ValueError("PNG 缺少 IEND")
    channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[color]
    passes = [(0, 0, 1, 1)] if interlace == 0 else [(0, 0, 8, 8), (4, 0, 8, 8), (0, 4, 4, 8), (2, 0, 4, 4), (0, 2, 2, 4), (1, 0, 2, 2), (0, 1, 1, 2)]
    rows = []
    expected = 0
    for x, y, dx, dy in passes:
        pw, ph = max(0, (width - x + dx - 1) // dx), max(0, (height - y + dy - 1) // dy)
        if pw and ph:
            stride = 1 + (pw * channels * depth + 7) // 8
            expected += stride * ph
            rows.append((stride, ph))
    if expected > MAX_PNG_BYTES:
        raise ValueError("PNG 解压尺寸超出 64 MiB 安全边界；需引擎单独验证")
    try:
        decoder = zlib.decompressobj()
        raw = decoder.decompress(compressed, expected + 1)
    except zlib.error as e:
        raise ValueError("PNG 压缩数据损坏") from e
    if len(raw) != expected or not decoder.eof or decoder.unconsumed_tail or decoder.unused_data:
        raise ValueError("PNG 解压长度、流结束或尾随数据不符合 IHDR")
    offset = 0
    for stride, count in rows:
        for _ in range(count):
            if raw[offset] > 4:
                raise ValueError("PNG 扫描行过滤器无效")
            offset += stride
    if decoded:
        return dict(width=width, height=height, depth=depth, color=color, interlace=interlace,
                    palette=palette, transparency=transparency, raw=raw,
                    animated=any(kind in chunks for kind in (b"acTL", b"fcTL", b"fdAT")))
    return width, height


def check_metadata(root, asset, dimensions, safe_file, add, cover):
    rel = asset["path"]
    if "source_path" in asset:
        try:
            if not safe_file(root, asset["source_path"]).is_file():
                raise ValueError("源文件不存在")
            cover("asset-source", rel, "checked", asset["source_path"])
        except ValueError as e:
            add("error", "asset-source", rel, str(e))
    if "frames" in asset:
        if dimensions:
            width, height = dimensions
            for i, frame in enumerate(asset["frames"]):
                x, y, w, h = frame["rect"]
                if x + w > width or y + h > height:
                    add("error", "asset-frame", rel, f"帧 {i} 的矩形超出图像边界")
            cover("asset-frame", rel, "checked", "帧矩形边界和正时长；播放语义由引擎检查")
        else:
            cover("asset-frame", rel, "not-run", "无法获得有效 PNG 尺寸")
    if "pivot" in asset:
        cover("asset-pivot", rel, "metadata-only", "只验证有限数值坐标；锚点单位由项目约定，未验证运行效果")
    if "import_settings" in asset:
        try:
            sidecar = safe_file(root, rel + ".import")
            if not sidecar.is_file():
                add("review", "asset-import", rel, "缺少 .import；必须由匹配版本引擎确认有效导入参数")
                cover("asset-import", rel, "not-run", "没有导入侧车文件")
                return
            section, actual = "", {}
            for line in sidecar.read_text(encoding="utf-8-sig").splitlines():
                line = line.strip()
                if line.startswith("[") and line.endswith("]"):
                    section = line[1:-1]
                elif "=" in line and section and not line.startswith(";"):
                    key, value = line.split("=", 1)
                    actual[section + "/" + key.strip()] = value.strip()
            for key, expected in asset["import_settings"].items():
                try:
                    got = json.loads(actual[key])
                except (KeyError, ValueError):
                    add("review", "asset-import", rel, key + " 缺少显式可解析导入值")
                    continue
                if type(got) is not type(expected) or got != expected:
                    add("error", "asset-import", rel, f"{key} 预期 {expected!r}，记录 {got!r}")
            cover("asset-import", rel, "checked", "仅比较 .import 显式值；缓存是否有效由引擎确认")
        except ValueError as e:
            add("error", "asset-import", rel, str(e))


def read_po(path):
    entries, current, field = {}, {}, None

    def finish():
        if "msgid" in current and current["msgid"]:
            key = (current.get("msgctxt", ""), current["msgid"])
            if key in entries:
                raise ValueError("PO 存在重复 key/context")
            translations = [v for k, v in current.items() if k.startswith("msgstr")]
            if not translations:
                raise ValueError("PO 条目缺少 msgstr")
            entries[key] = (dict(current), translations)
        current.clear()

    for number, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
        line = line.strip()
        if not line:
            finish()
            field = None
            continue
        if line.startswith("#~"):
            continue
        if line.startswith("#"):
            # 已有翻译字段时，后续注释属于下一条目；不能将 fuzzy 留在前一条目。
            if any(key.startswith("msgstr") for key in current):
                finish()
                field = None
            if line.startswith("#,") and "fuzzy" in {flag.strip() for flag in line[2:].split(",")}:
                current["fuzzy"] = True
            continue
        match = re.fullmatch(r'(msgctxt|msgid_plural|msgid|msgstr(?:\[\d+\])?)\s+(".*")', line)
        if match:
            new_field, literal = match.groups()
            if new_field in ("msgid", "msgctxt") and "msgid" in current:
                finish()
            if new_field in current:
                raise ValueError(f"PO 第 {number} 行重复字段")
            field = new_field
            current[field] = ""
        elif line.startswith('"') and field:
            literal = line
        else:
            raise ValueError(f"PO 第 {number} 行语法不支持或损坏")
        try:
            value = ast.literal_eval(literal)
            if not isinstance(value, str):
                raise ValueError("不是字符串")
        except (SyntaxError, ValueError) as e:
            raise ValueError(f"PO 第 {number} 行字符串无效") from e
        current[field] += value
    finish()
    return entries


def placeholders(text):
    result = Counter()
    for _, field, spec, conversion in string.Formatter().parse(text):
        if field is not None:
            result[("brace", field, spec, conversion)] += 1
    for match in re.finditer(r"%(?:\([^)]+\))?(?:\d+\$)?[-+#0 ]*(?:\d+|\*)?(?:\.(?:\d+|\*))?[hlL]?[diouxXeEfFgGcrsa%]", text):
        if match.group() != "%%":
            result[("percent", match.group())] += 1
    return result


def check_translations(root, config, safe_file, add, cover):
    if config is None:
        cover("translations", "translations", "not-applicable", "未声明 PO 检查")
        return
    for rel in config["po_files"]:
        try:
            path = safe_file(root, rel)
            if not path.is_file():
                raise ValueError("PO 文件不存在")
            entries = read_po(path)
            keys = {key for _, key in entries}
            for key in config.get("required_keys", []):
                if key not in keys:
                    add("error", "translation-key", rel, "缺少 key：" + key)
            for (_, key), (entry, translations) in entries.items():
                if entry.get("fuzzy") or any(not value.strip() for value in translations):
                    add("error", "translation-key", rel, "翻译为空或 fuzzy：" + key)
                if config.get("check_placeholders", False):
                    expected = placeholders(key)
                    if "msgid_plural" in entry and placeholders(entry["msgid_plural"]) != expected:
                        add("error", "translation-placeholders", rel, "复数源文占位符与单数不一致：" + key)
                    for value in translations:
                        if placeholders(value) != expected:
                            add("error", "translation-placeholders", rel, "占位符不一致：" + key)
            cover("translations", rel, "checked", f"PO {len(entries)} 条；key/非空/fuzzy 与已启用占位符比较；复数规则、字形和排版由引擎验证")
        except (ValueError, OSError) as e:
            add("error", "translation-file", rel, str(e))


def check_modules(root, config, safe_file, add, cover):
    if config is None:
        cover("module-dependency", "dependencies", "not-applicable", "未声明模块边界")
        return []
    modules = config["modules"]
    names, paths = set(), []
    for module in modules:
        try:
            if module["name"] in names:
                raise ValueError("模块名重复")
            names.add(module["name"])
            path = module["path"]
            if any(path == p or path.startswith(p + "/") or p.startswith(path + "/") for p in paths):
                raise ValueError("模块目录重叠或嵌套；无法唯一归属")
            paths.append(path)
            if not safe_file(root, path).is_dir():
                raise ValueError("模块目录不存在")
        except ValueError as e:
            add("error", "module-definition", module["name"], str(e))
    for module in modules:
        if set(module["allow"]) - names:
            add("error", "module-definition", module["name"], "allow 引用了未声明模块")
    cover("module-dependency", "dependencies", "checked", "仅检查归属唯一目录的静态资源引用；动态加载、类名、autoload、C# 不在覆盖内")
    return modules

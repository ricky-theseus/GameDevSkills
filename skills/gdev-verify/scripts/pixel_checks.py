"""只读统计 PNG 原始编码 RGB 与 alpha；不执行色彩管理或视觉质量判断。"""

import struct

from palette_audit import tracked_colors


MAX_PIXELS = 4 * 1024 * 1024
SAMPLE_LIMIT = 8


class UnsupportedPixels(ValueError):
    """容器已通过结构检查，但像素编码或工作量不在本工具覆盖内。"""


def rows(image):
    """还原非隔行扫描行；输入必须来自 png_dimensions(decoded=True)。"""
    color, depth = image["color"], image["depth"]
    if image["animated"]:
        raise UnsupportedPixels("APNG 动画帧未解码；不能用默认图像代表整份交付")
    if image["interlace"] or not ((color in (2, 6) and depth == 8) or (color == 3 and depth in (1, 2, 4, 8))):
        raise UnsupportedPixels(f"像素解码仅支持非隔行 RGB8/RGBA8/索引1/2/4/8；color_type={color}, depth={depth}, interlace={image['interlace']}")
    if image["width"] * image["height"] > MAX_PIXELS:
        raise UnsupportedPixels(f"像素数超出 {MAX_PIXELS} 安全边界；像素策略尚未验证")
    bpp = {2: 3, 6: 4, 3: 1}[color]
    stride = (image["width"] * depth + 7) // 8 if color == 3 else image["width"] * bpp
    previous = bytearray(stride)
    raw = image["raw"]
    for start in range(0, len(raw), stride + 1):
        mode = raw[start]
        row = bytearray(raw[start + 1:start + 1 + stride])
        if mode:
            for i in range(stride):
                left = row[i - bpp] if i >= bpp else 0
                up = previous[i]
                upper_left = previous[i - bpp] if i >= bpp else 0
                if mode == 1:
                    predictor = left
                elif mode == 2:
                    predictor = up
                elif mode == 3:
                    predictor = (left + up) // 2
                else:
                    p = left + up - upper_left
                    a, b, c = abs(p - left), abs(p - up), abs(p - upper_left)
                    predictor = left if a <= b and a <= c else up if b <= c else upper_left
                row[i] = (row[i] + predictor) & 255
        yield row
        previous = row


def statistics(image, profile):
    """按单个 PNG 全部可见像素统计；RGB 位集固定 2 MiB，诊断最多取 8 个样本。"""
    allowed = {int(value[1:], 16) for value in profile["palette"]}
    seen = bytearray(1 << 21)
    usage = {rgb: [0, 0] for rgb in tracked_colors(profile)}
    result = dict(profile=profile["name"], width=image["width"], height=image["height"],
                  rgb_encoding="file-encoded-rgb-no-color-management", budget_scope="single-png-visible-rgb-union",
                  visible_colors=0, visible_pixels=0, transparent_pixels=0, semi_transparent_pixels=0, opaque_pixels=0,
                  palette_violation_colors=0, palette_violation_pixels=0, palette_violation_samples=[],
                  alpha_violation_pixels=0, alpha_violation_samples=[], sample_limit=SAMPLE_LIMIT)
    palette = image["palette"]
    transparency = image["transparency"]
    # PNG 第三版规定低位深 tRNS 的高位须屏蔽；本解码器的 RGB 支持范围为 8 位。
    transparent_rgb = tuple(value & 255 for value in struct.unpack(">HHH", transparency)) if image["color"] == 2 and transparency is not None else None
    for y, row in enumerate(rows(image)):
        for x in range(image["width"]):
            if image["color"] == 3:
                depth = image["depth"]
                index = (row[x * depth // 8] >> (8 - depth - x * depth % 8)) & ((1 << depth) - 1)
                if index * 3 + 3 > len(palette):
                    raise ValueError(f"索引 PNG 像素引用不存在的 PLTE 条目：({x}, {y}), index={index}")
                r, g, b = palette[index * 3:index * 3 + 3]
                alpha = transparency[index] if transparency is not None and index < len(transparency) else 255
            else:
                step = 4 if image["color"] == 6 else 3
                r, g, b = row[x * step:x * step + 3]
                alpha = row[x * step + 3] if step == 4 else 0 if (r, g, b) == transparent_rgb else 255
            result["transparent_pixels" if alpha == 0 else "opaque_pixels" if alpha == 255 else "semi_transparent_pixels"] += 1
            alpha_bad = (profile["alpha_policy"] == "opaque" and alpha != 255) or (profile["alpha_policy"] == "binary" and alpha not in (0, 255))
            if alpha_bad:
                result["alpha_violation_pixels"] += 1
                if len(result["alpha_violation_samples"]) < SAMPLE_LIMIT:
                    result["alpha_violation_samples"].append(dict(x=x, y=y, alpha=alpha))
            if alpha == 0:
                continue
            result["visible_pixels"] += 1
            rgb = (r << 16) | (g << 8) | b
            if rgb in usage:
                usage[rgb][0] += 1
                usage[rgb][1] += int(alpha < 255)
            position, mask = rgb >> 3, 1 << (rgb & 7)
            new_color = not seen[position] & mask
            if new_color:
                seen[position] |= mask
                result["visible_colors"] += 1
            if rgb not in allowed:
                result["palette_violation_pixels"] += 1
                if new_color:
                    result["palette_violation_colors"] += 1
                    if len(result["palette_violation_samples"]) < SAMPLE_LIMIT:
                        result["palette_violation_samples"].append(dict(x=x, y=y, rgb=f"#{rgb:06X}"))
    if "palette_audit" in profile or "approved_remaps" in profile:
        result["tracked_color_usage"] = [dict(rgb=f"#{rgb:06X}", pixels=counts[0], semi_transparent_pixels=counts[1])
                                         for rgb, counts in sorted(usage.items()) if counts[0]]
    if "approved_remaps" in profile:
        retired = [dict(rgb=item["from"].upper(), to=item["to"].upper(), pixels=usage[int(item["from"][1:], 16)][0])
                   for item in profile["approved_remaps"] if usage[int(item["from"][1:], 16)][0]]
        result["retired_color_pixels"] = sum(item["pixels"] for item in retired)
        result["retired_color_samples"] = retired[:SAMPLE_LIMIT]
    return result


def check_pixels(image, profile, target, add, cover):
    """只对结构已验证的 PNG 检查策略；未支持返回 review，损坏索引返回 error。"""
    try:
        result = statistics(image, profile)
    except UnsupportedPixels as error:
        add("review", "pixel-format", target, str(error))
        return
    except ValueError as error:
        add("error", "pixel-data", target, str(error))
        return
    cover("pixel-statistics", target, "checked", result)
    rules = (
        ("pixel-palette", result["palette_violation_pixels"] > 0,
         f"策略 {profile['name']}：可见色板外颜色 {result['palette_violation_colors']}，像素 {result['palette_violation_pixels']}；有限样本 {result['palette_violation_samples']}"),
        ("pixel-color-budget", result["visible_colors"] > profile["max_visible_colors"],
         f"单 PNG 全部可见 RGB 并集 {result['visible_colors']} 色，预算 {profile['max_visible_colors']}；不按帧或跨文件合并"),
        ("pixel-alpha", result["alpha_violation_pixels"] > 0,
         f"alpha_policy={profile['alpha_policy']}；透明 {result['transparent_pixels']}，半透明 {result['semi_transparent_pixels']}，不透明 {result['opaque_pixels']}，违规 {result['alpha_violation_pixels']}；有限样本 {result['alpha_violation_samples']}"),
    )
    for rule, failed, evidence in rules:
        if failed:
            add("error", rule, target, evidence)
        else:
            cover(rule, target, "checked", evidence)
    if "approved_remaps" in profile:
        evidence = (f"已批准退役色的可见像素 {result['retired_color_pixels']}；样本 {result['retired_color_samples']}；"
                    "只验证旧色未回流，不证明逐像素替换正确、alpha/轮廓/帧时长未变")
        if result["retired_color_pixels"]:
            add("error", "pixel-retired-color", target, evidence)
        else:
            cover("pixel-retired-color", target, "checked", evidence)
    return result

"""按显式素材组汇总近色候选；不决定合并，不写入美术文件。"""

from collections import Counter
from itertools import combinations


MAX_AUDIT_COLORS = 512
PAIR_SAMPLE_LIMIT = 64
FILE_SAMPLE_LIMIT = 8


def validate_palette_policy(profile):
    """跨字段约束要求直接映射到仍允许使用的颜色，避免链、环和保护冲突。"""
    allowed = {color.upper() for color in profile["palette"]}
    protected = [item["color"].upper() for item in profile.get("palette_audit", {}).get("protected_colors", [])]
    if len(protected) != len(set(protected)) or not set(protected) <= allowed:
        raise ValueError("保护色必须唯一且位于本组允许色板：" + profile["name"])
    retired = set()
    for item in profile.get("approved_remaps", []):
        old, new = item["from"].upper(), item["to"].upper()
        if old in retired or old in allowed or new not in allowed:
            raise ValueError("退役色必须唯一并移出允许色板；映射目标必须是本组允许色：" + profile["name"])
        retired.add(old)


def tracked_colors(profile):
    """仅跟踪有限的声明色；生成图中任意数量的杂色仍由既有位集检查。"""
    allowed = {int(color[1:], 16) for color in profile["palette"]}
    tracked = allowed if "palette_audit" in profile and len(allowed) <= MAX_AUDIT_COLORS else set()
    return tracked | {int(item["from"][1:], 16) for item in profile.get("approved_remaps", [])}


def audit_profiles(profiles, assets, results, add, cover):
    """usage 仅含成功解码的显式资产；未观察到不能推断整个工程从未使用。"""
    for name, profile in profiles.items():
        if "palette_audit" not in profile:
            continue
        entries = Counter(color.upper() for color in profile["palette"])
        if len(entries) > MAX_AUDIT_COLORS:
            add("review", "palette-audit-limit", name,
                f"近色审计最多覆盖 {MAX_AUDIT_COLORS} 个不同声明 RGB；本组 {len(entries)}，未执行成对比较与用途汇总；不是美术色数上限")
            continue
        declared = sorted(asset["path"] for asset in assets if asset.get("pixel_profile") == name)
        checked = [path for path in declared if path in results]
        unverified = [path for path in declared if path not in results]
        protected = {item["color"].upper(): item["reason"] for item in profile["palette_audit"].get("protected_colors", [])}
        retired = {item["from"].upper() for item in profile.get("approved_remaps", [])}
        usage = {rgb: dict(rgb=rgb, pixels=0, semi_transparent_pixels=0, asset_count=0, asset_samples=[],
                          role="allowed" if rgb in entries else "retired", protected_reason=protected.get(rgb))
                 for rgb in sorted(entries.keys() | retired)}
        for path in checked:
            for color in results[path]["tracked_color_usage"]:
                item = usage[color["rgb"]]
                item["pixels"] += color["pixels"]
                item["semi_transparent_pixels"] += color["semi_transparent_pixels"]
                item["asset_count"] += 1
                if len(item["asset_samples"]) < FILE_SAMPLE_LIMIT:
                    item["asset_samples"].append(path)
        pairs, pair_count = [], 0
        channels = {rgb: tuple(bytes.fromhex(rgb[1:])) for rgb in entries}
        threshold = profile["palette_audit"]["max_channel_delta"]
        for a, b in combinations(sorted(entries), 2):
            delta = max(abs(x - y) for x, y in zip(channels[a], channels[b]))
            if delta <= threshold:
                pair_count += 1
                if len(pairs) < PAIR_SAMPLE_LIMIT:
                    pairs.append(dict(a=a, b=b, max_channel_delta=delta, protected=bool(a in protected or b in protected),
                                      decision="manual-review"))
        complete = bool(declared) and not unverified
        unobserved = sorted(rgb for rgb in entries if usage[rgb]["pixels"] == 0)
        duplicates = [dict(rgb=rgb, entries=count) for rgb, count in sorted(entries.items()) if count > 1]
        report = dict(scope="declared-assets-in-profile", metric="max-absolute-file-encoded-rgb-channel-delta",
                      max_channel_delta=threshold, decision="manual-review", coverage_complete=complete,
                      declared_assets=len(declared), checked_assets=len(checked), unverified_assets=unverified,
                      colors=list(usage.values()), duplicate_rgb_entries=duplicates,
                      near_pair_count=pair_count, near_pair_samples=pairs, pairs_truncated=pair_count > len(pairs),
                      pair_sample_limit=PAIR_SAMPLE_LIMIT, file_sample_limit=FILE_SAMPLE_LIMIT,
                      not_observed_palette_colors=unobserved, unused_palette_colors=unobserved if complete else None)
        cover("palette-audit", name, "checked", report)
        if pair_count or duplicates:
            add("warning", "palette-near-colors", name,
                f"声明色板有 {pair_count} 对近色候选、{len(duplicates)} 种重复 RGB 声明；仅供人工复核，不代表可删除数量，不自动合并；用途范围见 palette-audit")

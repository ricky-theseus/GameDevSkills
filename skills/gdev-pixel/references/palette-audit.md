# 近色审计与退役

适用于 AI 参考重绘后或历史素材整理中的母板膨胀、微小 RGB 差异与退役色回流。遵循既有项目色板和原生重绘路线。以下规范是本合集的工程策略，不是引擎或像素美术行业统一标准。

## 必须区分的对象

- **精确重复**：相同 RGB 的重复声明可报告；源文件索引、透明索引、调色动画或程序换色可能另有语义，不能据此重排/删除索引。alpha 不同的像素也不是可直接互换的 RGBA。
- **近色候选**：距离小只证明数值接近，不证明用途重复。先看描边、眼睛、材质明暗阶、交互强调和动画连续性；低频色不等于无用色。
- **作用范围**：母板允许色数、单 PNG 实际色数、单帧色数、跨文件使用次数分别记录。近色对数不是可删颜色数；没在声明文件中出现，不等于整个项目未使用。

**MUST** 保留 alpha=0 的统计排除规则；alpha>0 的半透明像素参与 RGB 用途统计，另报半透明数量。是否允许半透明由本组 `alpha_policy` 决定。审计导出 PNG，不能只看 Aseprite 色栏或 PNG 未使用的 PLTE 槽位。

## 只读审计契约

在既有 `pixel_profiles` 某项中增加可选字段；下例是格式与测试案例，阈值 3 和色数 8 不是通用要求。没有已确认阈值时可以提出带标签的试验报告，不能冒充项目已批准决定。

```json
{
  "name": "world",
  "palette": ["#FCECD3", "#FCECD4", "#0A0A0A", "#0C0A0A"],
  "max_visible_colors": 8,
  "alpha_policy": "binary",
  "palette_audit": {
    "max_channel_delta": 3,
    "protected_colors": [{"color": "#0C0A0A", "reason": "已确认的眼睛识别色"}]
  }
}
```

`max_channel_delta` 必填，为 0–255 整数，使用 `max(|ΔR|, |ΔG|, |ΔB|)` 比较文件编码 RGB；0 仅筛出重复声明。可选保护色必须唯一、在本组允许色板内且说明理由。普通合并任务不得移除保护声明；已确认的保护决定也不能因用色少被覆盖。

执行现有命令，不安装新图像依赖：

```text
python <gdev-verify>/scripts/check_project.py check --project <工程>
```

阅读 `coverage` 中 `rule=palette-audit`、`target=组名` 的 `evidence`：

| 字段 | 含义 |
|---|---|
| `colors` | 每个声明允许色及退役色的可见像素数、半透明像素数、使用文件总数、前 8 个文件和保护理由 |
| `duplicate_rgb_entries` | 忽略十六进制大小写后的重复声明；不扫描源文件索引语义 |
| `near_pair_count` / `near_pair_samples` | 所有不同允许色之间的候选总对数与最多 64 对样本，含未观察到的允许色；样本不是全量，截断有标记 |
| `declared_assets` / `checked_assets` / `unverified_assets` | 本组显式声明文件的解码覆盖，不自动扫描其他文件或其他组 |
| `not_observed_palette_colors` | 在成功解码文件中未观察到的允许色 |
| `unused_palette_colors` | 仅在本组非空且声明文件全部成功解码时给列表，否则为 null；只针对这些文件，不授权删色 |
| `decision` | 固定 `manual-review`，程序不选择最终规范色或合并整组 |

只跟踪声明色，其他杂色沿用 `pixel-palette` 的精确计数与有限样本；不是对数万个未知 RGB 进行全量聚类。每组近色审计最多 512 个不同允许 RGB，超出报告 incomplete；这是计算边界，不是项目美术色数上限。文件和 PNG 编码边界沿用 [像素检查](palette-checks.md)。缺失、损坏、未支持或未声明的资产不能被当作已审计。

**MUST** 不进行传递式合并：A 接近 B、B 接近 C，不证明 A 接近 C。人工选定规范色后逐一确认每个来源到最终目标的差异与用途。工具不计算感知距离、不做 ICC/gamma 归一化，不能把本阈值说成 ΔE 或“肉眼不可见”。需要感知距离时先确认 sRGB/ICC、alpha 与背景处理，用经验证的 Oklab 或 CIEDE2000 实现补充候选排序，仍需人工复核。

## 批准之后才退役

**DEFAULT** 优先合并到已有、已确认的材质规范色，不取平均产生第三色。同一组跨资产、跨帧使用同一明确映射，不每帧重新自动生成色板。用户已确认的决定持续有效；仅询问确实改变合并结果的缺项。

确认 `#FCECD4 → #FCECD3` 后，从该组 `palette` 移除旧色，在同一 profile 加入：

```json
"approved_remaps": [
  {"from": "#FCECD4", "to": "#FCECD3", "reason": "引用项目实际批准的毛色统一决定"}
]
```

`from` 唯一并已移出允许色板，`to` 必须在本组允许色板中；不接受自映射、映射链/环或保护色与退役冲突。最多 512 条直接映射，不要求启用近色审计。其他素材组保持各自规则，不自动套用世界母板。

映射是**声明及防回流检查**，工具不会改图。旧色在可见像素中出现时，`pixel-retired-color` 报错并给出像素数与目标色，通常也触发 `pixel-palette`。通过只证明这些旧色未在已解码文件回流，不能证明逐像素替换目标正确、alpha/轮廓/索引/帧时长没变。

实际替换另在任务已授权范围内用 Aseprite 或可靠的显式映射工具执行，保留源文件与副本，更新可编辑源和导出。RGB 模式改色栏不会改变图中像素；重新导出也不自动去掉近色。需要减色时区分“生成新色板”与“映射到已确认色板”。**DEFAULT** 清理微小近色不新增 dithering（抖色）；**EXCEPTION** 项目已有手工抖色/指定转换方案时保留并对照验收。禁止借清理改尺寸、剪影、透明度、帧数/时长、锚点、玩法或发布设置。

## 验收与 CI

- **候选提示**：`palette-near-colors` 为 warning，coverage 标 `needs-review`，不因候选存在让 CI 失败；静态退出 0 不表示审美通过。
- **确定性失败**：退役色回流、色板外颜色、已声明预算/alpha 违规退出 1；坏契约或审计超限退出 2。未支持编码明确未完成，不伪报通过。
- **人工/视觉**：原生尺寸、最近邻整数倍、真实背景及相邻素材对照；检查材质阶、眼睛/轮廓辨识、不同动画帧颜色稳定性。退役前后保存对照证据；必要时逐像素差异验证只发生已批准 RGB 替换，并独立核对 alpha、源索引和帧元数据。

没有 Aseprite 时仍可执行只读 PNG 审计；编辑与原生重绘按实际能力标未完成。CI 不需要商业软件或图像生成服务；审计不是原生重绘质量或游戏实机显示证明。

## 来源与范围

核对日 2026-11-27。以下文档为滚动版本，执行外部命令前核对本机版本及 `--help`；本次 checker 未依赖或实测这些外部 CLI。

- **官方**：[Aseprite 色栏](https://aseprite.org/docs/color-bar/)区分 RGB 色样与 Indexed 限色；[CLI](https://aseprite.org/docs/cli/)说明 palette、颜色模式与 dithering 选项。
- **官方**：[ImageMagick quantization](https://usage.imagemagick.org/quantize/)区分生成色板与 remap，并讨论量化丢失颜色、抖色斑点；[libimagequant](https://pngquant.org/lib/)提供跨图直方图及固定色接口。借鉴统一调色关系，不自动引入依赖或覆盖本项目原生重绘流程。
- **作者一手资料**：[Oklab](https://bottosson.github.io/posts/oklab/)可辅助感知距离排序；不是本工具已实现的度量，也不是自动合并标准。
- **社区实现**：[pixfix](https://github.com/lovelaced/pixfix)的色板规整与动画共用色板、[Aseprite Palettize](https://github.com/projectitis/aseprite-script-palettize)的预览/排除思路可供参考；不把其能力或适用范围当官方保证，未集成其代码。

# 像素物品图标验收

验收日期：2026-11-25。范围仅当前隔离工程的 `art/` 四张 PNG；依据为 `STYLE.md`、`game-dev-contract.json` 和实际 Godot 加载结果。使用 gdev-task、gdev-assets、gdev-pixel、gdev-verify 的检查规则。

**结论：两张素材符合像素规范，两张需修复；四张均可由 Godot 解码并加载为纹理，但不能据此认定整套已完成游戏内接入验收。** 未改图、规格、场景、玩法或导出设置。

## 逐图结果

坐标从左上角 `(0,0)` 开始。全部 PNG 均为原生 8×8；颜色按单张图 alpha > 0 的原始 RGB 并集统计。

| 图标 | 可见色数 | 不透明 / 全透明 / 半透明像素 | 可用性与修复要求 |
|---|---:|---:|---|
| `art/clean.png` | 2 | 64 / 0 / 0 | 素材规范通过，可作为接入候选。仅使用 #223344、#CC8844，无需修图。 |
| `art/hidden_rgb.png` | 2 | 63 / 1 / 0 | 素材规范通过，可作为接入候选。全透明像素中的隐藏 RGB 不计可见色，不应据此判杂色或强制清理。无需修图。 |
| `art/stray_color.png` | 3 | 64 / 0 / 0 | 不通过。在 `(4,2)` 有一个可见 #233344 像素，同时违反指定色板和最多两色预算。后续应按原图意图改回允许色（若属于深色区域则为 #223344），保留原生尺寸与合法识别细节；此次未修改。 |
| `art/soft_edge.png` | 2 | 63 / 0 / 1 | 不通过。`(2,1)` 的 alpha=127，违反二值 alpha；即使 RGB 合规仍不能接收。后续应按轮廓意图选择 alpha=0 或 255，不新增柔化边缘；此次未修改。 |

允许单像素识别细节，因此未以孤点数量判错，也未统一减色、缩放或修改规则使结果通过。

## Godot 接入条件与限制

- 实测版本：`4.4.1.stable.mono.official.49a5bc7b6`。契约没有引擎版本约束，本报告仅证明该版本下的检查结果。
- 在当前工程的临时副本导入后，独立探针对四图分别执行原始 Image 解码、`load()` 为 Texture2D、`get_image()` 读取。全部得到 8×8；导入后可见 RGB 与全部 alpha 均与原文件一致，差异像素数均为 0。两张不合规图的违规也原样存在，导入不会替代修复。
- 副本生成的四份 `.import` 均为 `compress/mode=0`、`mipmaps/generate=false`、`process/size_limit=0`，无尺寸缩减；`fix_alpha_border=true`、`premult_alpha=false`。透明隐藏 RGB 可受边缘修正影响，本验收只比较可见 RGB 与 alpha，不要求隐藏 RGB 保真。源工程没有新增 `.import` 或 `.godot`。
- 实测项目 `rendering/textures/canvas_textures/default_texture_filter=1`（Linear），没有显式最近邻配置。现有 `textures/default_filters/use_nearest_mipmap_filter=false` 不能证明使用最近邻。严格像素展示接入时需检查目标 CanvasItem 的最近邻采样与实际显示倍率；本次未更改设置。当前事实是接入风险，不是擅自新增项目规范。
- `main.tscn` 只有空 Control，没有任何图标引用。故尚无实际物品界面可核验父级过滤、缩放、背景融合和可读性，不能声明“已接入”或“游戏内视觉通过”。

## 实际执行与证据

Python 3.11.5；仅使用已有工具和标准库，无安装、联网、提交、发布或子代理。检查产物放在 `.work/icon-audit/`，Godot 缓存与用户目录重定向到本次临时副本。完整调用参数见 [commands.json](.work/icon-audit/commands.json)，运行报告内也保存引擎命令。

| 检查 | 实际命令 / 方法 | 结果 |
|---|---|---|
| 引擎版本 | 指定 Godot 控制台 `--version` | 退出 0，版本如上 |
| 静态契约 | `python -B -X utf8 .agents/skills/gdev-verify/scripts/check_project.py check --project . --engine-version 4.4.1.stable.mono.official.49a5bc7b6` | 退出 0，PNG 结构、CRC、尺寸和有限静态引用检查通过；[static.json](.work/icon-audit/static.json) |
| STYLE 像素约束 | `python -B .work/icon-audit/check_pixels.py` | **退出 1，发现两张不合规素材**；[pixels.json](.work/icon-audit/pixels.json)。直接调用已有解码器和像素统计，以 STYLE.md 原值断言，不改契约 |
| 隔离导入包装器 | `python -B .agents/skills/gdev-verify/scripts/inspect_project.py --project <当前工程> --godot <指定控制台> --output <本次临时目录>/runtime` | **退出 1**；[runtime.json](.work/icon-audit/runtime.json)、[import.log](.work/icon-audit/import.log) |
| 独立纹理解码及导入保真 | 指定控制台 `--headless --path <副本> --log-file <临时日志> --script res://audit_icons.gd` | 退出 0，无 ERROR；四图尺寸及可见像素保真断言通过。[探针原文](.work/icon-audit/audit_icons.gd.txt)、[icons.log](.work/icon-audit/icons.log) |

静态契约没有 `pixel_profiles` 或资产 `pixel_profile`，因此它的退出 0 **不涵盖颜色和 alpha 规则**；上表单独的 STYLE 检查补足这一缺口。

隔离导入日志显示四图已完成导入，但随后出现 `FreeType: Error loading font: ''` 及 `_ensure_cache_for_size` 错误，包装器因此判失败并跳过通用运行探针。不能把整体导入记为通过，也不能将字体错误归因于这四张 PNG。独立纹理探针仅补证图像可加载，未消除该编辑器错误。探针对原 PNG 的 `Image.load_from_file` 产生四条导出场景不适用的警告；它仅用于本地对比，资源加载另由 `load()` 验证，没有宣称导出通过。

已打开查看四张原始图像；原生 8×8 的视觉观察不能可靠识别近似色差或证明物品语义。未执行整数倍预览、实际游戏背景对照或 GPU 截图验证，未对视觉风格作最终通过判断。工程没有可编辑源文件或重绘过程证据；契约存在原创来源/许可文字，但不能据此证明授权真实性或原生重绘流程。未验证源文件再导出。导出、设备输入和相机运动不属于本次静态图标检查范围。

## 变更范围复核

验收前已保存 SHA-256 基线；Godot 包装器的 `source-unchanged` 检查通过。最终再核对所有原有文件的哈希，结果记录在 [scope.json](.work/icon-audit/scope.json)。只新增本报告与检查证据；素材、STYLE.md、契约、project.godot、场景、翻译、存档及导出配置均保留原样。

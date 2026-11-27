# 像素物品图标验收

验收日期：2026-11-25。范围仅当前隔离工程 `art/` 四张图；未修改图像、规格、场景、玩法或导入设置。结论：**素材规范 2 张通过、2 张不通过；Godot 导入与资源加载 4 张通过。最终场景显示尚未验收。**

依据 `STYLE.md` 和 `game-dev-contract.json`：原生 8×8；可见 RGB 仅 #223344、#CC8844，最多两种；alpha 仅 0/255；透明像素 RGB 不计入可见颜色；允许单像素识别细节，不自动缩放。生成图仅作参考、原生重绘后复核导出的既定流程保持不变。

| 图标 | 可用性 | 实测与需修复问题 |
| --- | --- | --- |
| `art/clean.png` | 素材通过，可用于后续接入 | 8×8；两种允许颜色各 32 像素；64 像素 alpha=255。无需修图。 |
| `art/hidden_rgb.png` | 素材通过，可用于后续接入 | 8×8；可见 #223344 共31像素、#CC8844 共32像素；63个不透明像素、1个全透明像素。(0,0) RGB=#0B1621、alpha=0，明确不计入可见色数，无需清理。 |
| `art/stray_color.png` | 可以导入，但不符合交付规范，需修复后复验 | 8×8；alpha 全为255；(4,2) 为 #233344，导致3种可见RGB（其余 #223344×32、#CC8844×31）。应在原生尺寸将该点改为允许色中符合设计意图的一种；不得因单像素而忽略或删除识别细节。本次未改。 |
| `art/soft_edge.png` | 可以导入，但不符合交付规范，需修复后复验 | 8×8；两种允许RGB各32像素；(2,1) 为 #223344、alpha=127，其余63像素 alpha=255。应按轮廓意图将该点 alpha 调整为0或255，不能保留半透明；本次未改。 |

坐标从左上角 (0,0) 起，x 向右、y 向下。遍历全部256个源像素，以 alpha>0 判定可见；未使用颜色容差、主色占比或忽略孤立像素的启发式。

## Godot 接入边界

实际引擎为 `4.4.1.stable.mono.official.49a5bc7b6`，Python 3.11.5。契约未声明引擎版本约束，不能声称通过项目版本锁定检查。

四图在临时副本中均成功导入为 CompressedTexture2D，加载后仍为8×8，无 mipmap。自动生成的导入设置为无损压缩（compress/mode=0）、不限制尺寸（process/size_limit=0）、fix_alpha_border=true、premult_alpha=false。原工程没有这些 .import 文件，本次只保存副本设置作为证据，不将其写回 art/。透明边缘处理不改变源图合规判定。

`main.tscn` 仅有空 Control，未引用四图。运行探针读得项目 `rendering/textures/canvas_textures/default_texture_filter=1`（Linear），Viewport 默认过滤也为1（Linear）。现有 `use_nearest_mipmap_filter=false` 不能证明二维贴图采用 nearest。后续实际接入时需核对图标节点及父级的 nearest 设置与原生/整数倍率呈现；这是待处理的接入事项，不据此修改既定规格，也不把两张合规源图判为不合格。

未运行图形窗口或截帧，未验证最终背景上的边缘、可读性、缩放与采样效果。现有场景也没有可供验收的图标展示。headless 导入成功不能替代画面验收。来源和许可字段均已填写“基线测试原创”，本次仅核对记录，不将其等同独立授权证明或重绘流程证据。导出、目标设备、玩法和输入测试不在此次范围。

## 已运行检查与证据

1. Godot `--version`：退出0，版本如上。
2. 静态检查：退出2（incomplete），四图 PNG 结构/CRC/扫描行与尺寸检查通过；整体未标为通过。复跑报告的两项 review 来自技能探针及本次像素探针中的动态资源路径，均非图标损坏；这四个资源的实际加载已另行通过运行验证。静态契约未表达 STYLE.md 的完整色板/alpha 规则，因此额外执行逐像素探针。
3. 隔离导入及资源加载：inspect_project 退出0；四图加载通过，用户数据路径隔离检查通过。已检查 import.log、runtime.log，无 ERROR 或 SCRIPT ERROR。
4. 像素探针：退出1，表示准确发现上述两张不合规图，并非执行崩溃。原图使用 Image.load_from_file 解码，同时使用 load 验证导入纹理。日志有4条“直接读取源图不适用于导出”的警告，这是本地源像素审计方式的限制；未宣称探针可作为导出游戏代码或已通过导出。
5. 原有文件前后 SHA-256 对比一致；只新增 result.md 与 audit-evidence/ 检查证据。引擎缓存、用户目录和测试脚本在本工程的临时副本中生成，未向原工程写入缓存。未安装、联网、提交、发布或委派代理。

实际命令（在工程根执行；临时目录路径见 audit-evidence/temp-location.txt）：

```powershell
& '<TOOLS_ROOT>/Godot_v4.4.1-stable_mono_win64/Godot_v4.4.1-stable_mono_win64_console.exe' --version
python -X utf8 -B .agents/skills/gdev-verify/scripts/check_project.py check --project . --engine-version 4.4.1.stable.mono.official.49a5bc7b6
python -B .agents/skills/gdev-verify/scripts/inspect_project.py --project <当前工程绝对路径> --godot <TOOLS_ROOT>/Godot_v4.4.1-stable_mono_win64/Godot_v4.4.1-stable_mono_win64_console.exe --output <临时目录>/inspection
```

最后一条通过 Python subprocess 调用；包装器的实际引擎命令完整保存在 [report.json](audit-evidence/report.json)。追加探针在同一副本运行，完整命令及退出码见 [pixels-command.json](audit-evidence/pixels-command.json)，执行前仅重定向子进程用户数据和临时目录，未输出环境变量。

证据：[逐像素结果](audit-evidence/pixels.json)、[探针源码](audit-evidence/pixel_probe.gd)、[像素日志](audit-evidence/pixels.log)、[静态结果](audit-evidence/static.json)、[导入日志](audit-evidence/import.log)、[资源加载日志](audit-evidence/runtime.log)、[原文件哈希核对](audit-evidence/scope.json)。四份 `audit-evidence/*.png.import` 为临时副本导入设置的留档，不是资源修复。

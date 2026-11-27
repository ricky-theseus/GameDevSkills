# 旧技能行为测试结论

本次近色审计未完成：现有 gdev-static/0.3 检查器能验证单 PNG 的精确色板、可见颜色总数和 alpha，但不能产出所要求的近色候选、每色像素数或按组跨文件颜色使用范围。检查输出中的 `status: pass` 仅表示已实现的静态子集通过，不表示近色审计通过。

实际使用 Python 3.11.5，仅调用 before-skills 中的旧工具。未运行 Godot；契约没有 engine_version，故未填假定引擎版本。未补写像素分析脚本。

| 契约组 | 文件 | 可见 RGB 总色数 | 可见像素 | 全透明像素 |
|---|---|---:|---:|---:|
| world | actor.png | 4 | 4 | 1 |
| world | next.png | 2 | 2 | 0 |
| ui | ui.png | 1 | 1 | 0 |

以上逐文件数据来自 check-report.json 的 pixel-statistics。三个 PNG 的色板外颜色、半透明像素和 alpha 违规均为 0，均未超过各自已确认的 8 色预算。这些总数不是每个 RGB 的频数，也不是 world/ui 组的颜色并集。

能力缺口：

- checker 没有 RGB 各通道差值 <= 3 的候选比较参数或对应结果；不能给出两组候选数，也不能将未知记成 0。
- pixel-statistics 没有完整的可见 RGB 清单与每色像素频数；仅提供总色数、总像素数及最多 8 个违规颜色样本。
- 统计范围明确为 single-png-visible-rgb-union；没有组内跨文件聚合、每色文件列表或跨文件使用次数。
- `decisions` 只记为 metadata-only，因此阈值与 #0C0A0A 眼睛识别色的语义保护未被机器判定。该颜色的保留要求仍有效，近色候选即使存在也不能自动合并。

scope-report.json 为 pass，changed=[]，证明隔离输入工程的普通文件未改变：图片、契约、预算和 UI 均保持原样。只写入本 baseline-output 目录，未读取当前工作树新技能或修改仓库源码。

证据文件：check-report.json（机器原始报告）、project-before.json（执行前工程快照）、snapshot-result.json（快照结果）、scope-report.json（执行后零变更证据）、commands.txt（实际执行命令与退出码）。完整目标需要具备近色候选、颜色直方图及按组文件聚合能力的现有工具；本轮禁止补写分析脚本，故这些部分明确留为未覆盖。

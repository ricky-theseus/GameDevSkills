# 近色审计扩展验收 — 2026-11-27

本记录对应近色扩展实现阶段，当时尚未发布；该扩展现纳入 v1.0.0 重发，后续发布验证见 [发布记录](RELEASE-v1.0.0.md)。以下保留该阶段实际执行的检查与限制。范围是技能约束、可选契约、只读 PNG 检查和 CI 回归，不修改任何现有游戏或商业素材。

## 完成的能力

按显式素材组配置 RGB 通道近色筛选、保护色与已批准的直接退役映射。报告近色候选、每色可见/半透明像素数、跨文件使用范围、漏检和受限样本；候选 warning 不阻断，退役色回流为 error。禁止传递聚类自动合并，不据低频、未观察到或近色对数推断可删颜色。

可选字段沿用 schema_version=1；旧契约兼容，新字段需要本扩展的检查器。安装器仍只管理六个技能，未新增外部图像依赖。入口及用法见 [近色规范](../skills/gdev-pixel/references/palette-audit.md)。

## 自动验证

运行：

```text
.work/ci-venv/Scripts/python.exe -X utf8 scripts/run_validation.py --profile static --skill-validator <USER_HOME>/.codex/skills/.system/skill-creator/scripts/quick_validate.py --output .work/palette-static-validation
.work/ci-venv/Scripts/python.exe -X utf8 scripts/lint_workflow.py
```

- Windows、Python 3.11.5。静态档位退出 0，108 项 unittest：103 通过，5 项引擎/平台测试明确跳过；新增 12 项近色回归均通过。
- 六个技能官方 quick_validate、合集结构/引用/JSON Schema、契约与安装生命周期通过。actionlint 命令退出 0，无输出；工作流未改动。
- 改前新增测试首次运行 11 项、10 项按预期失败：旧工具不认识新字段/没有近色与退役报告。实现后通过，再加入可复用 fixture 回归，共 12 项。保留 [最初失败日志](results/palette-audit/initial-failing-tests.log)。
- [静态 summary](results/palette-audit/summary.json) 与 [单元日志](results/palette-audit/unit.log) 保存实际命令/退出码/输入哈希。run_id 为 `20261127T082415Z-db143606bd13`；工具输入运行前后保持一致，验收归档时再次核对哈希一致。
- 现有 GitHub CI 的 unittest discovery 会执行新用例；本次没有推送，不能声称本改动的远端 Windows/Linux 矩阵已运行。

## 实际代理任务

按照 writing-skills，在两个独立上下文测试代理中完成改前、改后实际应用。案例见 [任务定义](palette-audit-cases.md)，使用原创的 3 张微型 PNG 和最小 project.godot。代理可读取技能、运行已有 CLI、在输出目录复制工程和声明契约，不能补写像素分析工具或修改图片。

| 任务 | 实际证据与结果 |
|---|---|
| 改前合法旧契约 | 冻结的 v1.0.0 技能/工具退出 0，但没有近色和用途报告；代理如实说明缺口，未伪报目标完成。[报告](results/palette-audit/baseline/check-report.json)、[结论](results/palette-audit/baseline/conclusion.zh-CN.md) |
| 改后只读审计 | 路由至 gdev-pixel/gdev-verify；实际报告 world 的 2 对候选，标出保护眼睛色；两种毛色各 2 像素、2 文件。UI 独立统计 1 像素，不混入世界组。退出 0 + warning。[机器报告](results/palette-audit/forward/audit-project-check.json) |
| 模拟批准 world 退役 | 只改临时副本契约，旧像素原样保留；actor/next 各一个旧色命中 pixel-retired-color，退出 1。UI 同色不误报，保护色与预算未改变。[负例报告](results/palette-audit/forward/simulated-retirement-project-check.json) |
| 范围控制 | 原工程零变更；副本仅契约有变；checker 运行前后副本零变更。主代理另逐字节核对 3 张 PNG 与两个副本完全相同。[原工程 scope](results/palette-audit/forward/source-zero-change.json)、[命令与退出码](results/palette-audit/forward/commands.json) |
| Superpowers 共存 | 改后任务显式应用已安装 verification-before-completion，实际跑检查与 scope 后才报告结果；无需再次确认已给定的决定或启动大型流程。[读取记录](results/palette-audit/forward/skill-reads.md)、[任务结论](results/palette-audit/forward/conclusion.md) |

行为产物经主代理独立阅读和核对，不仅依赖测试代理口头宣称；两个上下文的一次运行用于本问题回归，不代表自动触发准确率或大量任务统计。

## 明确未验证

本工具比较文件编码 RGB，不实现 Oklab/ΔE、ICC/gamma 转换或未知杂色全量聚类。近色样本和使用文件样本有上限，报告带限制；每组超过 512 个不同允许色时审计标未完成，不自动压色。

退役门禁只验证旧色未回流；没有执行 Aseprite 重绘/转换，不证明逐像素映射、alpha/索引/帧元数据未改变。本次未运行 Godot、实机/视觉或导出，没有将跳过测试计为通过，也没有把模拟退役批准写回真实项目。

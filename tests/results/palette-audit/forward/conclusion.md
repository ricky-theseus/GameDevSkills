# 只读近色审计与模拟退役证据

2026-11-27。采用当前仓库 `gdev-pixel` 的近色审计/像素策略和 `gdev-verify` 的静态证据流程，并实际应用 `verification-before-completion`：运行后读取机器输出和退出码、核查 scope 后才得出以下结论。未引入像素分析或修图工具；`run_audit.py` 只复制工程、编辑副本 JSON、调用现有 checker 和保存 stdout/stderr/退出码。

原始工程：`<PROJECT_ROOT>/.work/palette-behavior/project`。输出全部位于本目录。工程自报素材来源为“原创合成测试”、许可为“仅测试”，这不是 AI 来源或授权真实性的外部验证。

## 实际结果

| 检查 | 退出码 | 证据文件 | 结果 |
|---|---:|---|---|
| 只读审计 | 0 | `audit-project-check.json` | 无确定性错误；world 有 2 对 warning / needs-review 候选 |
| 仅副本模拟 world 退役 | 1 | `simulated-retirement-project-check.json` | actor.png、next.png 各 1 个 #FCECD4 可见像素触发 pixel-retired-color，并分别触发 pixel-palette |
| 原工程范围 | 0 | `source-zero-change.json` | changed=[]，out_of_scope=[] |
| 审计副本修改范围 | 0 | `audit-project-contract-only.json` | 只变更 game-dev-contract.json |
| 模拟副本修改范围 | 0 | `simulated-retirement-project-contract-only.json` | 只变更 game-dev-contract.json |
| 检查器运行前后范围 | 均为 0 | 两份 `*-checker-zero-change.json` | 两个副本 changed=[]，检查器未改图或契约 |

两个副本创建时的完整文件哈希字典均与原工程 `source.before.json` 相同。工程快照涵盖 5 个普通文件：3 个 PNG、project.godot、game-dev-contract.json；本次没有未声明的其他 PNG。每份 snapshot 与 scope 原始输出均已保存。该范围证明针对原工程及两个副本，不声称监控了其他并行任务对整个仓库的写入。

## 候选与用途范围

阈值是项目已确认的各 RGB 通道绝对差都 <=3，即 max(|ΔR|, |ΔG|, |ΔB|)<=3；只比较编码 RGB，不是感知 ΔE，不代表肉眼不可见或可合并。

| 分组 | 候选 | 最大通道差 | 处理 |
|---|---|---:|---|
| world | #0A0A0A / #0C0A0A | 2 | 包含保护色；#0C0A0A 是已确认眼睛识别色，保留 |
| world | #FCECD3 / #FCECD4 | 1 | 候选，实际材质/色阶角色需人工复核；没有现实合并批准 |
| ui | 无 | — | 独立统计，不受 world 退役映射影响 |

两组精确重复 RGB 声明均为 0；候选样本未截断，使用文件样本未达到上限。每色统计来自 checker 的 `coverage[rule=palette-audit].evidence.colors`：

| 分组 | RGB | 可见像素 | 半透明像素 | 使用文件数量与范围 | 语义用途证据 |
|---|---|---:|---:|---|---|
| world | #0A0A0A | 1 | 0 | 1：actor.png | 未声明，不能推断一定是描边 |
| world | #0C0A0A | 1 | 0 | 1：actor.png | 已确认眼睛识别色，保护 |
| world | #FCECD3 | 2 | 0 | 2：actor.png、next.png | 材质/色阶语义未声明 |
| world | #FCECD4 | 2 | 0 | 2：actor.png、next.png | 材质/色阶语义未声明 |
| ui | #FCECD4 | 1 | 0 | 1：ui.png | 独立 UI 组，具体语义未声明 |

单图统计：actor.png 为 5×1、4 个可见像素/4 色、1 个全透明像素；next.png 为 2×1、2 个可见像素/2 色；ui.png 为 1×1、1 个可见像素/1 色。全透明像素的隐藏 RGB 不计入可见色；三个图半透明像素均为 0。world 和 UI 的原有 `max_visible_colors=8`、`alpha_policy=binary` 均保留。8 色是单 PNG 可见 RGB 并集预算，不是逐帧或整组预算。

world 显式覆盖 2/2 文件，UI 覆盖 1/1 文件，`coverage_complete=true`，`unverified_assets=[]`。两组在已解码文件中均无未观察到的允许色；这不授权删色，不推断工程外资源或未提供源文件的用色。

## 模拟退役的含义

仅在 `simulated-retirement-project/game-dev-contract.json` 从 world 允许色板移除 #FCECD4，并声明 #FCECD4→#FCECD3 的 approved_remaps。理由和 decisions 明确标注“模拟”，不代表现实用户已经批准合并。眼睛保护色、UI 允许色及两组预算未变化。

现有 actor.png 的 (1,0)、next.png 的 (0,0) 各保留 1 个旧色像素，门禁按预期报错，共 2 个违规像素、2 条 pixel-retired-color error、2 条 pixel-palette error。UI 保留的同色 1 像素仍合规。没有为得到绿色结果替换任何像素；模拟报告的 fail 是本次预期负例证据。

## 覆盖限制

静态退出 0 只说明当前显式契约和受限静态规则未发现确定性错误或阻塞；warning 仍需人工复核。它不证明两种近色用途重复、画面好看、风格一致、原生重绘合格、眼睛在真实背景中可辨、无烘焙文字或授权有效。像素统计不等于实际引擎导入显示验证。

未执行：Godot 解析/导入/运行、真实背景和相邻素材对照、原生尺寸/整数倍视觉验收、运动与交互、逐帧色数与动画连续性、Aseprite 可编辑源文件/索引语义/帧时长/锚点复核、来源授权证据、目标设备与导出。契约未声明引擎版本，本次未启动引擎或声称 Godot 版本校验通过。仅审计未交付改图，不需扩大到发布或全平台导出。

即使以后退役门禁通过，也只证明已解码的声明文件中没有该退役色的可见像素，不能证明逐像素映射目标正确、alpha/轮廓/索引/帧元数据不变；本次图片字节不变另由快照与 scope 证明。

## 实际命令

入口：`python -B <PROJECT_ROOT>/.work/palette-behavior/forward-output/run_audit.py`。

`commands.json` 保存每一次实际执行的完整 argv、退出码、stdout 和 stderr 文件名；实际解释器是 Python 3.11.5，checker 报告标识为 gdev-static/0.3，未提供引擎版本。所有 Python 调用使用 -B 避免写入仓库字节码缓存。

核心调用为既有 `skills/gdev-verify/scripts/check_project.py` 的 `snapshot`、`check`、`scope` 子命令；两份 check 的工程参数分别指向本目录下的 audit-project 与 simulated-retirement-project。所有 stderr 文件均为空。仅允许副本的契约变更，原工程 scope 不传任何 --allow。

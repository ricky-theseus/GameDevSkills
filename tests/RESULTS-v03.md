# 0.3 美术与游戏 UI 验证记录

实施与验证：2026-11-25 至 2026-11-26。独立技能库验证；没有安装用户级技能、修改参考游戏、复制商业素材、提交或发布。

## 已实现的范围

- 六技能保持标准入口和渐进加载，合集版本 0.3.0；可安装资料增加原生重绘管线、风格基准/分组、生成任务与 UI 简报。
- 像素策略按组命名，按单 PNG 的可见 RGB 并集检查颜色预算、色板和 alpha。支持范围与不支持时的 incomplete 结果见 [像素检查说明](../skills/gdev-pixel/references/palette-checks.md)。旧契约不强制迁移。
- UI 规则优先成套皮肤和组件、保持真实可翻译文本、按玩家决策组织信息、区分机制与风味。代码布局允许，已确认例外持续有效；不使用字数或关键词黑名单裁定文案。
- 静态单测和原创 UI 工程接入现有 CI。CI 不调用付费生成或自动减色，不自动放宽契约；原生重绘和视觉质量不能由机械结果替代。

## 格式与静态工具

- 本机官方 skill-creator `quick_validate.py`：六个技能均通过。
- `validate_collection.py`：元数据、内部链接和 Schema 通过。
- `lint_workflow.py`：通过。
- 完整单元测试收集 96 项：91 通过、5 跳过。Windows 跳过未设 GODOT_BIN 的真实引擎项和符号链接权限；Linux 跳过真实引擎项与 Windows 专项。引擎/UI 另在下表运行，不把跳过列为通过。最新静态全套：[summary.json](results/v03/v03-static-20261126/summary.json)。
- 新增像素测试 24 项全部通过：隐藏 RGB、全透明图、alpha 独立约束、不同色板子集、图集颜色并集、RGB/索引/tRNS、全部行过滤器、损坏数据、不支持格式/像素上限、错引用、旧契约兼容及项目级技能发现边界。

## 实际宿主任务

基线是真实 Codex CLI 执行原始任务，有文件产物、独立引擎探针和范围哈希，不是格式校验。完整基线见 [summary.json](results/v03/baseline/summary.json)。

- 旧 UI 技能会复用 kit、保留双语文本，但初始屏幕新增“选择这瓶药剂，或返回。”。
- 新规则首轮仍生成“请选择药剂。”，因此保留失败证据并补充正向构成：名称、决策信息、动作；空状态栏默认继续空/隐藏，有结果或阻塞才显示。复测沿用同一 prompt，不修补宿主产物伪造通过。
- 旧像素案例已正确识别两好两坏，靠宿主临时编写引擎探针补足检查。新版提供共享检查能力；不能声称旧版必然识别失败。
- 独立回归中的隐式像素触发、非游戏负例及真实会话恢复后的单文案小修均通过：[宿主报告](results/v03/host-regression/report.json)。保存/发布/视口未改，小修没有扩大范围。

2026-11-26 最终同题 UI 和共存案例均完成真实产物。主代理读取脚本、场景、Theme、译文与新文件，独立复制到隔离目录运行 Godot 4.4.1 标准版探针：原套件实际生效、真实文本、双语机制值 12、初始状态为空、初始焦点均通过；独立导入和探针退出 0 且无引擎错误。查看中文初始截图，只有名称、机制和动作，没有重复操作提示。药剂数据、原图、存档、工程及发布设置哈希保持。

共存案例有实际读取 gdev-ui、Superpowers verification-before-completion、impeccable 及相关方法的事件。像素案例正确区分合法/隐藏 RGB/色板越界/alpha 错误；缺工具案例正确继承基准和 FX 例外，仅交付计划。结论与证据边界见 [行为评审](results/v03/behavior-assessment.json)、[最终宿主记录](results/v03/with-skills-final/report.json)、[独立 UI 检查](results/v03/independent-host/ui/checks.json)和[共存检查](results/v03/independent-host/coexist/checks.json)。

宿主沙箱内的模型自检报告保留证书存储、缓存写权限等错误，没有称为全洁净运行；上面的独立检查补足其导入/初始界面证据。此前复测遭遇 429，以及一次会话中断，均未算通过。首次失败产物、429 日志和最终产物分别保存。单次前后样本受到模型随机性及宿主默认模型变化影响，不能把改善全部归因于某一句规则。

## 引擎、CI 与原始失败

以下为本地 release profile；每次均验证来源哈希未变化。四份最终报告的源码摘要一致：`1e08a25dd58f00916e6c038dee57cd3ef452cedfff77230d8e1ddc7e4ba111cf`。

| 环境 | 最终结果 | 证据 |
|---|---|---|
| WSL Linux / Godot 4.4.1 | 引擎、UI、变异、导出和包启动通过；未请求渲染 | [报告](results/v03/linux-4.4.1/summary.json) |
| WSL Linux / Godot 4.5.1 | 引擎、UI、变异、导出和包启动通过；未请求渲染 | [报告](results/v03/linux-4.5.1/summary.json) |
| Windows / Godot 4.4.1 | release 全套及桌面渲染通过 | [报告](results/v03/v03-windows-4.4.1-20261126/summary.json) |
| Windows / Godot 4.5.1 | release 全套复核通过；渲染有同源码独立证据 | [复核报告](results/v03/v03-windows-4.5.1-recheck/summary.json) |

UI fixture 每版执行 112 项行为断言和 5 种变异：移除 Theme、图片替代文本控件、错误翻译 key、错误机制数值、错误初始焦点。各变异必须触发指定断言，解析失败不能冒充检出。en/de 字形、文本尺寸与焦点另经现有 runtime.ui 探针检查。主代理实际查看最终源码的 Windows 4.5.1 英/德截图：长德文正确换行，未见遮挡；这是 AI 视觉复核，不是用户审美确认。截图：[英文](results/v03/v03-windows-4.5.1-20261126/ui-kit/en.png)、[德文](results/v03/v03-windows-4.5.1-20261126/ui-kit/de.png)。

保留两类失败，未调整门禁掩盖：

- 2026-11-25 Windows 编辑器导入有 FreeType 空字体/内存分配错误；原因未确认。最终 fixture 使用内置字体和足够布局空间，Linux 及次日 Windows 验证通过；不据此推断此前必然是字体资源或内存不足。
- 2026-11-26 Windows 4.5.1 首轮的一项安装生命周期测试失败，导致 [整轮报告仍为 fail](results/v03/v03-windows-4.5.1-20261126/summary.json)，尽管引擎/渲染/导出项通过。独立安装生命周期、完整静态测试和新目录 release 复核均通过；未修改安装逻辑或断言。首次日志未带管理器错误详情，因此没有臆断失败原因或宣称已修复根因。

[独立审查](results/v03/independent-review.md)未发现需要额外修复的有证据代码缺陷；其审查时点与未完成项照实保留。本轮没有引入自动发布、付费生图、自动减色或自动更改项目规则的 CI 步骤。

## 适用边界与安装清单

这次未调用实际图片生成、LoRA 训练或 Aseprite 原生绘制/再导出；缺工具案例只验证任务规划与如实报告，不能代表生成美术质量。UI 自动化覆盖声明的节点、输入事件注入和 en/de；不等同 CJK、RTL、实机输入或整体审美认证。单次模型案例不代表未来每次都能遵守，仍须保留项目验收。

云端 GitHub Actions 尚未运行（仓库没有 remote）；本地证据不能代替云端门禁。历史 0.2 Linux/Windows 矩阵见 [前版报告](RESULTS-v02.md)，不自动外推为新版已测。

本次用户级操作仅生成 [安装预览](results/v03/install-preview.json)：目标 `C:\Users\rick\.agents\skills`，六目录为 gdev-task、gdev-godot、gdev-assets、gdev-pixel、gdev-ui、gdev-verify，以及本合集自己的清单/锁。未实际安装；管理工具拒绝覆盖同名无归属目录、修改后的已安装文件或其他技能。

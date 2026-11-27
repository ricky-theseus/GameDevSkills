# 1.0.0 发布验证

## 当前重发验收 — 2026-11-27

本次以当前近色审计扩展重发，并清理公开路径、会话和本机集成配置。旧 Git 历史按作者要求保留，原始记录备份在本机忽略目录；不修改既有游戏、商业素材或用户级技能安装。

- 117 项单元测试：112 通过、5 按环境条件跳过。新增 9 项隐私回归及此前 12 项近色审计测试均通过；未配置引擎的单元项仍单列跳过。
- 六个官方 skill-creator 格式检查、合集规则、actionlint、公开文件扫描通过。
- Windows / Godot 4.5.1 release profile 通过：隔离导入、运行、美术接入、技能产物与共存、修复案例、工程约束、UI 正反例、共享状态变异、导出及包启动。源码前后哈希一致；未请求桌面截图。
- 使用实际发布回归输出运行证据导出，167 份文字/PNG 副本通过隐私检查，原始文件未改动；公开保留 14 份精选日志/报告及导出清单。
- 新增提交/附注标签身份与 ZIP 门禁。远端五个 CI job、标签及发布附件以对应的实际运行和下载结果为准，不能用本地结果代替。

[本次本地通过记录](results/v1.0.0-reissue/reissue-evidence-input/final/summary.json)、[单元日志](results/v1.0.0-reissue/reissue-evidence-input/final/unit.log)、[脱敏清单](results/v1.0.0-reissue/publication.json)。

首轮 117 项中两项 Git 测试失败，原因是已有安装器测试清空环境后，Windows 恢复时丢失了空 Git 配置值。改为模拟读取映射后，完整发布回归通过；[首轮失败](results/v1.0.0-reissue/reissue-evidence-input/first-run/summary.json)保留，不改写为通过。

当前近色能力的真实任务及 Superpowers 共存见[近色验收](RESULTS-palette-audit.md)。本次重发不重新生成美术或绘制素材，不扩大模型触发率、视觉质量或目标硬件性能的适用范围。发布与同名标签刷新见[公开发布说明](../docs/PUBLICATION.md)。

## 首次发布历史记录

日期：2026-11-27。发布对象：`ricky-theseus/GameDevSkills`，标签 `v1.0.0`。

本次统一六个技能与安装器的版本标识，保留契约 schema_version=1。技能行为范围沿用 0.3，未引入上轮调研中的未来能力。

## 本地预发布检查

- 官方 skill-creator 校验：六个技能通过；合集元数据、引用和 Schema 校验通过。
- actionlint 工作流检查通过。
- 单元测试 96 项：91 通过、5 跳过；未配置 GODOT_BIN 的引擎项及当前 Windows 无符号链接权限项不计为通过。
- Windows / Godot 4.5.1 release profile：隔离导入、运行、技能产物与共存、工程约束、UI 正反例、共享状态变异、本平台导出和包启动通过；未请求桌面截图。
- 六个技能及安装器版本均为 1.0.0；原始会话、包含缓存的 diff、工具链与二进制缓存不提交。

结构化记录见 [local-release.json](results/v1.0.0/local-release.json)。这是提交前工作区的实测，不替代远端 Git 检出的验证。

## GitHub Actions

[发布仓库工作流](https://github.com/ricky-theseus/GameDevSkills/actions/workflows/ci.yml) 验证静态工具与 Windows/Linux × Godot 4.4.1/4.5.1 共五个 job。以 `v1.0.0` 指向提交的实际运行状态为准；历史失败不删除，不用本地结果代替云端通过。发布流程在分支检查通过后创建标签。

源代码按 LF 检出，历史测试证据为脱敏公开副本，原始字节仅保留本机；不同环境的来源哈希应以各自报告为准。

历史行为与视觉证据见 [0.3 验收](RESULTS-v03.md)。本次不重新调用生成模型或执行 Aseprite 原生绘制，不据发布标签扩大引擎、语言、平台及美术质量的适用范围。

## 首次云端运行发现的问题

[首次运行 45944045250](https://github.com/ricky-theseus/GameDevSkills/actions/runs/45944045250)：静态与两个 Windows job 通过；两个 Linux job 在渲染步骤失败。4.5.1 的引擎日志显示 ALSA 无法找到声卡，随后回退 Dummy；虽然生成截图并退出 0，错误日志仍被正确判为失败。

工作流为 Linux 图形步骤设置临时 ALSA 空设备，保留 Xvfb、截图断言和 ERROR 检查。配置仅作用于 CI 进程，不写用户音频设置；不据此声称音频硬件验证通过。修正后的结果以标签对应提交的 GitHub Actions 为准。原始诊断节选见 [Linux 渲染日志](results/v1.0.0/first-linux-render.log)。

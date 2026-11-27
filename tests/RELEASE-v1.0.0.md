# 1.0.0 发布验证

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

源代码按 LF 检出，历史测试证据保留原始字节；不同环境的来源哈希应以各自报告为准。

历史行为与视觉证据见 [0.3 验收](RESULTS-v03.md)。本次不重新调用生成模型或执行 Aseprite 原生绘制，不据发布标签扩大引擎、语言、平台及美术质量的适用范围。

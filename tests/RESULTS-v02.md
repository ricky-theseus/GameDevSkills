# GameDevSkills 0.2 验收（2026-11-25）

本轮在独立技能仓库完成实现、反例、独立审查和真实宿主测试；不修改参考游戏、不复制商业素材、不执行用户级安装。GitHub 仓库没有 remote，**云端 CI 与分支保护未运行/未启用**。

## 交付与标准

六技能保留明确职责，增加标准产品元数据和版本；本机官方 skill-creator quick_validate 六项通过，独立 Agent Skills/引用/Schema 检查通过。顶层 compatibility 在公开标准中合法，但本机旧校验器不接受，因此置于 metadata 与正文，保持实际安装环境兼容。

CI 文件、actionlint、固定 action SHA、依赖及官方引擎/模板校验和、静态/引擎/release档位、失败工件、来源哈希绑定、安装生命周期测试均已实现。完整规则映射见 [差距闭环](../docs/COVERAGE-v02.md)，使用方式见 [CI 说明](../docs/CI.md)。

## 已执行的最终矩阵

统一源码集合 SHA-256：`ec6c75b5a4b2c305ba38767807a01d18785527beee3805cf7254adb4d6cb830c`。每份 summary 逐文件列出哈希，确认运行期间源文件未变；环境、命令、引擎/模板哈希和真实日志随报告归档。

| 平台/引擎 | 最新结果与证据 | 覆盖 |
|---|---|---|
| Windows / 4.4.1 标准版 | [通过](results/v02/windows-4.4.1-release/summary.json) | 格式、单测、干净导入、工程回归、故障识别、Windows导出与包启动 |
| Windows / 4.5.1 标准版 | [通过](results/v02/windows-4.5.1-release/summary.json) | 上述检查、真实窗口渲染、PNG截图 |
| Linux WSL2 / 4.4.1 标准版 | [通过](results/v02/linux-4.4.1-serial/summary.json) | 单测、干净导入、工程回归、故障识别、Linux导出与包启动 |
| Linux WSL2 / 4.5.1 标准版 | [通过](results/v02/linux-4.5.1-serial/summary.json) | 单测、干净导入、工程回归、故障识别、Linux导出与包启动 |

Windows 使用 Python 3.11.5；Linux 使用现有 Python 3.12.3 和同一份带哈希的开发依赖。WSL 缺 pip/venv 包时使用仓库内虚拟环境及校验过的 pip wheel 引导，没有改动系统 Python 包。GitHub 工作流指定 Python 3.11、Ubuntu 24.04/Windows 2022；本地 WSL 不是 GitHub runner 的替代证明。

最终单测收集 71 项，67 项通过、4 项明确跳过。Windows 跳过无权限符号链接与未指定 GODOT_BIN 的真实引擎子测试；Linux 跳过 Windows 专项和同样的引擎子测试。引擎行为在矩阵步骤及下列真实专项中另行运行，不能把跳过计为通过。

## 真实行为与错误识别

- Reward工程：17项运行断言；资源实际导入；with-skills工程56项；修复工程17项；共存场景11项。共享状态变异必须命中预期失败断言，解析失败不算检出。
- Engineering工程：资源导入、局部过滤/缩放、嵌套Resource、取消await、损坏存档回退、版本迁移、相机采样、双语言长文案/焦点/字形及预算。4.4.1与4.5.1 Mono各10个真实错误变体均命中预期规则。最后的三帧修复后，4.5.1完整重跑正常、慢首帧和10种变异；4.4.1另跑慢首帧正例与慢首帧下的相机错误反例，仍正确区分。见 [专项说明](results/v02/v02-runtime-report.md) 与 `three-frames-*` 证据。
- 契约/PNG/PO/依赖反例：原审计坏pixel、截断PNG已被拒绝；新增CRC/尺寸/帧/导入/翻译/依赖等边界。独立审查复现的跨行preload、无空行fuzzy、错误引擎版本已修复，复核原反例准确失败。
- 实际Codex宿主：六组增量案例满足验收——显式注入、自然像素隐式选择、Office同词负例、Superpowers主宿主共存、真实exec/resume两轮决定保持、明确文件读取。不是模型自述计分；依据成功工具事件、匹配的原生技能注入正文哈希和前后文件差异。见 [最终汇总](results/v02/v02-host-final-assessment.json) 与 [宿主报告](results/v02/v02-host-report.md)。

宿主案例是分次执行，不是盲测。旧案例副本与最终源码的差异有记录：六个入口正文未改，仅兼容元数据迁移；运行工具修复另由引擎/单测验收，宿主案例未执行这些工具。旧显式ephemeral观察缺口没有覆盖，追加持久化案例才取得原生注入证据。原始JSONL在本机 `.work/v02-host-*` 保留；仓库归档报告、命令、哈希、差异与产物，避免发布未人工审查的完整模型日志。

## 保留失败记录与实际限制

早期集成真实失败没有删除：共享状态变体漏导入、缓存junction、安装路径别名、PO标记丢失、跨行引用、版本绕过、首帧不足。修复探针为固定3次process_frame后再等60ms，不使用不断重试至通过；慢首帧仍能检出真实相机错误。

WSL 挂载盘首轮单测因I/O超过180秒，切到Linux文件系统后通过；后续并发WSL出现整机异常重启、无完整summary的运行不计通过。最终用持久临时目录串行运行。先前Linux 4.5.1渲染与截图步骤执行过，但整次报告因相机检查失败；最新Linux矩阵只承诺headless行为与导出。Windows最终渲染通过，截图已经人工查看，示例中文按钮可辨认；这不代表完整中文字库覆盖、所有窗口尺寸或像素运动验证。

未验证：GitHub云端/Xvfb job、物理键鼠/手柄/触摸、目标低配设备性能、长时间稳定性、完整中文/复杂文本排版、真实平台挂起/服务/认证、C#/3D、macOS隔离和移动/主机导出。headless帧间隔包含调度与限帧，MEMORY_STATIC不是进程RSS或显存。参考游戏存档和发布预设没有被迁移或用于测试。

## 用户级安装预览

[预览清单](results/v02/install-preview.json) 的模式为 preview，目标 `C:\Users\rick\.agents\skills`：gdev-task、gdev-godot、gdev-assets、gdev-pixel、gdev-ui、gdev-verify，以及合集自己的管理清单。**尚未安装**。临时目录安装/更新/卸载、冲突保护、异常回滚和其他技能保留已自动测试；普通Python缓存不会被打包或误认为用户源码修改。没有覆盖或删除任何已有用户技能。

# GameDevSkills 0.2 实施计划

> 执行方式：subagent-driven-development；当前会话完成实现、独立审查与集成验证。

**Goal:** 将已确认的差距补成可复跑的技能、项目检查、CI 和行为评测。

**Architecture:** 保留六技能入口，详细规则按需读取。标准格式校验、静态契约、隔离 Godot 检查、合集回归、真实宿主评测分层执行；required/optional/not-applicable 明确区分。

**Tech Stack:** Python 3.10+ 标准库运行工具、Godot 4.x GDScript 探针、GitHub Actions；开发校验依赖固定版本。

**Spec:** `docs/COMPARISON-2026-11-25.md` 与用户本次“全面补齐，特别是CI”。

## 全局边界

- 参考游戏只读；用户级技能仅预览；不提交、推送或发布。此仓库尚无提交/remote，原地处理现有未跟踪交付，避免用空历史worktree丢失源码。
- 已有项目架构、数值、存档、发布设置不变；运行验证先复制到隔离目录。
- 通用原则不固定像素尺寸、视口和Godot版本；CI矩阵是合集验证基线。
- 所有代码注释中文；外部依赖固定版本/提交并核验来源；不下载/执行未验证第三方技能。
- 结果包含规则ID、对象、适用性、证据与工具版本。物理设备/视觉/平台认证未做就不写通过。

## Task 1：严格契约、资源与静态检查

文件：`skills/gdev-verify/scripts/check_project.py`、同目录可选辅助模块、`skills/gdev-task/assets/game-dev-contract.schema.json`、对应契约说明、`tests/test_contract_v2.py` 与必要旧测试修订。

- [x] 使用原审计两个失败输入及真实PNG编写反例，先执行确认旧实现漏报。
- [x] schema_version保留1兼容，新增可选 runtime 键；严格检查pixel、decisions、资源元数据。输出覆盖明细，版本匹配接受显式 `--engine-version`。
- [x] PNG完整结构/CRC/解压边界验证，真实解码仍由引擎确认；资源import设置、帧矩形/时长、翻译PO key/占位符与项目声明的模块依赖边界按需检查。
- [x] 回归缺文件、错误路径、例外边界、元数据缺失、未启用项；无修改被检工程。

## Task 2：Godot运行检查与可靠性fixture

文件：`skills/gdev-verify/scripts/inspect_project.py`、`inspect_runtime.gd`、`tests/fixtures/engineering/`、对应tests与references。

统一可选runtime结构：

```json
{"runtime":{"scenes":["res://main.tscn"],"properties":[{"scene":"res://main.tscn","node":"Sprite2D","property":"texture_filter","expected":1}],"ui":[{"scene":"res://main.tscn","node":"Menu/Button","locales":["en","zh"],"require_focus":true,"require_fit":true,"glyphs":"测试"}],"performance":{"scene":"res://main.tscn","frames":120,"warmup_frames":30,"max_frame_p95_ms":25.0,"max_memory_mb":256.0}}}
```

- [x] wrapper提供 `--project --godot --output [--contract] [--render]`；安全复制无缓存、隔离平台用户目录、绝对日志路径和超时，输出根不在被检工程内。
- [x] 用引擎验证实际资源导入、场景实例、声明的属性、UI字形/布局/焦点、性能预算。headless帧时间仅逻辑回归，不冒充GPU/目标设备性能。
- [x] 原创fixture测试局部像素过滤/比例、移动相机采样、模态焦点与语言、取消异步回调、嵌套Resource、存档损坏与版本迁移（仅隔离测试存档）。提供失败变体。
- [x] 在4.4.1与4.5.1上执行；不适用项目不自动扩展验证。

## Task 3：CI、可重复工具链与导出

文件：`.github/workflows/ci.yml`、`scripts/setup_godot.py`、`scripts/validate_collection.py`、`scripts/run_validation.py`、`requirements-dev.txt`、`tests/test_ci_tools.py`、`docs/CI.md`。

- [x] 用锁定官方release下载/校验引擎及导出模板到指定缓存，不改变用户全局安装；支持Windows/Linux和4.4.1/4.5.1。
- [x] CI检查格式、引用、schema、工具正反例、安装生命周期；引擎矩阵执行运行回归、真实Windows/Linux导出与本机可执行包启动，Linux使用Xvfb做截图。
- [x] actions固定SHA，contents:read、超时、并发取消、失败也上传证据；不含发布与秘密凭据；分层检查可按风险选择，必需项blocked返回非零。
- [x] run_id证据绑定源码/引擎/模板哈希、参数与结果；本机完成同一命令链。remote不存在时报告云端未运行。

## Task 4：标准化入口、真实宿主与维护

文件：六个SKILL.md及按需references、agents/openai.yaml、`scripts/evaluate_host.py`、`tests/host-cases.json`、README、版本与验收文档。

- [x] 原有MUST/DEFAULT/EXCEPTION、项目决定持续有效；增加版本、工具发现、资源/像素/UI/performance/reliability的按需路由。
- [x] 真实codex exec在隔离项目级技能目录执行显式/隐式/负例/多轮决定任务，记录实际读取证据；不只比较最终自述，不复制用户token或更改用户配置。
- [x] 无身份/网络/工具时记录blocked并保留复跑命令；不伪造测试。
- [x] 安装工具升级0.2并验证源文件完整、其他技能保护；输出新用户级清单，继续不安装。
- [x] 独立规格/质量审查，修复重要问题，更新每一项差距的实际完成状态。

## 进度与裁决

- Ruling: 用户明确要求直接实施完整改进，沿用已确认设计与授权，不插入重复设计审批。
- Ruling: 没有远端不创建或推送远端；提交可审查CI文件和本机等价验证，云端状态保持not-run。

- 验收边界：工作流与本机矩阵已实现并执行；GitHub云端、required checks、物理设备/平台认证和用户级安装不据本次本机结果声称完成。最终证据以 tests/RESULTS-v02.md 为准。

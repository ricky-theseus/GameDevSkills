# GameDevSkills 1.0.0

可跨 Godot 游戏项目复用的六个 Codex 技能。通用约束与项目参数分离；小任务只加载必要领域。规则分为 MUST、DEFAULT、EXCEPTION，不要求固定像素尺寸、视口、目录数量或统一 Godot 版本。

| 技能 | 职责 |
|---|---|
| [gdev-task](skills/gdev-task/SKILL.md) | 任务范围、既有决定、规则选择与可选契约 |
| [gdev-godot](skills/gdev-godot/SKILL.md) | 场景、脚本、Resource、信号、生命周期及按需可靠性 |
| [gdev-assets](skills/gdev-assets/SKILL.md) | 生成参考、原生重绘、风格基准、来源与交付接入 |
| [gdev-pixel](skills/gdev-pixel/SKILL.md) | 风格一致性、色板/色数/alpha、原生密度与渲染 |
| [gdev-ui](skills/gdev-ui/SKILL.md) | 成套 UI 素材、独立文字、游戏文案、布局与输入 |
| [gdev-verify](skills/gdev-verify/SKILL.md) | 风险分层、隔离运行、CI、导出与证据 |

每个入口使用标准 SKILL.md frontmatter、产品 agents/openai.yaml 和按需 references。可显式 `$gdev-task` 调用或按描述选择。不复制 Superpowers 的通用开发流程，也不强制安装 Superpowers。已确认决定持续有效；不因技能接入改变既有架构、数值、存档、输入、引擎或发布设置。

## 标准与适用范围

格式依据 [Agent Skills specification](https://agentskills.io/specification) 和本机官方 skill-creator；安装方式以本机 Codex 文档与实际发现行为核对，详见 [标准与维护](docs/STANDARD.md)。六个技能均提供机器可检元数据；检查器、文档与行为评测分开验收。

指南适用于 Godot 4.x。合集 CI 基线是 **4.4.1 / 4.5.1、GDScript、2D、Windows/Linux**；这是测试矩阵，不是对所有项目的版本要求。1.0.0 发布检查见 [发布记录](tests/RELEASE-v1.0.0.md)；此前行为与视觉验证见 [0.3 验收](tests/RESULTS-v03.md)，前版矩阵见 [0.2 验收](tests/RESULTS-v02.md)。C#、3D、Godot 3、macOS运行隔离、移动与主机不据本次结果声称兼容。

自动工具只证明报告中已执行的规则和对象：PNG结构及受支持编码的像素策略、契约、引用、导入元数据、PO、声明的模块边界，以及引擎中的资源、属性、UI和预算。审美、烘焙文字、实际相机运动、中文全字库、复杂排版、物理输入、目标硬件性能与商店认证仍需相应复核。复制工程是防止常规导入污染的隔离措施，不是运行不可信脚本的 OS 沙箱。

## 使用与验证

本次 v1.0.0 重发包含[近色审计](skills/gdev-pixel/references/palette-audit.md)：按素材组报告近色候选、保护色及用途，并检查已批准退役颜色是否回流；不自动改图或压缩色板。

公开文档与测试记录使用脱敏副本，CI 检查公开文件和新提交身份，并只上传安全副本。原始证据保留本机，旧 Git 历史按作者要求保留。发布范围、ZIP 检查与同名标签刷新见[公开发布说明](docs/PUBLICATION.md)。

已有项目先读取现有决定；不强制创建契约。需要自动守护时使用 [契约与 JSON Schema](skills/gdev-task/references/contract.md)，未确认参数保持 null。

```powershell
# 检查器运行仅需 Python 3.10+ 标准库；版本参数来自真实 godot --version。
python -X utf8 skills/gdev-verify/scripts/check_project.py check --project PATH --engine-version ACTUAL_VERSION

# 导入与运行发生在工程外新建的隔离副本；不会修改源工程。
python -X utf8 skills/gdev-verify/scripts/inspect_project.py --project PATH --godot GODOT_CONSOLE --output NEW_OUTPUT
```

开发校验依赖安装到本地虚拟环境，避免改变现有 Python 工具：

```powershell
python -m venv .work/ci-venv
.work/ci-venv/Scripts/python.exe -X utf8 -m pip install --require-hashes -r requirements-dev.txt
.work/ci-venv/Scripts/python.exe -X utf8 scripts/run_validation.py --profile static
python -X utf8 scripts/setup_godot.py --version 4.5.1 --templates --output .work/toolchain.json
.work/ci-venv/Scripts/python.exe -X utf8 scripts/run_validation.py --profile release --toolchain .work/toolchain.json --capture
```

`static` 检查格式、工具正反例和安装生命周期；`engine` 加引擎行为；`release` 加本平台导出与包启动。`--capture` 明确要求桌面渲染。每次保存唯一 run_id、源码/引擎/模板哈希、日志与结果到 `.work/ci/`。required 失败退出 1，受阻退出 2，optional 未运行不冒充通过。缺设备或工具时提供补跑路径。详见 [CI](docs/CI.md) 与 [真实宿主评测](docs/HOST-EVALUATION.md)。

## 安装、更新、卸载

先取得源码，再使用仅管理本合集的安装器。默认预览，确认清单后加 `--apply`。管理器仅管理六个 gdev-* 目录和自己的清单/锁；拒绝同名接管、跨用户目录重复安装及已安装源文件被修改后的覆盖/删除，普通 Python 缓存不计为源文件变更。

```powershell
git clone --branch v1.0.0 https://github.com/ricky-theseus/GameDevSkills.git
cd GameDevSkills
python -X utf8 scripts/manage.py install
# 用户决定安装后使用 --apply；默认用户目录为 ~/.agents/skills。
python -X utf8 scripts/manage.py install --apply
python -X utf8 scripts/manage.py update
python -X utf8 scripts/manage.py update --apply
python -X utf8 scripts/manage.py uninstall
python -X utf8 scripts/manage.py uninstall --apply
```

可用 `--root` 指定临时目录或另一个技能目录。更新同盘暂存、普通异常回滚；回滚失败或强杀可能保留 `.gdev-stage-*` 和 `.gdev-install.lock`，需先备份核对，不自动删除未知内容。没有强制覆盖选项。不迁移 ~/.codex/skills、不修改 Codex 用户配置、不删除其他技能。

项目引用与历史资料：[首版验收](tests/RESULTS.md)、[比较审计](docs/COMPARISON-2026-11-25.md)、[0.2 闭环清单](docs/COVERAGE-v02.md)。参考游戏保持只读；测试代码和几何占位图为原创，没有复制商业素材。仓库许可证尚未由作者选择，不编造授权；第三方工具只从锁定官方归档下载到忽略的缓存，不作为自有素材分发。

美术生产规则：[生成参考 → Aseprite 原生重绘 → Godot 验证](skills/gdev-assets/references/pixel-production.md)。默认路线沿用用户习惯，已确认的其他项目路线优先。提供可安装的[素材任务模板](skills/gdev-assets/assets/pixel-art-task.md)与[项目风格模板](skills/gdev-assets/assets/pixel-style-profile.md)，不重复维护项目已有规范。

风格一致性：[基准、素材分组与同场景对照](skills/gdev-pixel/references/style-consistency.md)；机器检查使用 [命名像素策略](skills/gdev-pixel/references/palette-checks.md)。按单个 PNG 的可见 RGB 并集检查色板和预算，忽略全透明隐藏 RGB，独立检查 alpha。不是全项目统一 16 色，也不按 8-bit / 16-bit 标签推测数值。

当前工作树的未发布扩展：[近色审计与退役检查](skills/gdev-pixel/references/palette-audit.md)，附[测试结果与行为证据](tests/RESULTS-palette-audit.md)。按组报告近色候选、颜色用途与保护色；已批准退役颜色再次出现时由 CI 报错。现有 v1.0.0 tag 不包含这项扩展，不自动改图或降低颜色预算。

游戏 UI：[素材与游戏文案](skills/gdev-ui/references/assets-and-copy.md)、[界面简报](skills/gdev-ui/assets/game-ui-brief.md)。优先成套皮肤与现有组件，文字独立可翻译，按玩家决策安排信息；机制准确、风味合题材。不禁用代码 UI，也不以关键词/字数阈值裁定游戏文案。与 impeccable 共用项目依据，补充 Godot 的实际交互和验证约束。

调研依据保留在[风格调研](docs/research/2026-11-25-art-style-consistency.md)与[游戏 UI 调研](docs/research/2026-11-25-game-ui-assets-and-copy.md)。这些是公开资料与生产经验，不代表获得大厂内部标准认证；生成模型效果和 Aseprite 原生绘制质量仍需独立验证。

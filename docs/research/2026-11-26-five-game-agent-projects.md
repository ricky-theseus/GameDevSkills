# 五个游戏 Agent 项目对照调研

调研日期：2026-11-26（Asia/Shanghai）。对照对象：本库 GameDevSkills 0.3。

结论：最值得吸收的是 **awesome 的技能边界与触发评测、sprite-gen 的素材处理与选帧证据、Godogen/raea 的画面反馈、Claude-Code-Game-Studios 的项目意图记录与专业审查维度**。不建议整套叠加安装，也没有依据认定其中任何一个项目等于“大厂标准”。我们的下一步应补可运行的制作工具和验证证据，保持现有六个技能的职责划分。

## 调研范围与证据

核对官方仓库默认分支的提交、README、相关技能正文、部分实现、测试源码及工作流。以下是固定快照；不是对未来版本的结论。

| 项目 | 本次对象与提交 | 实际定位 |
|---|---|---|
| awesome-gamedev-agent-skills | [gamedev-skills/awesome-gamedev-agent-skills](https://github.com/gamedev-skills/awesome-gamedev-agent-skills/tree/c6ca6c41c839b68319ffc08430b99ab768debc32) · `c6ca6c41` | 跨引擎的技能库，含任务路由、开发领域、游戏类型与发布指导；不只是链接列表 |
| Godogen | [htdt/godogen](https://github.com/htdt/godogen/tree/07eaa1d11e82dc15bfdee1fcda994ec09cb6d965) · `07eaa1d1` | 当前主要是 `engine-guide`、`asset-gen` 两个技能，提供引擎经验与素材工具 |
| raea | [shinyobjectz/raea](https://github.com/shinyobjectz/raea/tree/64d97bac8fe72b6dbccba3d90bfd84d1d2453654) · `64d97bac` | Render Anything Engine：渲染引擎、桌面应用、CLI 与 SDK，覆盖视频、3D、游戏等 |
| sprite-gen | [aldegad/sprite-gen](https://github.com/aldegad/sprite-gen/tree/bb3be7b127d46de237e0b4e03f026be4fd207da6) · `bb3be7b1` | 生成工具配合 Python 素材管线，处理精灵行、视频帧、透明度、选帧、图集与导出 |
| Claude-Code-Game-Studios | [Donchitos/Claude-Code-Game-Studios](https://github.com/Donchitos/Claude-Code-Game-Studios/tree/abc0de79d6ceb0b5d7aa693945849b3937afbe6a) · `abc0de79` | 面向 Claude Code 的游戏工作室模板，含技能、角色、hooks、项目配置与原型工作流 |

`sprite-gen` 存在同名项目，本次按与其余项目最相符的 `aldegad/sprite-gen` 研究。来源地址、提交、获取文件的 SHA-256 见 [来源快照](2026-11-26-five-game-agent-projects.sources.json)。该索引记录获取的文件，不表示逐行审计了全部源码。

本次属于源码与文档调研：没有安装这些项目，没有执行它们的生成器、付费 API、完整测试或 GPU 渲染。上游公布的测试数字属于上游报告，不能当作我们复现通过；也没有修改参考游戏或用户技能目录。

## 1. awesome-gamedev-agent-skills

### 值得借鉴

- **任务路由的负边界。** Router 先识别项目引擎与既有版本，再选最少领域技能；任务不转向就不重复路由。技能描述说明邻近任务归谁，减少 UI、美术、导入、动画等范围相互争抢。
- **素材成组生产与预览工具。** 从已有资产和代表性样稿出发，保持轮廓、视角、配色角色、光照与细节密度一致；有素材清单、PNG 检查器和最近邻素材对照图工具。
- **触发评测设计。** 上游报告覆盖应触发、近似但不应触发、组合任务、完全无关任务；选择器只看到名称、描述与任务，不看到答案。报告区分 precision、recall，并承认模型裁判和单次运行的局限。

来源：[Router](https://github.com/gamedev-skills/awesome-gamedev-agent-skills/blob/c6ca6c41c839b68319ffc08430b99ab768debc32/router/SKILL.md)、[美术技能](https://github.com/gamedev-skills/awesome-gamedev-agent-skills/blob/c6ca6c41c839b68319ffc08430b99ab768debc32/skills/disciplines/create-game-assets/SKILL.md)、[评测报告](https://github.com/gamedev-skills/awesome-gamedev-agent-skills/blob/c6ca6c41c839b68319ffc08430b99ab768debc32/evals/RESULTS.md)。

### 对我们的实际增量

我们已有最少加载、项目版本优先、风格基准、来源记录、PNG 策略检查和真实宿主案例。应补的是更系统的中英文触发样本，以及可以实际生成、查看、追溯的素材对照图，而不是再建一套重复的风格规范。

限制：它的通用“缩图、量化”建议不能取代我们的默认原生重绘；素材清单里的布尔通过标记也不能代替文件哈希、检查输出与人工审查记录。上游 CI 中 `run-trigger-evals.py --check --allow-missing` 是数据格式检查，不是在每次 PR 调模型执行触发盲测。[CI 源码](https://github.com/gamedev-skills/awesome-gamedev-agent-skills/blob/c6ca6c41c839b68319ffc08430b99ab768debc32/.github/workflows/ci.yml)

## 2. Godogen

### 当前版本的重要变化

旧介绍容易让人以为它仍是完整的自动规划、多代理、截图评分系统。当前 README 明确描述已经删去大量这类编排，留下引擎易错点、捕获画面的方法与素材生成工具。这个取舍符合我们“与 Superpowers 互补”的目标。[当前 README](https://github.com/htdt/godogen/blob/07eaa1d11e82dc15bfdee1fcda994ec09cb6d965/README.md)

### 值得借鉴

- **生成工具按能力与预算选择。** 区分现有工具、本地生成和付费服务；记录素材在游戏中的实际显示尺寸与成本，不只记录输出文件分辨率。
- **代表性素材作为后续参考。** 先形成一个视觉基准，后续只描述相对变化，减少独立生成导致的风格漂移。
- **将录像作为交付证据。** 用专用测试入口控制相机、输入和录制时长，输出截图或视频，使生成结果可以被观察。
- **检查保存后的结果。** 场景序列化后重新实例化并核对结构的思路，比仅以“保存没有报错”判定成功更可靠。

来源：[asset-gen](https://github.com/htdt/godogen/blob/07eaa1d11e82dc15bfdee1fcda994ec09cb6d965/skills/asset-gen/SKILL.md)、[Godot 指南](https://github.com/htdt/godogen/blob/07eaa1d11e82dc15bfdee1fcda994ec09cb6d965/skills/engine-guide/godot.md)。

### 不能原样采用

它的素材技能把带文字的 UI 图列为生成对象，对小精灵建议较大的显示尺寸，并建议生成一个方向后镜像；这些都不是适合所有像素游戏的规则。可本地化正文仍须独立；原生尺寸由项目决定；不对称装备、文字、光照与动作不能默认镜像。

其 C# 指南要求用构建脚本生成场景，是特定制作路线，不应升级成我们所有项目的 MUST。安装“当前版本”依赖也不适合本库的可复现工具链。固定捕获帧率有助于复现，但不能单独证明整个游戏确定性，还需初始状态、随机种子、输入、物理步长与环境证据。

## 3. raea

### 它与技能库的区别

raea 通过 React/TypeScript 描述内容，在自己的 GPU 渲染体系中运行，并提供制作、预览、批注和导出应用。它确实还有 `raea/godot`：当前文档绑定 GodotJS 的 Godot 4.6.1 构建，脚本在 Godot 内运行。这个入口不能推导为可无改动适配我们所有 Godot/GDScript 工程。[README](https://github.com/shinyobjectz/raea/blob/64d97bac8fe72b6dbccba3d90bfd84d1d2453654/README.md)、[Godot SDK](https://github.com/shinyobjectz/raea/blob/64d97bac8fe72b6dbccba3d90bfd84d1d2453654/sdk/godot/README.md)

### 值得借鉴

- **画面和证据一起生成。** 渲染可指定帧、输入记录、输出与 manifest，审查对象可以定位到具体时间和具体产物。
- **输入回放走实际输入路径。** 输入记录按帧交给运行时，而不是只手工改变量模拟“玩家已经操作”。
- **有隔离、超时和状态的 UI 验证。** conformance runner 使用独立环境与 fixture，执行输入、等待、断言、快照，等待布局稳定后再操作；失败与无法启动分别报告。
- **硬件与无硬件测试分开。** 公共 CI 明确承认 GPU、音视频等验证另有运行环境，没有把普通 runner 上的编译当作全部图形测试。

来源：[render 参数](https://github.com/shinyobjectz/raea/blob/64d97bac8fe72b6dbccba3d90bfd84d1d2453654/docs/manual/reference/cli/render.md)、[输入回放实现](https://github.com/shinyobjectz/raea/blob/64d97bac8fe72b6dbccba3d90bfd84d1d2453654/runtime/input/src/replay.rs)、[UI conformance](https://github.com/shinyobjectz/raea/blob/64d97bac8fe72b6dbccba3d90bfd84d1d2453654/sdk/ui/conformance/README.md)、[公共 CI](https://github.com/shinyobjectz/raea/blob/64d97bac8fe72b6dbccba3d90bfd84d1d2453654/.github/workflows/ci.yml)。

### 对我们的边界

建议在 Godot 原生验证器里借鉴回放与证据结构，不迁移到 raea，也不引入 GodotJS 作为必需依赖。raea 的 UI conformance 测试的是它自己的应用，并不是已经替我们测试 Godot UI。

输入源码还注明：同一帧内按下又释放的事件不会保存在该记录中。因此不能把这套回放直接称为所有输入的完整记录。我们的实现若要覆盖快速点击，应明确使用事件流还是帧末状态。

主仓库许可证是 **FSL-1.1-ALv2**，当前条款含 Competing Use 限制，不能把它当作普通 MIT/Apache 代码包直接搬入合集。本次仅借鉴方法。[许可证原文](https://github.com/shinyobjectz/raea/blob/64d97bac8fe72b6dbccba3d90bfd84d1d2453654/LICENSE)

## 4. sprite-gen

### 对像素制作最有直接借鉴价值

它不止负责“提示词生成一张图”。当前源码覆盖按动作行生成、背景处理、抽帧、像素网格处理、人工选帧、变换、时序、预览、图集导出与质量报告，也有视频生成的动画路线。

- **整行动画共享像素网格。** pixel-unfake 的思路是跨帧估计共同网格，而不是每帧独立缩放。独立处理容易造成像素块大小和角色体积随帧变化。
- **候选、来源和派生产物分开。** 人工选出的循环保存原始帧编号、运行时索引、帧时长和源帧哈希；原始整行动画失败，不会因为选出可用子集就变成整行通过。
- **允许比较处理前后。** 保留原始与处理后的变体，选帧、排序、偏移等操作有独立记录，避免最终图集与审核对象不一致。
- **围绕真实退化写测试。** 网格相位测试直接走抽帧路径，检查细节是否被吞掉；logical-height 测试区分声明值和实际导出值，避免报告假装满足目标。

来源：[pixel-unfake](https://github.com/aldegad/sprite-gen/blob/bb3be7b127d46de237e0b4e03f026be4fd207da6/docs/pixel-unfake.md)、[人工选帧](https://github.com/aldegad/sprite-gen/blob/bb3be7b127d46de237e0b4e03f026be4fd207da6/docs/locomotion-curation.md)、[curation](https://github.com/aldegad/sprite-gen/blob/bb3be7b127d46de237e0b4e03f026be4fd207da6/docs/curation.md)、[抽帧回归测试](https://github.com/aldegad/sprite-gen/blob/bb3be7b127d46de237e0b4e03f026be4fd207da6/tests/curate/test_snap_phase_policy.py)、[实际逻辑尺寸测试](https://github.com/aldegad/sprite-gen/blob/bb3be7b127d46de237e0b4e03f026be4fd207da6/tests/curate/test_logical_height_contract.py)。这些测试本次只读，未执行。

### 与用户既定工作方式的衔接

继续采用：**AI 生成参考 → Aseprite 按原生尺寸重绘 → 验证 → Godot 实际显示**。

借用它的参考帧组织、动作候选、预览与导出记录。pixel-unfake 可作为备选草稿处理路线，不自动替换重绘，也不反复对已经批准的原生稿做量化、缩放、自动描边。

尤其要区分：当前 `export_aseprite.py` 输出的是 **Aseprite 兼容的图集 JSON**，实现明确保留现有图片，仅转换帧矩形、标签、时长等描述；不是 `.aseprite` 分层源文件，也没有完成原生重绘。[导出实现](https://github.com/aldegad/sprite-gen/blob/bb3be7b127d46de237e0b4e03f026be4fd207da6/sprite_gen/compose/export_aseprite.py)

不采用通用分数作为美术验收。它的评分器用帧数、错误数量、直方图、dHash、运动量等启发式给分；这些可以提示问题，但不能证明风格一致、动作正确或画面好看。RIFE 插帧与自动补帧也不能成为像素动画默认：刻意停顿、少帧节奏和逐帧轮廓应由项目决定。[评分实现](https://github.com/aldegad/sprite-gen/blob/bb3be7b127d46de237e0b4e03f026be4fd207da6/sprite_gen/qa/score.py)、[技能入口](https://github.com/aldegad/sprite-gen/blob/bb3be7b127d46de237e0b4e03f026be4fd207da6/SKILL.md)

## 5. Claude-Code-Game-Studios

### 值得借鉴的是审查内容和意图记录

这是可配置的工作室模板，当前既有完整制作流程，也有一页简报到可玩原型的轻路线。不能简单归纳成“所有任务必须启动一大群代理”。[prototype](https://github.com/Donchitos/Claude-Code-Game-Studios/blob/abc0de79d6ceb0b5d7aa693945849b3937afbe6a/.claude/skills/prototype/SKILL.md)

- **简报保存玩家意图。** `In your words`、`Keep`、`Avoid`、`Out of scope` 分别记录原话、已喜欢的部分、明确拒绝的内容和本次边界。已有数值可以附在 Keep 项上，避免“顺手优化”毁掉已认可的手感。
- **美术规范必须能帮助决策。** 不只写“黑暗、复古、16-bit”，而是写轮廓层级、配色角色、环境密度、UI 与世界的关系，以及遇到冲突时如何选择。
- **按专业视角审查。** Art、UX、Technical Art 分别检查视觉一致、玩家可读性和技术限制。可以实现为按需参考文件，不必每次真的创建多个代理。
- **范围削减有依据。** `/cut` 依据已有简报、试玩反馈和失败证据提出取舍，保留用户已经确认的 Keep；不是自动删掉难做的功能。

来源：[简报模板](https://github.com/Donchitos/Claude-Code-Game-Studios/blob/abc0de79d6ceb0b5d7aa693945849b3937afbe6a/.claude/docs/templates/game-brief.md)、[美术视角](https://github.com/Donchitos/Claude-Code-Game-Studios/blob/abc0de79d6ceb0b5d7aa693945849b3937afbe6a/.claude/skills/art-bible/references/lens-art-director.md)、[技术美术视角](https://github.com/Donchitos/Claude-Code-Game-Studios/blob/abc0de79d6ceb0b5d7aa693945849b3937afbe6a/.claude/skills/art-bible/references/lens-technical-artist.md)、[范围取舍](https://github.com/Donchitos/Claude-Code-Game-Studios/blob/abc0de79d6ceb0b5d7aa693945849b3937afbe6a/.claude/skills/cut/SKILL.md)。

### 不应整套复制

本库不需要复制它的角色层级、目录体系和通用流程。art-bible 中逐节批准写入的交互也不适合成为我们的默认；用户已确认的决定继续有效，仅缺少影响实施的信息才询问。其色板数量、文档节数等具体建议仍须项目化，不能晋升为通用标准。

它的 `/skill-test` 明确写明所有模式都读取文件，没有实际运行被测技能。值得学习的是这种证据诚实；不能把“有行为规范文件”当成已经通过行为实测。它的 PostToolUse 素材 hook 也说明写入已发生，反馈错误不等于阻止写入，更不能代替 CI 发布门禁。[skill-test](https://github.com/Donchitos/Claude-Code-Game-Studios/blob/abc0de79d6ceb0b5d7aa693945849b3937afbe6a/.claude/skills/skill-test/SKILL.md)、[素材 hook](https://github.com/Donchitos/Claude-Code-Game-Studios/blob/abc0de79d6ceb0b5d7aa693945849b3937afbe6a/.claude/hooks/validate-assets.sh)

## 我们真正还缺什么

| 方向 | GameDevSkills 0.3 已有 | 值得补的增量 | 优先级 |
|---|---|---|---|
| 风格与像素 | 风格基准、素材分组、配色角色、视角/密度要求、色板/色数/alpha 检查 | 自动生成原生尺寸与整数放大对照图，包含已批准样稿、代表性背景与处理前后；审核结果绑定文件版本 | P0 |
| Aseprite 生产 | 默认原生重绘、交付要求、工具不可用的处理 | 可选 Aseprite 导出适配器，真实验证源文件→PNG/图集→Godot；区分源稿、参考图和兼容 JSON | P0 |
| 动画素材 | 帧矩形、时长与 pivot 等声明和检查 | 可追溯选帧清单、循环预览、实际锚点/抖动/裁切诊断；识别合理跳跃与刻意停帧，避免自动“修正” | P1 |
| 游戏画面验证 | 隔离副本、运行时断言、UI 样例和渲染证据 | 可复用的输入脚本/回放、指定状态截图与录像；保存初始状态、引擎、输入和产物哈希 | P1 |
| 技能行为评测 | 真实宿主案例、基线与规则修正、Superpowers/impeccable 共存验证 | 扩大近似负例、无关任务、组合任务；中英文、同任务有/无技能对照，报告读取范围和越界率 | P1 |
| 生成工具接入 | 工具缺失如实报告，来源与交付记录 | 可选 provider 适配器与生成记录：参考哈希、实际模型/参数、请求 ID、预算与恢复方式；不自动换付费服务 | P2 |

UI 的成套素材、独立可本地化文字、信息层级与游戏文案，我们已经有明确规则及行为案例。这五个项目没有提供可以直接替代这些要求的“保证漂亮”机制。更有效的补充是让同一 UI 在真实状态、不同语言与输入方式下可被对照审查。

## CI 与标准化接入建议

1. **复用当前六个入口。** 新能力优先放入 `gdev-assets`、`gdev-pixel`、`gdev-verify` 的按需资料和工具；不为模仿外部项目数量扩展技能。
2. **适配宿主格式。** 外部技能包含 Claude 专用的动态命令、allowed-tools/model 配置，sprite-gen 还有自己的顶层 version/depends_on/modes。它们不能直接作为本库已通过官方校验的证据。若移植，须转换到本库格式，再分别做格式与真实宿主验证。
3. **保持无密钥 CI。** 普通 PR 跑契约、PNG、图集、选帧记录、路径边界和模拟失败；生成服务调用、GPU、Aseprite 和目标设备验证独立运行并报告条件。缺少工具不能显示“通过”。
4. **测试产物变化。** 用原创小素材验证错误尺寸、错误帧时长、源图变化导致审查记录过期、动画裁切和生成记录丢失。不要只测试转换函数被调用，也不要把截图相似度当作唯一通过标准。
5. **独立核对上游测试能力。** 本次完整树中，awesome 和 raea 有 GitHub Actions；Godogen、sprite-gen、Claude-Code-Game-Studios 未发现 `.github/workflows`。这不证明后者没有本地或外部 CI。sprite-gen 有实际 Python 回归测试；工作室的 skill-test 主要是文件审查，两者证据类型不同。
6. **保留本库现有工程保障。** 当前已有锁定依赖、Windows/Linux 引擎及导出矩阵、变异测试、安装生命周期与源文件保护。0.3 的本地执行结果见 [验收记录](../../tests/RESULTS-v03.md)，云端 CI 尚未执行；不因外部项目有 CI 文件就认定其覆盖更强。

建议下一轮先交付一个窄而完整的能力：**原生像素素材审查包**。输入已批准风格样稿、原生稿与项目参数；输出可查看的对照图、技术报告、源文件哈希和人工复核状态，并验证“修改源稿后旧审查失效”。随后增加 Aseprite 实际导出验证与动画选帧/回放，能直接服务现有工作习惯，也能给 CI 提供真实可检验的产物。

本文件提出后续实现方向，不表示这些增量已经实现或验收通过。

> 这是实施前的比较审计。已实现的修复与剩余验证边界见 [0.2 闭环清单](COVERAGE-v02.md)。

# GameDevSkills 对标与差距评估

核对日期：2026-11-25。对象：当前仓库 0.1.0。结论基于本地源码、既有测试原始记录、两个新增隔离探针，以及四个公开技能仓库的固定提交。此次只做评估与证据记录，未修改技能/检查器/安装器，未安装外部技能。

## 结论

当前合集适合作为个人或小团队的 Godot 2D 开发约束基线：任务边界、既有决定、项目参数与通用原则的分离比较清楚，具有真实引擎行为证据和安装所有权保护。

尚未形成可持续、可移植的团队工程保障。主要差距是：规则的机器可执行覆盖有限、宿主真实触发证据不足、只有单引擎基线、缺少持续集成与成功导出的闭环，以及美术/像素/UI 的检查深度不足。现在不能声称“大厂级工程标准已覆盖”或“可靠跨所有 Godot 项目”。

不按技能数量、文件数量、代码行数、GitHub 星标或断言总数排名。同类项目存在不同目标；本报告评估具体能力和证据，不宣称全面跑分胜负。

## 对标边界与证据强度

- **我们自己的能力**：核对源码及已保存的引擎日志；本轮只补跑两个局部探针，没有重新执行全部历史测试。
- **同类技能**：检查官方仓库源文件及测试/CI 定义，没有运行其整套技能、模型评测或 CI。“有脚本/工作流”与“已实际通过”分别表述。
- **大型团队实践**：采用 Epic 公开生产工具与测试规范；另用 Google 公开代码审查原则补充质量分级。它们并非统一的游戏行业认证。
- **平台要求**：Xbox XR、Steam 硬件兼容审核仅对相应目标/认证适用。Xbox XAG 是无障碍最佳实践，官方明确不作为法律合规清单；不把它一律提升为所有项目 MUST。
- 外部仓库固定提交和本地被审文件哈希见 [来源锁定记录](research/2026-11-25-source-pins.json)。在线文档为本次访问版本，后续采用时需复核。

## 一、与同类技能对照

### 1. GodotPrompter：工具适配、测试框架与工程覆盖更广

固定提交：`426e8ab597473d1c71a11a04f6f0f2e1182a8e39`。

可核对的能力包括 GUT/gdUnit4 接入说明、导出与 CI 配方、图像/音频/3D 导入指南、多个宿主的分发文件、用于检验实际 Skill 调用的 grader，以及提交时运行的校验器自测。已查看的 CI 会用故意损坏的 fixture 检验校验器确实拒绝错误；不能据此推断其所有游戏技能都已通过真实引擎行为验证。

**我们的差距**：没有现有测试框架适配，没有仓库 CI，版本/平台覆盖窄，资源类型指南较浅。可借鉴“按现有工具接入”“规则配反例”“宿主调用记录”三种做法。其通用规划、TDD 和多代理工作流无需再复制进本合集；这部分应继续与 Superpowers 分工。

来源：[验证 CI](https://github.com/jame581/GodotPrompter/blob/426e8ab597473d1c71a11a04f6f0f2e1182a8e39/.github/workflows/validate.yml)、[测试技能](https://github.com/jame581/GodotPrompter/blob/426e8ab597473d1c71a11a04f6f0f2e1182a8e39/skills/godot-testing/SKILL.md)、[资源技能](https://github.com/jame581/GodotPrompter/blob/426e8ab597473d1c71a11a04f6f0f2e1182a8e39/skills/assets-pipeline/SKILL.md)、[调用 grader](https://github.com/jame581/GodotPrompter/blob/426e8ab597473d1c71a11a04f6f0f2e1182a8e39/evals/skill-18-web-export/graders/trigger-skill.md)。

### 2. ziva-sh/godot-skills：API 兼容陷阱与宿主加载证据更具体

固定提交：`f3199da6413bc40bfb8733bd0189761c237c64cf`。

提供 Godot API 易错点、TileMapLayer、布局、信号等小技能；有从文档抽取 GDScript 的真实解析检查脚本，包含应该失败的 Godot 3 反例。README 披露了 Ziva/Claude 的加载观察，也披露一次隐式选择未加载技能。其 Godot 4.7.2 结果是维护者报告，本轮未复跑。

**我们的差距**：缺少版本差异知识索引与同类 API 反例集；描述级10例选择尚不能证明 Codex 真正自动加载。应借鉴明确记录“宿主是否真的读取 SKILL.md”，并保留未触发案例。对我们而言，正确版本由项目决定，无需为了追随别人的版本升级项目。

来源：[README 与加载记录](https://github.com/ziva-sh/godot-skills/blob/f3199da6413bc40bfb8733bd0189761c237c64cf/README.md)、[解析测试脚本](https://github.com/ziva-sh/godot-skills/blob/f3199da6413bc40bfb8733bd0189761c237c64cf/tests/check_snippets.py)、[API 易错点](https://github.com/ziva-sh/godot-skills/blob/f3199da6413bc40bfb8733bd0189761c237c64cf/skills/godot-4-api-pitfalls/SKILL.md)。

### 3. fernforestgames/agent-skill-godot：编辑器和文档查询路径更直接

固定提交：`e584a973fcf0590a4cbc6697fa5daa3d11585dbe`。

技能接入文档 MCP、编辑器 MCP、GDScript 语法检查脚本和 GUT 测试路径。它也带有较强环境前提，例如要求指定 MCP、静态类型、采用 4.5 语法等。

**我们的差距**：没有统一的“发现项目可用引擎/编辑器/测试框架，再选工具”的适配层。可以借鉴工具发现与实际节点检查，保留 CLI/手工替代；不照搬 MCP 必装、固定版本或每次强制整套流程。

来源：[技能原文](https://github.com/fernforestgames/agent-skill-godot/blob/e584a973fcf0590a4cbc6697fa5daa3d11585dbe/SKILL.md)、[语法检查脚本](https://github.com/fernforestgames/agent-skill-godot/blob/e584a973fcf0590a4cbc6697fa5daa3d11585dbe/scripts/check_syntax.sh)。

### 4. grndctrl/godot-skills：组织规则可执行，但结构偏好更强

固定提交：`9cbc5ca33f6c8012c8763c084194bca8acd48b50`。

其只读审计器检查命名、顶层目录约定和 `common/` 对游戏代码的依赖。技能明确限制未经请求的审计/搬迁；同时把 Function First 及一套目录分类作为该技能的默认结构。

**我们的差距**：场景依赖方向和组件边界目前主要依靠指导语及人工审查，自动化程度较低。可把项目已经采用的模块边界做成可选检查；不应把对方的目录体系升级成 Godot 官方硬要求，也不自动重排已有项目。

来源：[技能](https://github.com/grndctrl/godot-skills/blob/9cbc5ca33f6c8012c8763c084194bca8acd48b50/skills/godot-project-organization/SKILL.md)、[审计器](https://github.com/grndctrl/godot-skills/blob/9cbc5ca33f6c8012c8763c084194bca8acd48b50/skills/godot-project-organization/scripts/audit_project.py)。

## 二、与大型团队公开工程实践对照

| 维度 | 可核对的公开实践 | 当前能力 | 差距及适用条件 |
|---|---|---|---|
| 内容质量门禁 | Epic Data Validation 支持资源规则、预算、依赖及 CI 调用 | 文件存在、大小写、哈希、显式配置、PNG头部尺寸 | 缺少基于引擎已加载资源的检查、资源类别规则及项目预算；资源接入任务优先补 |
| 构建自动化 | Epic BuildGraph 把构建、内容处理、测试及产物依赖编排为可重复流程 | 本地脚本复制 fixture 后运行 | 缺干净检出 CI、依赖/引擎/模板锁定、带来源的产物、成功导出包运行证据 |
| 分层测试与隔离 | Epic 区分功能、内容压力、截图比较；测试不应依赖上次状态 | Python测试、两个奖励实例、错误注入、截图 | 缺大型场景/异步边界压力、多版本、跨OS、长时运行；截图尚无自动基线比较 |
| 性能 | Godot 官方要求测量瓶颈并注意设备差异；Epic支持内容预算 | 有“测量后优化”的文字原则 | 没有项目帧时间/内存/加载预算、可复跑场景和回归阈值；性能相关任务或里程碑启用 |
| 稳定性/恢复 | Xbox XR 包含稳定运行、输入响应、休眠恢复与进度保护 | 节点重入、实例隔离、少量状态测试 | 缺应用级恢复、控制器断连、存档故障与迁移样本；只在项目具备相关功能/平台目标时启用 |
| 无障碍与真实输入 | XAG涵盖文字、对比度、多通道提示、输入、焦点和运动设置；Steam审核检查实际控制器可达性 | 焦点、两种语言、合成键鼠、静态截图 | 缺输入重绑定、可读性/非颜色提示、文字缩放、手柄真机和设备切换检查 |
| 审查与变更质量 | Google区分事实、风格和可选改进，允许渐进提升 | MUST/DEFAULT/EXCEPTION及范围快照 | 方向一致；不需要引入额外大型审批流程。需把可忽略项和发布阻塞项落实到机器报告 |

依据：

- [Epic Data Validation](https://dev.epicgames.com/documentation/en-us/unreal-engine/data-validation-in-unreal-engine)：借鉴验证机制，不照搬 Unreal 类型系统到 Godot。
- [Epic BuildGraph](https://dev.epicgames.com/documentation/en-us/unreal-engine/buildgraph-for-unreal-engine)：借鉴依赖与产物追踪，小团队无需部署构建农场。
- [Epic Automation Test Framework](https://dev.epicgames.com/documentation/en-us/unreal-engine/automation-test-framework-in-unreal-engine)：分层测试、截图比较、状态隔离。
- [Godot 4.4 性能测量](https://docs.godotengine.org/en/4.4/tutorials/performance/general_optimization.html)：不设全项目通用帧率、纹理或内存数字。
- [Xbox XR与测试](https://learn.microsoft.com/en-us/gaming/gdk/docs/store/policies/console/console-certification-requirements-and-tests?view=gdk-2604)：适用于对应Xbox认证游戏，不是所有Godot项目的强制清单。
- [Xbox XAG](https://learn.microsoft.com/en-us/xbox/accessibility/guidelines)：无障碍最佳实践，非通用认证/法律合规清单。
- [Steam硬件兼容审核](https://partner.steamgames.com/doc/steamhardware/compat)：仅在目标包含相应设备/兼容标记时采用具体条款。
- [Google代码审查标准](https://google.github.io/eng-practices/review/reviewer/standard.html)：渐进提升、事实依据及非强制建议分级。

## 三、六项原定范围内的具体缺口

### 任务入口与规则选择：规则清楚，真实触发尚未证实

目前10例是让独立模型读取描述后选择，不是让真实Codex宿主在自然任务中自动发现技能。与Superpowers的共存样本又受到其子代理忽略条款影响。还缺多轮决定保持、模糊请求、非Godot同名词、技能描述被截短、工具缺失、途中需求变化等情形。

建议在临时配置/测试宿主中记录实际技能读取行为，使用同一组验收标准比较有/无技能，多轮重复；禁止用“生成了更多断言”代表模型效果提升。采用用户级安装来做验证应另按既有授权处理，不在本次评估中安装。

### Godot工程：缺少版本与项目工具适配，以及边界反例

当前的Resource所有权、生命周期和信号建议有价值，但验证集中于奖励组件。未覆盖嵌套Resource复制、取消后的await、场景切换中的回调、继承场景、UID迁移/文件搬迁、物理帧与显示帧的交互。

`engine_version`现在只是记录；运行器只接受4.4.1基线。这与“不要固定所有项目版本”的设计并不冲突，却限制了已经证明可复用的范围。应先覆盖实际项目使用的版本组合，发现已有GUT/gdUnit4/C#构建链时接入，不能为测试擅自安装或改架构。

### 美术接入：交付说明尚未变成完整机器契约

当前自动字段主要是路径、来源说明、许可文本、尺寸、规则帧尺寸和哈希。原点、裁切偏移、图集留边、帧名与时长、import压缩/mipmap、字体覆盖、音频循环等仍主要靠Markdown记录。

建议按资源用途选择profile，验证运行时真实导入结果与交付元数据的一致性；将源文件→导出文件→导入设置→使用场景的关系保存为可追溯记录。授权文本存在不等于授权有效；不将人工许可证复核伪装为自动证明。

### 像素一致性：项目设置通过，不足以证明最终画面一致

世界原生密度、TextureRect显示尺寸、父节点scale、Camera2D.zoom、SubViewport、局部texture_filter和窗口倍率共同决定实际效果。当前测试主要证明一组UI及全局设置，缺少会移动的像素世界、局部覆盖与混合高清UI反例。

建议增加小型运动场景、可配置窗口矩阵和局部过滤覆盖反例，检查目标节点的有效显示倍率及相机运动帧序列。渲染坐标取整必须按项目策略；不能强制模拟/物理坐标全部整数化。自动检测几何一致性，审美与手感继续人工判断。

### UI：基础交互已测，内容与设备矩阵不足

两语言字符串和焦点检查覆盖了基础路径；尚无伪本地化、翻译占位符完整性、目标字形覆盖、字体缩放、模态叠层、IME输入和物理手柄切换等专门案例。RTL只在项目支持该语言方向时加入。

建议将UI验收参数化为目标语言/输入/最小显示范围，优先补最长文案、缺字、弹窗关闭焦点恢复和禁用控件导航。无障碍不需要一次实现全部XAG，但至少应允许项目声明需要验收的子集。

### 验证与导出：有证据，但没有持续的项目级执行机制

目前 `run_validation.py` 主要验证本合集的固定fixture，尚不是任意工程的测试适配器。没有CI定义，成功导出仍缺证据。报告写到 `tests/results/latest`，运行记录没有统一绑定技能源码哈希、模型/宿主配置、引擎/模板哈希与本次任务风险配置。

建议区分“合集自身测试”和“目标项目检查”。引入 required / optional / not-applicable，避免合法未执行的可选检查与必需检查缺失混在一起。按run_id保存证据；重要产物绑定源码与工具版本。补齐模板后在隔离工程做一次真实导出、运行和资源加载检查；这不会自动授权修改或发布用户游戏。

## 四、两个新增探针揭示的覆盖边界

原始输入与结果：[local-probes.json](research/2026-11-25-local-probes.json)。只在 `.work/benchmark-2026-11-25/probes` 创建微型工程，无商业素材。

| 探针 | 实际结果 | 结论 |
|---|---|---|
| `pixel.native_unit_px`为字符串、viewport为负数/0、scale_policy为数字；engine_version为99.99.99 | 检查器退出0，findings为空 | pixel内部字段和decisions元素尚无类型/值域约束；engine_version不是版本匹配检查。应增加已定义字段的校验并逐项标明未检查内容 |
| PNG仅24字节文件头，声明16×16，但没有图像数据 | 尺寸检查退出0 | 当前只读IHDR，不能证明可解码。此限制已有文档披露；需要在相应任务中把真实引擎导入作为必需证据 |

两个结果都带有 `scope=explicit-contract-and-limited-static-references` 与人工项，因此不能把它们描述成工具声称“整体项目合格”。真正问题是报告粒度不足：调用者不容易看到哪些重要字段根本没有被检查。

## 五、建议的下一版顺序与验收条件

优先级为本次评估建议，不是外部标准定义。P0表示下一版对外称可靠基线前优先补齐；不是线上事故等级。

| 优先级 | 工作 | 具体验收条件 |
|---|---|---|
| P0 | 收紧项目契约和检查报告 | 错误pixel字段被拒绝；未知/未检查字段逐项标明；每条结果带规则ID、对象、适用范围、证据；保留局部例外 |
| P0 | 真实宿主与Superpowers评测 | 真实Codex自然请求中看到实际读取；正负例、多轮决定、主代理共存；采用一致评分并报告遗漏/误触发 |
| P0 | 可重复构建与导出基线 | 干净副本中导入→测试→至少一个Windows导出包启动和资源读取通过；缺依赖明确阻塞；不动发布设置 |
| P1 | 资源交付及像素运行检查 | 导入设置漂移、错帧/锚点元数据、局部过滤覆盖及显示倍率错误有可复现反例；审美保持人工复核 |
| P1 | UI内容/输入矩阵 | 指定语言最长文案/占位符/字形、模态焦点、目标输入设备的正常与失败路径有证据 |
| P1 | 实际项目版本矩阵与测试适配 | 按项目选引擎；至少覆盖当前已使用的两个版本环境；工具不存在时准确降级，已有框架不被替换 |
| P1 | 项目性能预算 | 项目定义设备、场景、采样窗口及阈值；帧耗时、内存、加载至少按适用项给可复跑报告 |
| P2 / 功能触发 | 存档恢复、应用生命周期、联网与平台认证 | 有相关功能时才加载专项案例；任何迁移/发布仍保留授权边界 |
| P2 / 对外分发触发 | 合集维护与发布规范 | 明确许可选择、版本/变更兼容说明、源码包校验和；不替用户选择许可证或推送发布 |

下一版可以继续保留六个入口，把新增内容放进按需参考、项目profile和检查器。是否新增skill应由新的独立触发职责决定。

## 六、应保留的设计决定

- 通用原则与项目参数分离，跨项目不预设48×48、视口或引擎版本。
- 约束、默认建议、局部例外分开，既有决定持续有效。
- 真实引擎测试、原始失败日志、检查范围快照和人工限制说明。
- 只管理本合集的安装/更新/卸载所有权，不接管其他技能。
- 不强制新的Autoload/事件总线/目录体系，不以目录或场景数量评价专业性。
- 不重复Superpowers通用流程，不为小任务引入整套平台发布验收。

工程标准化的下一步应让既有规则更容易执行、追踪和复验，同时保持当前任务范围和项目选择权。

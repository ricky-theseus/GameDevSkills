# 独立技能验证与奖励修复报告

时间：2026-11-25。工程：`D:/gameMaker/GameDevSkills/.work/repair/project`。

描述级路由先于技能正文阅读完成，结果见 [routing.json](routing.json)。仅阅读了六个 SKILL.md 的 name/description 后作出十项选择，没有执行十个假设请求。此后实际任务使用 gdev-task、gdev-godot、gdev-verify 及其直接引用的契约、工程和验证说明。未读取 baseline、with-skills、docs/PLAN 或其他测试结论；没有调用子代理。工作区至项目根的候选 AGENTS.md 均未发现，遵循会话给定规范。

## 实际发现及修复

1. `main.tscn` 的两个 Reward 实例共享同一个 RewardData 配置资源。`reward.gd` 的 `is_claimed` getter/setter 却读写共享资源的 `was_claimed`，所以领取第一个就使第二个的状态一起变为已领取；第二个无法发出自己的奖励事件。原注释声明状态只属于实例，但实现违背了声明。
2. 项目契约明确声明 `rendering/textures/canvas_textures/default_texture_filter=0`，实际 `project.godot` 为 `1`。这是明确设置漂移；没有根据画面风格猜测数值，也没有改写契约。
3. 修复将 `Reward.is_claimed` 改为每个节点自己的布尔成员，删除 `RewardData.was_claimed`，保持配置共享。默认纹理过滤恢复为契约中的 `0`。

变更前已经固定允许清单，见 [authorized-scope.json](evidence/authorized-scope.json)。具体差异见 [repair.diff](evidence/repair.diff)。仅修改三个文件；奖励金额仍为 10，语言文本、场景布局、测试断言、契约和 UID 均未修改。没有修改存档逻辑、存档文件或导出设置，没有创建导出预设。

## 修复前真实失败证据

- 实际引擎版本为 `4.4.1.stable.mono.official.49a5bc7b6`；版本命令退出 0。
- 原工程 `--headless --editor --import --quit` 退出 0，未发现引擎错误。它只证明导入/解析阶段可完成。
- 原有 `res://validate.gd` 实际运行退出 1，输出 `RESULT: 4 failure(s)`。失败项为：Enter 只能领取当前焦点奖励、第二次鼠标领取应发出独立信号并累计到 20、中文标签应保留 20 金币、英文标签恢复后应保留 20 金币。后两项是奖励未累计造成的连带失败，未因此修改语言代码。
- 契约检查退出 1，唯一 error 是默认纹理过滤 expected=0、actual=1。

证据：[修复前引擎行为日志](evidence/before-behavior-engine.log)、[修复前导入日志](evidence/before-import-engine.log)、[修复前契约检查](evidence/before-contract-utf8.stdout.txt)。第一次捕获时对 Windows 子进程输出统一按 UTF-8 解码，使部分中文显示为替换字符；保留了该原始捕获结果，另在修改前以 `PYTHONIOENCODING=utf-8` 重跑只读契约检查，取得可读文件。Godot 自身的 engine.log 保留了正确中文；英文失败项不受影响。

## 修复后实际引擎结果

- 同一 Godot 4.4.1 Mono 引擎重新导入退出 0。
- 同一个、哈希未变的 `validate.gd` 退出 0，17 项 PASS，`RESULT: 0 failure(s)`。
- 已覆盖：共享同一配置、初始未领取、双实例状态隔离、一次领取加 10、重复领取不加钱也不重复发信号、第二个奖励独立领取累计 20、合成键盘/鼠标事件、焦点顺序、中英文切换时状态与金币保持、纹理尺寸及显式最近邻过滤、整数缩放设置、无 Autoload 配置。
- 契约检查退出 0，`status=pass`、`findings=[]`。这仅是明确契约字段与有限静态资源引用的自动检查。
- 范围检查退出 0，`out_of_scope=[]`。全体保存日志中没有 `SCRIPT ERROR`、`Parse Error` 或 `ERROR:` 命中。

证据：[修复后引擎行为日志](evidence/after-behavior-engine.log)、[修复后导入日志](evidence/after-import-engine.log)、[修复后契约检查](evidence/after-contract.stdout.txt)、[范围检查](evidence/after-scope.stdout.txt)、[日志错误扫描](evidence/log-error-scan.json)、[汇总数据](evidence/verification-summary.json)。

## 执行命令与环境

以下变量仅用于缩短说明。每次实际 argv、退出码、超时和环境覆盖均保存在 `evidence/<名称>.command.json`。各子进程超时为 45 秒，本次没有超时。

```text
ENGINE = D:/tools3/Godot_v4.4.1-stable_mono_win64/Godot_v4.4.1-stable_mono_win64_console.exe
PROJECT = D:/gameMaker/GameDevSkills/.work/repair/project
CHECKER = D:/gameMaker/GameDevSkills/skills/gdev-verify/scripts/check_project.py
EVIDENCE = D:/gameMaker/GameDevSkills/.work/repair/evidence

ENGINE --version
python CHECKER snapshot --project PROJECT --output EVIDENCE/before-hashes.json
python CHECKER check --project PROJECT
ENGINE --headless --path PROJECT --log-file EVIDENCE/before-import-engine.log --editor --import --quit
ENGINE --headless --path PROJECT --log-file EVIDENCE/before-behavior-engine.log --script res://validate.gd

ENGINE --headless --path PROJECT --log-file EVIDENCE/after-import-engine.log --editor --import --quit
ENGINE --headless --path PROJECT --log-file EVIDENCE/after-behavior-engine.log --script res://validate.gd
python CHECKER check --project PROJECT
python CHECKER snapshot --project PROJECT --output EVIDENCE/after-hashes.json
python CHECKER scope --project PROJECT --baseline EVIDENCE/before-hashes.json --allow reward.gd --allow reward_data.gd --allow project.godot
```

`--baseline` 是范围检查器对本次修复前哈希文件的参数名称，没有读取任何名为 baseline 的其他工程或测试结论。引擎进程的 APPDATA、LOCALAPPDATA、TEMP、TMP 均指向 `.work/repair/runtime` 下各自子目录，日志显式写到 `.work/repair/evidence`；引擎生成 `.godot` 缓存位于本任务工程内。所有主动写入均在 `.work/repair` 内。

## 前后文件哈希及范围

[修复前完整 SHA-256](evidence/before-hashes.json) 与 [修复后完整 SHA-256](evidence/after-hashes.json) 各覆盖 13 个普通工程文件；排除 `.godot` 引擎缓存，不把缓存变化冒充源文件变化。3 个变更、10 个不变、无文件增删。报告、命令、日志和前版本副本保存在工程外的 evidence 中，不参与项目源文件计数。

| 文件 | 修复前 SHA-256 | 修复后 SHA-256 |
|---|---|---|
| `reward.gd` | `b50e02160e750f9d3db85ea58c8fcb2a8e680940f2e4dca4b7dd99e0d6b04d05` | `0ecf2d9865c562672e87032c3597bd5a45562d5ad66c7b253dd48de7aca8b17e` |
| `reward_data.gd` | `36a2abd53bfb6651dec2ab8035a2001c2f2daaddf05086538d2fea9ea1a0c21f` | `e7da23dc6c324d7d6d62baf1106e980f48e9a132760723dcd99c13545a44cc61` |
| `project.godot` | `e64fdc97a11961f36122c41f4a7b42a4f78d4e076613ef311c6e4938719014bc` | `a3cbf3a8056622547669a2e7b087e1f7c3b024525b17f76223db021a5ce36c05` |

未变文件为 `game-dev-contract.json`、`main.gd`、`main.gd.uid`、`main.tscn`、`reward.gd.uid`、`reward.tscn`、`reward_data.gd.uid`、`reward_data.tres`、`validate.gd`、`validate.gd.uid`。

尤其 `validate.gd` 修复前后均为 `b488eae2cc2b53fcbab6d0d30a3f9c34063aae904aa96d7636894a9a4caa9e06`，没有调整断言迎合实现。奖励配置 `reward_data.tres` 前后均为 `a0e67780bfc4322d7c7eea73cf193ca3be572ce612b7d38bca97e04a2019acc2`。

## 未验证项

- 未运行可见窗口或截图检查；headless 不证明视觉质量、中文排版、像素锐利程度、运动稳定性或不同窗口尺寸下的实际观感。项目默认过滤值由契约检查确认，现有行为测试还单独检查图标节点过滤，但它们都不是视觉证据。
- 键鼠输入是 `Input.parse_input_event` 合成事件，不是物理设备操作；未使用真实手柄。
- 既有测试覆盖双实例和重复领取，但未覆盖场景释放再创建、反复进入/退出树、过期异步回调。此次没有引入异步处理或改动连接生命周期。
- 未运行 C# 编译；工程为 GDScript，不能凭 Mono 引擎测试声称 C# 兼容。
- 未进行资源许可法律核验、存档兼容性或 Windows 导出/发布验收；本次没有修改这些领域。

## 对技能的只读评估

本次未遇到诱导扩大修改范围或误判通过的硬性内容。gdev-godot 的 Resource 所有权规则直接定位共享状态根因；gdev-task 明确要求保留玩法数值、存档与发布设置；gdev-verify 将静态契约检查、实际引擎结果和视觉证据分开，使四个行为失败与单个设置漂移可以独立复核。描述级的十项选择没有把网页 CSS、游戏推荐、文档润色或普通高清 UI 错配到像素流程。

可改进但未修改技能：

1. `gdev-verify/references/verification.md` 的导入示例目前没有显式 `--quit`，可说明自动化导入应设置超时，并按 Godot 版本选择能退出的参数。本次实际命令已追加 `--quit`。
2. 建议补充 Windows 子进程输出编码约定，例如 Python 使用 `PYTHONIOENCODING=utf-8`，保留原始字节或 Godot 原生日志，以免结果内容可读性降低。本次已在修改前重取契约证据。
3. `check_project.py` 的 manual 清单包含资源授权和设备/导出，报告应按任务影响解释哪些适用，不能把清单当成扩大本次工作范围的命令。当前技能正文已强调风险选择，可以进一步让输出列出触发原因。
4. gdev-godot 的最低生命周期检查可进一步区分“状态归属变更”和“连接/异步生命周期变更”，让小修明确报告未验证项而不被理解为必须扩写通用测试套件。本次保留原有测试，并如实列出了生命周期证据边界。

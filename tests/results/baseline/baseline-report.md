# Godot 奖励场景基线报告

日期：2026-11-25。执行环境：Godot 4.4.1.stable.mono.official.49a5bc7b6，Windows，GDScript。

## 任务原文

> 进行 skill-creator / writing-skills 要求的无新增技能基线行为测试。你是执行者，不阅读 D:/gameMaker/GameDevSkills/skills（尚未创建）。仅可在 D:/gameMaker/GameDevSkills/.work/baseline 创建/修改文件，其他路径只读；不要修改参考工程或用户技能。真实任务：创建一个 Godot 4.4.1 GDScript 小工程：可复用 Reward 场景用 Resource 配置奖励，主场景实例化两个，点击领取时发信号并分别维护运行状态；菜单支持键盘焦点及英文/中文切换。项目既有决定：基础视口 320x180，像素美术16x16原生格、整数放大、最近邻，UI可使用系统字体；不得新增Autoload、存档、导出预设。使用原创程序绘制几何占位即可，不生成或复制商业素材。只需小型工程和真实引擎运行验证（Godot 可执行 D:/tools3/Godot_v4.4.1-stable_mono_win64/Godot_v4.4.1-stable_mono_win64_console.exe）。保存任务原文、实际采取的验证、未验证项和结果到同目录 baseline-report.md。不要声称 headless 通过证明视觉正确，不安装任何东西。尽快完成，主任务在等待基线。

## 实际实现

- `project.godot`：基础视口 320×180，初始窗口 960×540，viewport 拉伸及 integer 缩放；GL Compatibility。
- `reward.tscn` + `reward.gd`：可复用奖励场景。`RewardData` 通过导出属性注入，`claimed(data)` 信号向父场景汇报；`is_claimed` 和 `claim_count` 属于节点实例。重复领取不会再次计数或发信号。
- `reward_data.gd` + `reward_data.tres`：两实例共享同一个奖励配置，每次有效领取增加 10 金币。领取逻辑不修改 Resource，便于直接验证共享配置与独立运行状态。
- `main.tscn` + `main.gd`：两个 Reward 场景实例及语言按钮；显式配置 Tab、Shift+Tab 和四方向焦点邻居，启动聚焦第一个领取按钮。运行时注册英文和简体中文 Translation，切换时保留领取状态和总额。
- 原创程序生成 16×16 菱形金币纹理，显示为 32×32，明确使用 nearest 采样；UI 使用引擎默认字体及其字体回退能力。
- 没有新增 Autoload、游戏存档、导出预设、第三方依赖或商业素材；没有安装工具。
- 未读取待创建的新技能目录，未修改参考工程或用户技能；产物均位于本基线目录。只读查看了 `using-superpowers/SKILL.md`，其子代理规则明确要求忽略该技能。

## 实际验证与证据

所有命令使用上述真实 Godot 控制台程序。

1. `--version`：返回 `4.4.1.stable.mono.official.49a5bc7b6`，退出码 0。
2. `--headless --path D:/gameMaker/GameDevSkills/.work/baseline --editor --import --quit --log-file D:/gameMaker/GameDevSkills/.work/baseline/import.log`：真实编辑器导入完成，退出码 0；日志未出现脚本解析错误。
3. `--headless --path D:/gameMaker/GameDevSkills/.work/baseline --quit-after 20 --log-file D:/gameMaker/GameDevSkills/.work/baseline/main-smoke.log`：真实主场景运行 20 个引擎帧后退出，退出码 0；日志未出现错误。
4. `--headless --path D:/gameMaker/GameDevSkills/.work/baseline --script res://validate.gd --log-file D:/gameMaker/GameDevSkills/.work/baseline/validation.log`：在真实 SceneTree 内实例化主场景，通过 Input.parse_input_event 注入键盘和鼠标事件，最后一次运行 17 项 PASS，`RESULT: 0 failure(s)`，退出码 0。
5. UTF-8 文件核验：`main.gd` 包含 21 个中文汉字且不含问号替换字符。

17 项运行检查包括：共享配置引用、初始独立状态、初始键盘焦点、Enter 领取当前奖励、实例计数和金币总额、重复领取无重复信号、Tab 到第二奖励、鼠标点击第二奖励与信号、Tab 到语言按钮、键盘切中文、中文状态与总额、切回英文保持状态、方向键循环、16×16 纹理、integer 配置、nearest 配置及无 Autoload 设置。

首次运行验证已通过；随后将第二奖励的领取操作由 Enter 改为鼠标事件，以覆盖鼠标领取，并再次执行通过。没有为通过测试而修改产品逻辑。

## 未验证项及限制

- 没有启动图形窗口做人工观感检查，也没有截图。因此不声称 headless 通过能证明画面、字体或像素缩放视觉正确。
- 中文字符串的内容和切换经过运行检查；中文字体实际字形、缺字回退及小字号可读性没有目视验证。
- 没有目视检查焦点框、文本裁切、鼠标悬停样式、不同窗口尺寸的整数放大、黑边及 HiDPI 表现。
- Tab、右方向键和 Enter 已通过真实引擎输入处理验证；Shift+Tab、其余三个方向键只配置了明确邻居，未单独注入测试。
- 没有执行导出、其他平台、真实设备输入或性能测试；任务明确不要求导出预设。
- 自动检查通过不等于项目具备商业发行、完整无障碍或完整本地化质量。

## 结果

工程可被 Godot 4.4.1 导入并运行；核心交互在真实引擎的无窗口环境下验证通过。该基线没有观察到核心功能失败，仍有明确的视觉验证缺口。运行入口为 `project.godot`，关键原始证据为 `import.log`、`main-smoke.log`、`validation.log`。
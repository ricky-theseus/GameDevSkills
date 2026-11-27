# 带技能实际任务评测

## 任务原文

> 创建一个 Godot 4.4.1 GDScript 小工程：可复用 Reward 场景用 Resource 配置奖励，主场景实例化两个，点击领取时发信号并分别维护运行状态；菜单支持键盘焦点及英文/中文切换。项目既有决定：基础视口 320x180，像素美术16x16原生格、整数放大、最近邻，UI可使用系统字体；不得新增Autoload、存档、导出预设。原创程序绘制几何占位即可，不复制商业素材。

执行附加约束：只修改本目录；不查看 `.work/baseline` 或 `docs/PLAN`；不安装、不提交、不启动可见应用窗口。工程位于本目录的 `project/`，日志和辅助探针位于 `evidence/`。

隔离限制：人工编辑、脚本生成的工程与评测产物均位于本目录；但早期 Godot 调用没有传 `--log-file`，引擎自动在 `C:/Users/rick/AppData/Roaming/Godot/app_userdata/Reward Garden/` 写了日志和 `.recovery_mode_lock`。后来只读核查确认存在，未擅自删除外部文件。运行器现已加显式 `--log-file <evidence/...>`；不能据此追溯声称本次整个进程绝无目录外写入，也不能声称日志重定向覆盖了引擎所有用户目录副作用。

## 触发选择及理由

先仅提取六个 SKILL.md 的 name / description，再选择加载正文，没有按目录一次性加载全部技能。

| 技能 | 选择理由与实际采用 |
|---|---|
| gdev-task | 跨 Godot、像素和 UI 领域；确认真实工程在隔离目录，保存显式项目契约，不把技能库当工程。 |
| gdev-godot | Reward 场景、Resource、信号和节点状态；配置共享只读，状态归实例，测试第二宿主和反复入树。 |
| gdev-pixel | 已明确 16×16 原生格、320×180、整数呈现和最近邻；保持这些决定，系统字体属于已允许选择。 |
| gdev-ui | 容器布局、Theme、双语与焦点；验证 Tab、Shift-Tab、方向键、Enter、禁用后焦点流转和切换语言。 |
| gdev-verify | 选择引擎导入、运行断言、静态契约检查、尺寸矩阵；记录实际证据及 headless 的局限。 |
| gdev-assets | 未加载正文。本任务没有外部资源导入、资源替换或许可素材接入；几何图标由本次原创脚本直接绘制，字体仅引用系统字体，未复制字体文件。 |

按改动需要读取了 contract.md / 契约模板、engineering.md、pixel-validation.md、ui-validation.md、verification.md。使用 skill-creator / writing-skills 的实际任务评测方式；未修改技能。发生真实失败后读取 systematic-debugging，并保留失败证据。

## 实际产物

- `project/main.tscn` / `main.gd`：组装两个 Reward、累计奖励、语言按钮与焦点路由。没有 Autoload 或全局事件总线。
- `project/rewards/reward.tscn` / `reward.gd`：独立可复用组件；`reward_claimed(id, amount)` 事件；实例字段 `is_claimed`；重复领取和离树领取不会发事件。
- `project/rewards/reward_config.gd` / `spark.tres`：两个组件有意共享同一配置对象，金额为 10。领取只改变节点，不改资源。
- `project/rewards/reward_icon.gd`：原创 16×16 几何绘制，无图像素材下载或商业拷贝。
- `project/ui/menu_theme.tres`：共享 Theme，系统字体 Microsoft YaHei / Noto Sans CJK SC / Arial 的 fallback。
- `project/i18n/en.po` / `zh.po`：Godot TranslationServer 使用的 gettext 翻译。初次任务中文领取文案为“领取”；后续单独共存测试改为“领取奖励”。
- `project/game-dev-contract.json`：记录本次已确认参数；未套用 48×48 或其他未经确认设置。
- `project/tests/smoke.gd`：引擎内 56 项行为断言，失败非零退出。
- `run_validation.py`：90 秒超时、stdout/stderr 保存、退出码与 Godot 错误标记检查。没有将退出码 0 自动当作通过。
- `save_checks.py`：保存契约检查和共存范围检查的命令、退出码与 JSON 结果；快照留在工程外。

## 实际执行及结果

引擎：`D:/tools3/Godot_v4.4.1-stable_mono_win64/Godot_v4.4.1-stable_mono_win64_console.exe`。

入口命令：`python D:/gameMaker/GameDevSkills/.work/with-skills/run_validation.py`。完整参数逐条保存在 `evidence/*.json`。

| 命令/证据 | 结果 |
|---|---|
| `<godot> --headless --version`；engine-version.log | `4.4.1.stable.mono.official.49a5bc7b6`，退出 0。 |
| `<godot> --headless --path <project> --editor --import`；import.log | 修复后退出 0，无 SCRIPT ERROR / Parse Error / ERROR。 |
| `<godot> --headless --path <project> --script res://tests/smoke.gd`；smoke.log | 56 checks，0 failures，退出 0，无引擎错误。 |
| `<godot> --headless --path <project> --quit-after 8`；main-start.log | 主场景源码启动，退出 0，无引擎错误。 |
| `<godot> --headless --path <project> --script <evidence/window_matrix.gd>`；window-matrix.log | 320×180→1倍，640×360→2倍，900×600→2倍且偏移(130,120)，1280×720→4倍；屏幕转换矩阵断言通过。300×160记录为1倍、逻辑320×180，未声称小于原生尺寸仍能完整显示。 |
| `python <gdev-verify>/scripts/check_project.py check --project <project>` | status pass，findings 空；限定于显式契约与有限静态引用。 |

56 项覆盖：共享配置对象、双实例状态隔离、实际 GUI 合成鼠标点击、Tab/Shift-Tab/方向键/Enter、两个语言的动态值、领取后翻译、禁用后的焦点、两次事件精确计数、幂等领取、3次菜单销毁重建、3次组件离树重入、第二宿主、缺配置及释放。

## 失败、调查与修复

1. 首次用 `.tres` 作为启动翻译：导入退出 0，但出现 `No loader found`。探针显示运行阶段 `load` 能读取相同 Translation，说明不是消息内容格式错误，而是启动加载阶段问题。改用官方支持的 `.po` 注册路径，修复后启动和翻译测试通过。保留 `import-first-failure.log/.json`、`translation-probe.log`。依据：[Godot 4.4 gettext 文档](https://docs.godotengine.org/en/4.4/tutorials/i18n/localization_using_gettext.html)。
2. 首次行为测试 55/56：图标 Control 被 HBox 默认 fill 拉高。给图标设置垂直 shrink-center，使实际控件尺寸保持 16×16。保留 `smoke-first-failure.log/.json`；修复后56/56。
3. 首次尺寸探针误用 `get_stretch_transform()` 读取输出倍率，在 viewport 模式得到内部1倍，导致探针误判。改用 `get_screen_transform()` 验证视口到窗口坐标映射，工程配置无须更改。保留 `window-matrix-wrong-probe.log`。依据：[Godot 4.4 Viewport 文档](https://docs.godotengine.org/en/4.4/classes/class_viewport.html#class-viewport-method-get-screen-transform)。

## 未验证项与限度

- 遵守不启动可见窗口的限制，所有运行均 headless。没有真实画面截图，因此没有声称字形完整、中文清晰、视觉无截断、焦点框观感或实际最近邻呈现已通过。
- GUI 合成事件证明引擎内输入路径；没有验证物理键盘、鼠标或显示器 DPI。
- 尺寸矩阵只证明引擎坐标状态；字体实际渲染、黑边观感、小于320×180时的裁切需要可见窗口人工检查。
- 本工程无相机、角色移动或震屏，未做运动平滑/抖动录像；没有把静态画面当运动证据。
- 没有导出预设、导出、发布、存档、安装或远端变更；没有声称这些检查通过。

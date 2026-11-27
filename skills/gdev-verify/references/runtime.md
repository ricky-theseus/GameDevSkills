# 隔离 Godot 运行检查

在工程外的全新输出目录运行：

```powershell
python skills/gdev-verify/scripts/inspect_project.py --project PATH --godot GODOT_CONSOLE --output OUTPUT
```

可传 `--contract CONTRACT.json`，默认读取工程根 `game-dev-contract.json`。`--render` 使用真实窗口渲染器；默认 headless。只使用受信任工程：复制和用户目录重定向不是 OS 安全沙箱，工程脚本仍具有当前用户权限。工程和输出根及其父路径不允许符号链接或 Windows junction。输出不能位于工程内、不能包含工程，也不能复用非空目录。

存在契约时，启动引擎前先复用静态工具的完整契约结构校验；不执行静态资源、设置等其他规则。`engine_version` 声明非空版本时，用实际 `--version` 输出比较，允许该版本的官方构建后缀；不匹配返回 1 并停止导入/实例化。省略或 null 时记录未声明版本约束。engineering fixture 显式使用 null，供 4.4.1 与 4.5.1 两版矩阵复用。

包装器复制源文件，排除 `.git`、`.godot`、`__pycache__`、`.work`，拒绝其他链接。Windows/Linux 的 APPDATA、LOCALAPPDATA、XDG 数据/配置/缓存及临时目录均重定向到输出根，不修改 HOME 或 USERPROFILE；复制品 override.cfg 仅强制关闭自定义 user:// 目录以防目录名逃逸。macOS 因尚无不修改 HOME 的可靠隔离方案，启动引擎前返回 2。显式比对引擎实际 user:// 路径、源文件前后哈希；不复制旧用户存档。探针保留 `_gdev_` 文件名前缀，发生冲突拒绝运行。

`runtime` 是可选契约键，结构如下，不声明就不擅自增加场景或预算：

```json
{"runtime":{"scenes":["res://main.tscn"],"properties":[{"scene":"res://main.tscn","node":"Sprite2D","property":"texture_filter","expected":1}],"ui":[{"scene":"res://main.tscn","node":"Menu/Button","locales":["en","zh"],"require_focus":true,"require_fit":true,"glyphs":"测试"}],"performance":{"scene":"res://main.tscn","frames":120,"warmup_frames":30,"max_frame_p95_ms":25.0,"max_memory_mb":256.0}}}
```

场景实例进入场景树后，固定等待至少 3 次 process_frame 信号，再等待 60ms，随后检查属性。process_frame 在节点 _process 前发出，因此三个信号确保至少跨过两次节点处理，避免慢首帧耗尽计时等待后过早采样。这里没有失败重试，单个引擎进程仍受 90 秒超时限制；更长异步流程应由工程显式组织到该检查点，不把此探针当作完整游戏遍历。JSON 标量直接比较；Vector、Color、Rect2 属性的 expected 使用 Godot `str()` 形式，例如 `"(2.0, 2.0)"`。Resource 对象等不可直接用 JSON 表达的属性应公开布尔自检结果。

引擎执行导入并实际加载常见纹理、音频、字体和 Resource；其他导入器未声明覆盖。UI 检查每种 locale 的程序焦点获取、最小尺寸、父控件边界和 Button 单行文字尺寸；glyphs 使用当前主题字体的 has_char，包括回退字体。locales 省略时检查当前语言，声明时必须非空。这里只验证声明字符；翻译后的全部字符、RichTextLabel、自动换行、遮挡、焦点环、模态输入拦截、手柄/触摸可用性需专用测试或人工检查。

性能帧 p95 是主循环墙钟间隔，包括限帧和调度；headless 只作逻辑回归。内存取 Godot MEMORY_STATIC，不代表进程 RSS 或显存。`--render` 也不能代表目标设备、GPU 计时或平台认证。预算失败返回 1；设置/复制/引擎缺失/90 秒单进程超时返回 2；有声明但无法执行的检查不算通过。输出 JSON 含规则 ID、目标、适用性、状态、证据、工具版本/哈希、源与契约哈希、not_checked/manual。输出根保存 import/runtime 日志、probe.json 和 report.json。stdout 也是完整 UTF-8 JSON。

原创 `tests/fixtures/engineering` 包含局部 nearest 过滤/2倍缩放、移动相机整数采样、模态程序焦点和双语言长文本、取消 await、嵌套 Resource 深复制、损坏存档默认值及 v1→v2 迁移。测试通过修改真实工程生成过滤、共享状态、取消、迁移、焦点、溢出、相机、坏存档、缺字和内存预算错误，要求非零退出和失败规则。zh 测试使用加长拉丁文字避免依赖系统中文字库，不代表中文字符覆盖通过。

```powershell
$env:GODOT_BIN='PATH_TO_GODOT_CONSOLE'
$env:RUNTIME_EVIDENCE_DIR='NEW_EVIDENCE_DIRECTORY'
python -m unittest discover -s tests -p test_runtime.py
```

未设置 GODOT_BIN 时只执行边界测试，引擎测试明确跳过；不能宣称运行验证完成。RUNTIME_EVIDENCE_DIR 可选，设置后保存各个正常/变异运行的独立副本和日志，必须指定全新目录。

运行回归还将首个 _process 延迟 100ms，要求该合法 slow-first-frame 版本通过，再恢复源码执行原有十种错误变异；该版本的独立目录同样随 RUNTIME_EVIDENCE_DIR 保留。

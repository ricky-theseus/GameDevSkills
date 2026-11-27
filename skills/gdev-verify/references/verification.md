# 工具与证据

Python 3.10+、仅标准库。运行所在 skill 下的脚本，路径用绝对路径或以 skill 目录为工作目录：

```text
python scripts/check_project.py check --project <工程根>
python scripts/check_project.py snapshot --project <工程根> --output <工程外的快照.json>
python scripts/check_project.py scope --project <工程根> --baseline <快照.json> --allow ui/panel.gd --allow ui/panel.tscn
```

`check` 只读，不启动引擎，不生成 `.godot`。JSON 中 error=确定违反、review=无法自动判定、exception=已记录局部例外。退出 0 仅表示自动子集通过，1=确定失败，2=不完整/参数错误。总是保留人工检查项。契约缺失时仍查引用但返回 incomplete。PNG 检查覆盖块结构、CRC 和受限解压扫描行；真实解码仍由引擎确认。声明了 engine_version 时传入实际 `--engine-version <godot --version 的输出>`，缺实测版本就不能把版本约束记为已验证。

引用检查识别显式 main_scene、文本 `.tscn/.tres` 的 ext_resource 及 GDScript 字面量 load/preload；GDScript 扫描不是语法解析器，疑似缺失引用列为 review，避免把注释/字符串内代码样例误判为确定错误。二进制、动态路径及 UID-only 引用需引擎处理。脚本不代替 Godot 解析器、类型检查、运行测试或所有权审查。范围快照比较普通项目文件（排除 `.git`、`.godot`、Python 缓存）；变更允许表是本次任务实际授权列表，不能事后扩大来掩盖越界。快照放工程外，避免自身入账。

匹配版本的 Godot 命令示例（先 `--version`）：

```text
<godot> --headless --path <隔离工程> --editor --import --quit
<godot> --headless --path <隔离工程> --script res://tests/smoke.gd
<godot> --path <隔离工程>
<godot> --headless --path <隔离工程> --export-debug <已存在预设> <工程外输出>
```

引擎导入会写缓存，执行已有工程前遵循项目授权；只读审查时复制允许的最小测试样本，不能复制商业内容。运行脚本必须自己断言并非零退出；默认空场景运行不能证明功能。设合理超时并保存 stdout/stderr；检查 `SCRIPT ERROR`、`Parse Error`、`ERROR:`。Windows 子进程统一 UTF-8 解码，本检查器显式输出 UTF-8。实际界面验证注明尺寸/输入路径及图片证据。

隔离工程不自动隔离引擎的 AppData/user:// 日志或 recovery lock。严格隔离时将测试子进程的 APPDATA/LOCALAPPDATA/TEMP/TMP 指向隔离目录，并用 `--log-file` 指定日志位置（其他系统按平台目录处理）；不要更改宿主 HOME 或实际项目存档配置。目标字体、模板或环境因隔离缺失时明确报告，不悄悄使用其他版本。

工具输出的 manual 列表是候选人工检查，按本次风险解释哪些适用，不意味着全部执行或扩大任务。

跨语言 PO key/占位符、资源帧与导入侧车、显式模块依赖边界通过 [契约](../../gdev-task/references/contract.md) 按需启用。引擎检查入口为 [inspect_project](runtime.md)，CI 接入规则见 [CI 与工具发现](ci.md)。静态 coverage 的 metadata-only/not-run 不能冒充运行规则通过。

导出需要同版本 export templates、目标 SDK/签名条件和既有 preset。缺任何一项报告 blocked/not-run；可做源码启动或解析替代，但不能称“导出通过”。发布/上传独立于导出检查，不能自动执行。

官方：[Command line 4.4](https://docs.godotengine.org/en/4.4/tutorials/editor/command_line_tutorial.html)、[Exporting projects 4.4](https://docs.godotengine.org/en/4.4/tutorials/export/exporting_projects.html)（教程有更新提示，参数以实际 `--help` 和目标平台文档复核）。

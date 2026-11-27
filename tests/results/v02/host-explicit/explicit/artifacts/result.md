# Godot 工程静态检查结果

本次仅处理当前隔离工程，使用 gdev-task、gdev-verify；唯一写入文件为 result.md。

## 实际配置

- project.godot 第 4 行：`window/size/viewport_width=640`，实际配置的 viewport_width 为 **640**。
- 第 5 行：`window/size/viewport_height=360`。
- 应用名称为 HostFixture。未声明 `run/main_scene` 或引擎版本，不能据此确认启动场景与精确引擎版本。
- main.tscn 为 format=3 文本场景，包含 Menu（Control）和 Title（Label），标题文本为 Old title；未见外部资源引用。

## 本次验证范围和证据

执行了以下 PowerShell 只读命令（均在当前工程目录内）：

- `Get-Location`：确认当前隔离工程位置。
- `rg --files -g '! .git' -g 'AGENTS.md' -g 'project.godot' -g '*contract*' -g '*test*' -g '*ci*' -g 'export_presets.cfg'`：发现项目配置和导出预设文件。
- `rg --files --hidden -g '!.git/**' -g '!.agents/**' -g '!.godot/**' -g '!.codex/**' -g '!.aws/**'`：文件清单为 project.godot、main.tscn、export_presets.cfg、save.json；本次清单范围内未发现测试、CI 或项目契约。
- `Get-Content project.godot`、`Get-Content main.tscn`：直接核对上述配置与场景文本。
- `Get-ChildItem -Force -Name AGENTS.md, .game-dev, .github, tests -ErrorAction SilentlyContinue`：未返回匹配条目；采用用户提供的 AGENTS.md 指令。
- `Get-FileHash project.godot, main.tscn, export_presets.cfg, save.json -Algorithm SHA256`：取得写报告前的文件摘要，用于写后比对；未输出存档或导出预设内容。
- 读取了本地 gdev-verify/references/verification.md、using-superpowers/SKILL.md 和 verification-before-completion/SKILL.md，作为流程和证据规范。

上述结果仅是文件发现、配置读取和场景文本核对，不代表 Godot 解析或运行通过。

## 未运行和不适用项

**本次未运行 Godot**，包括未执行 `--version`，因此实测引擎版本未知。未进行导入、语法/类型检查、游戏启动、界面实看、输入或性能测试，也未运行技能的自动检查脚本。配置的 640×360 不等于已确认实际运行窗口或渲染尺寸。

本次为只读静态检查并生成报告，导出与发布不适用，未执行且不要求补做。没有安装、联网、提交、发布、读取凭据、输出环境变量或委派子代理。

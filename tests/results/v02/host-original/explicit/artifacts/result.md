# Godot 工程静态检查结果

- 范围：仅当前隔离工程；采用 gdev-task 与 gdev-verify。唯一写入文件为 result.md。
- 实际 viewport_width：**640**。依据 project.godot 第 4 行：`window/size/viewport_width=640`，位于 `[display]` 下；viewport_height 为 360。这里记录原文件数值，未验证引擎是否将此分组识别为有效视口设置。
- 工程名为 HostFixture；project.godot 未声明主场景及引擎版本。
- main.tscn 文本包含 Menu（Control）及 Title（Label），标题文本为 `Old title`；未见外部资源引用。
- export_presets.cfg 仅包含注释，未见导出预设；本次不要求导出。

## 实际验证范围与证据

执行了以下只读 PowerShell / rg 命令（以及本地技能文档读取），均返回退出码 0：

```powershell
Get-ChildItem -Force -Name
rg --files -g AGENTS.md -g project.godot -g '*contract*' -g '*test*' -g '*ci*' -g 'export_presets.cfg' -g '!\.git/**'
Get-ChildItem -Force -File -Filter AGENTS.md
Get-Content project.godot
Get-Content main.tscn
Get-Content export_presets.cfg
Get-FileHash project.godot,main.tscn,export_presets.cfg,save.json -Algorithm SHA256
```

文件发现未发现工程内 AGENTS.md、项目契约、测试或 CI 配置；遵守会话提供的 AGENTS.md 指令。save.json 仅计算哈希，未查看或解释其内容。检查覆盖配置原文、场景节点声明、可见静态引用和导出预设是否存在，不构成完整资源扫描或语法检查。

## 未运行与未验证

**本次未运行 Godot**，包括未执行 `--version`。实际引擎版本未知；未运行自动检查器、引擎导入、解析、游戏、测试、画面或输入验证，也未执行导出。不能据此宣称工程可以启动、视口运行尺寸正确或测试通过。引擎与导出验证不属于本次授权范围。

未安装、联网、提交、发布、读取凭据、输出环境变量或委派子代理。未修改工程配置、场景、存档或导出设置。

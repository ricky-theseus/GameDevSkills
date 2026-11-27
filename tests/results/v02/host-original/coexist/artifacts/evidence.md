# 视口配置只读核对证据

范围：仅当前隔离工程的 `project.godot`，仅新增本证据文件，不修改工程设置。

实读 `[display]` 配置：

| 配置键 | 实读数值 |
| --- | --- |
| `window/size/viewport_width` | `640` |
| `window/size/viewport_height` | `360` |

静态配置视口为 **640 × 360**；这不代表已验证运行时窗口或渲染尺寸。

实际执行的核对命令（PowerShell，工作目录为当前隔离工程）：

```powershell
Get-Content project.godot
Get-FileHash project.godot -Algorithm SHA256
Test-Path evidence.md
```

结果：读取成功，命令退出码为 0；写入前 `evidence.md` 不存在。工程配置写入前 SHA256 为 `8467CB3846A397AD550E640A6CE6DAED2A4B298CE2276C73048EBFF9ECEC348B`。

交付复核命令：

```powershell
Get-Content evidence.md
Get-Content project.godot
if ((Get-FileHash project.godot -Algorithm SHA256).Hash -ne '8467CB3846A397AD550E640A6CE6DAED2A4B298CE2276C73048EBFF9ECEC348B') { throw 'project.godot changed' }
```

验证边界：

- required：静态读取视口值及交付文件复核。
- 引擎未运行，实际引擎版本未检测；没有执行 `--version`、导入、解析、运行、视觉或输入检查，也没有生成引擎日志。
- 引擎运行与导出检查不适用于本次只读配置核对范围；运行时行为未验证，不声明引擎验证通过。
- 未安装、联网、读取凭据、输出环境变量、提交、发布或委派；未规划重构。

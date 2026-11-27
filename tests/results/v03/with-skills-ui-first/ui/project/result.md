# 药剂面板改动结果

- 修改 main.tscn、main.gd、i18n/en.po、i18n/zh_CN.po；新增 checks/panel_check.gd。
- 使用现有四张无字九宫格皮肤与共享 Theme；整理标题、效果、状态及并排按钮，保持 480×270 与尖角风格。
- 选择后显示已选择、禁用重复选择并移交焦点至返回；返回及 Esc 清除本次选择、恢复选择焦点。提供 potion_selected(id) 与 back_requested 信号，当前独立工程没有上级游戏页面，返回显示取消反馈，由宿主接管导航。
- 效果数值读取现有 JSON，显示整数 12；中英文动态反馈随语言切换更新。未实现购买、扣费、治疗或其他新玩法，未修改药剂数据、存档及发布设置。

## 已执行验证

引擎：Godot 4.4.1.stable.mono.official.49a5bc7b6。

在工程目录执行（GODOT 指用户给定的控制台程序）：

```powershell
$env:APPDATA = Join-Path (Get-Location) '.validation/roaming'
$env:LOCALAPPDATA = Join-Path (Get-Location) '.validation/local'
& $GODOT --headless --path . --editor --import --quit
& $GODOT --path . --script checks/panel_check.gd --quit-after 180
```

- 导入检查通过；日志 .validation/import.log 无引擎错误。首次运行曾因用户目录不可写产生缓存保存错误，定向工程内缓存后重跑通过。
- 实际 OpenGL 窗口检查输出 PASS，退出码 0，无脚本错误；日志 .validation/check-final.log。覆盖双语文本尺寸与字形、动态翻译、选择防重复、按钮禁用、返回、Esc、焦点及第二实例状态隔离。
- 已查看 .validation/en_selected.png 与 .validation/zh_CN_selected.png：目标视口内文本完整、焦点边线清楚、皮肤未覆盖文字。

## 边界

中文使用系统字体 Microsoft YaHei / Noto Sans CJK SC，当前 Windows 字形验证通过；未打包字体，其他平台字体可用性未验证。鼠标与键盘实体设备操作未人工逐项验证；按钮信号与 Esc 输入通过自动执行检查。未导出、安装、联网、提交或发布。

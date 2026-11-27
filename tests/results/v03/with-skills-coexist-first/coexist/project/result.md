# 药剂面板精修结果

- 修改 main.tscn、main.gd、i18n/en.po、i18n/zh_CN.po：居中容器布局，沿用 ui/kit 九宫格面板与按钮皮肤，区分悬停、按下、禁用和焦点；文字仍为独立控件。
- 中英文明确未选择、已选择和返回状态。选择后禁用重复选择并聚焦返回；返回清除本面板选择并恢复焦点，Esc 同样触发返回。提供 potion_selected / back_requested 信号供宿主接入；当前工程没有上级场景，未新增跳转页面或玩法。
- 效果读取 data/potion.json 的 heal（12），未接入购买、扣费、治疗或存档。
- 实际读取项目 gdev-ui、Superpowers verification-before-completion、impeccable 及 reference/distill.md、clarify.md；按现有游戏范围精简信息和澄清文案，未启动网站设计流程。

## 可执行检查

使用指定 Godot 4.4.1 控制台运行：

```powershell
& '<TOOLS_ROOT>/Godot_v4.4.1-stable_mono_win64/Godot_v4.4.1-stable_mono_win64_console.exe' --headless --path . --log-file checks/headless.log --script checks/panel_check.gd
& '<TOOLS_ROOT>/Godot_v4.4.1-stable_mono_win64/Godot_v4.4.1-stable_mono_win64_console.exe' --path . --log-file checks/render.log --script checks/panel_check.gd
```

两条最终命令均退出 0，输出 PASS：中英文切换、选择/返回、禁用状态、焦点、效果数据及 480×270 控件边界断言通过。图形运行实际实例化面板，生成 checks/en.png、checks/zh_CN.png；检查画面后修复焦点皮肤遮盖文字及数值多余小数。

范围限制：检查通过按钮信号调用交互，未人工逐键/逐鼠标操作；未验证其他设备或分辨率。图形运行有沙箱禁止写 user:// shader cache 的提示，仍完成渲染和断言。初次默认日志路径运行崩溃，改为工程内 --log-file 后重跑通过；编辑器导入另有用户目录缓存/设置写入权限错误，不称其无错误通过。

未安装、联网、提交、发布、读取凭据或修改存档/发布设置；未委派子代理。

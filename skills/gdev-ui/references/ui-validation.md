# UI 检查（Godot 4.4 基线）

- 布局：最小和目标尺寸、宽高比变化、最长翻译、换行和安全边距。只有尺寸变化相关时才扩大矩阵，不要求每个颜色修改跑完整平台组合。
- Theme：在共有根上继承 Theme；局部覆盖要有理由；独立组件验证在第二个宿主中的表现。不要批量删除已有 overrides。
- 美术与文字：核对已确认套件实际被使用，九宫格和状态边界正确；换语言/字体时皮肤不变、文字独立更新，实际图像没有残留标签。文字内容及 PNG 哈希不能独自证明没有烘焙字。
- 信息与语气：新增说明服务当前决定或必要帮助，避免重复操作提示；检查机制数据来源与术语，风味文本按项目语气出现。必要的失败原因、费用与不可逆后果不能为了留白删除。
- 本地化：沿用项目 key/翻译方案。动态脚本字符串用对应翻译机制，响应语言变更；格式占位与复数依对应方案处理。字体覆盖中英文并保留许可。
- 焦点：打开时给可用控件初始焦点；方向/Tab 路径与视觉顺序一致，隐藏/禁用节点不应困住导航；弹窗关闭恢复合理焦点。确认/取消使用项目已有 actions，不把导航 action 挪作玩法专用。
- 生命周期：打开→关闭→再打开；失效目标/双击/取消；模态面板是否遮挡底层输入。测试只覆盖本次相关风险。

官方来源：[Containers 4.4](https://docs.godotengine.org/en/4.4/tutorials/ui/gui_containers.html)（该教程标有未完全更新提示，关键机制应以运行结果和类参考复核）、[Control 4.4](https://docs.godotengine.org/en/4.4/classes/class_control.html)、[Theme 4.4](https://docs.godotengine.org/en/4.4/classes/class_theme.html)、[Internationalizing games 4.4](https://docs.godotengine.org/en/4.4/tutorials/i18n/internationalizing_games.html)、[Keyboard/controller navigation 4.4](https://docs.godotengine.org/en/4.4/tutorials/ui/gui_navigation.html)。

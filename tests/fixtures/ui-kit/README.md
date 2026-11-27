# 原创物品选择 UI fixture

这是 v0.3 的独立测试工程，物品、数值、英文和德文均为本工程自建示例，不属于用户游戏。`kit/` 的 7 张 PNG 由 `generate_kit.py` 的几何规则生成；未使用、下载或复制商业 UI 素材。生成器是可编辑来源，修改后可用 `python tests/fixtures/ui-kit/generate_kit.py` 重建。

## 组件与内容

- `kit_theme.tres` 复用 16×16 无字皮肤，通过 `StyleBoxTexture` 的四侧 4 px 切片提供面板与按钮 normal、hover、pressed、disabled、focus 状态。24×24 小刀图标独立于文字，纹理使用 nearest 采样。
- `main.tscn` 使用真实 Button、Label、Container，标题、动作、机制与可选风味分别排版。皮肤纹理不承担标签；使用 Godot 内置默认字体，字号由 Theme 独立配置，并由运行契约检查声明的字形。未打包、复制或安装外部字体。
- `en.po`、`de.po` 独立保存译文；德文包含长名称、机制句子和 ü/ö/ä/ß 等字形检查。机制的伤害 12、持续 3 秒和所需等级只来自 `items.json`；完整句子使用命名占位符，整数不显示无意义的小数。
- 当前只提供一件可装备物品及一件锁定物品。禁用条件由示例玩家等级决定。按钮使用短动作词，不添加常驻操作教程；风味句可以独立移除。

## 执行与证据

始终使用全新的工程外输出目录；runner 复制来源，再隔离 APPDATA、LOCALAPPDATA、XDG 和临时目录。不会改写 HOME，不向来源工程导入 Godot 缓存，执行前后比较来源文件 SHA-256。输出包含原始日志、行为报告、通用运行契约报告及可选截图。

```text
python tests/fixtures/ui-kit/run_fixture.py --godot <Godot-executable> --output <fresh-evidence-directory> --mutations --render
```

CI 可省略 `--render` 执行 headless 行为检查；有图形环境时加上该参数生成 `en.png`、`de.png`。标准单测入口：

```text
GODOT_BIN=<Godot-executable> python -m unittest discover -s tests -p test_ui_fixture.py -v
```

在 PowerShell 中先设置 `$env:GODOT_BIN`。不设置该变量时单测明确 skip；直接 runner 缺少引擎时返回 blocked，不能据此宣称引擎验收通过。通过 `UI_FIXTURE_EVIDENCE_DIR` 可保存单测原始证据，目录同样必须为全新或空目录。

`validate.gd` 校验实际翻译字符串、机制变量、Theme 纹理引用与复用、文字控件类型、可见性、面板视口边界、换行、Tab/反向 Tab、Enter、锁定物品点击无效、关闭后的焦点归还及反复打开。`game-dev-contract.json` 另外调用已有运行探针检查 en/de 各声明控件的最小尺寸、父矩形、字体字形及焦点。

五种隔离错误变体必须分别触发预期行为断言，导入错误或脚本异常不算检出：移除 Theme、以 TextureRect 替换风味 Label、使用错误翻译 key、显示错误伤害值、打开时交给错误按钮焦点。

## 验收边界

`image-replaces-text` 只证明将声明的文本控件替换成图片会被检出；不是 OCR 或像素烘焙文字检测。无字素材需结合生成来源与实际图像审阅确认，风格与状态清晰度也需看真实截图。自动检查不证明审美或文案质量。

当前测试语言仅 en/de；没有测试 CJK、RTL、手柄、触屏、物理键盘或目标设备。键盘/鼠标行为使用 Godot 输入事件注入；截图与 headless 结果分开报告。

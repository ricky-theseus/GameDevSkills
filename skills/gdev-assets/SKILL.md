---
name: gdev-assets
description: 游戏美术生成与交付管线、参考图到原生重绘、风格基准复用、来源记录及 Godot 导入管理；用于游戏贴图、图集、UI 皮肤、字体等资源制作与接入。非游戏图片编辑无需加载。
metadata:
  version: "1.0.0"
  collection: "game-dev-skills"
  compatibility: "Godot 4.x；工具需 Python 3.10+，运行检查需匹配项目的 Godot。"
---

# 游戏资源交付

**MUST** 先读取项目已有交付规格，保留原始素材与许可证据。参考项目只读不等于允许复制其代码/商业素材。资源替换不得静默改变命名、锚点、动画含义或关联玩法数值。

**DEFAULT** 在工作文件与运行时交付之间建立可追溯关系；版本策略沿用项目现状。先试一个实际接入样本再批量处理。用 [交付模板](assets/asset-delivery.md) 记录本次确实涉及的字段；像素资源再用 `gdev-pixel`。

制作新像素素材时读取 [生成与原生重绘](references/pixel-production.md)：默认生成图作参考，在 Aseprite 原生尺寸重绘，再交付可编辑源文件和导出图。已有项目采用另一条已确认路线时沿用，不强制重做旧素材。缩图、减色或一次 Aseprite 批处理均不能证明已经重绘。

先读取项目既有风格规范及已确认原生样本，再区分风格、主体和构图参考；未经确认的生成候选不能自动成为下一轮基准。规格缺失时用 [风格模板](assets/pixel-style-profile.md) 只补本次需要的字段，不另建同义规范。生成参数不能替代实际画面对照。

UI 交付先找已确认套件：提供无字皮肤、独立图标和所需状态，按钮标签、数值与说明留给真实文本控件；详情见 `gdev-ui`。品牌字标等例外限定对象与语言范围，不能把整张概念图当成可用 UI。

Godot 4 的纹理过滤主要位于 CanvasItem / 项目设置，不照搬 Godot 3 的 import filter 指令。核对压缩、alpha 边缘、mipmap、平铺和尺寸变化对用途的影响。源文件、必要 `.import` 设置、资源 UID 按项目版本控制规则保留；`.godot` 是可再生缓存，不拿它作交付源。

自动验证采用 `../gdev-verify/scripts/check_project.py check --project <工程> --engine-version <实际版本>`：检查契约声明的 PNG 结构、尺寸/图集/帧边界、哈希、来源字段、源文件关系与导入侧车设置；可选像素策略另检查可见颜色、色板和 alpha，见 [像素策略](../gdev-pixel/references/palette-checks.md)。源数据存在不证明授权有效或实际导入正确。实际解码、运行属性和场景依赖用 [隔离运行检查](../gdev-verify/references/runtime.md)。遮挡、可读性、风格、动画节奏、接缝和 alpha 黑边需要真实引擎画面复核。

**EXCEPTION** 非规则图集、留边/裁切、旋转打包不能套用帧尺寸整除检查；使用图集元数据和引擎播放验证，契约不填写 `frame_size`。多种分辨率资源可共存，但说明分组及显示倍率。

官方依据：[Importing images 4.4](https://docs.godotengine.org/en/4.4/tutorials/assets_pipeline/importing_images.html)。音频/字体只共用交付与来源原则，编码/字体导入选项应查项目版本对应文档。

# 像素验证（Godot 4.4 基线）

1. 原生密度：比较同类物体在世界中的尺度与像素颗粒；记录素材到世界的倍率、图集帧/锚点。放大图不能代替原生交付图。
2. 视口：低分辨率世界通常适合 viewport stretch；希望几何/UI 用输出分辨率时可能选择 canvas_items 或 SubViewport。根据现有渲染结构选用，不能只改一个设置就宣称像素正确。
3. 缩放：Godot 4.2+ 提供整数 stretch scale mode；基线 4.4 使用 `display/window/stretch/scale_mode="integer"`。用原生、整数倍、非整数大小窗口和不同长宽比验证黑边/裁切策略。小于基础视口时单独检查。
4. 采样：Godot 4.4 项目 `rendering/textures/canvas_textures/default_texture_filter=0` 表示 nearest；CanvasItem 的 `texture_filter` 枚举不是同一数值表，不能互抄。局部覆盖、材质、SubViewport 和导入 mipmap 都可能改变结果。
5. 字体：像素字体按原生字号/整数倍率、hinting/抗锯齿/字距验证；系统字体或高分辨率文字单独评价可读性。检查中英、数字、缺字 fallback 和实际许可，不用 nearest 纹理设置代替字体检查。
6. 相机：沿 X/Y 和斜向移动、慢速跟随、缩放、震屏验证边缘稳定性。模拟坐标可保留小数，显示取整要在一致坐标空间处理；不要盲目同时打开多种 snap 开关。录制运动或实际观察，静态截图只证明单帧。

证据注明引擎版本、窗口尺寸、模式、截帧/录像或人工观察步骤。自动检查通过后仍列出未做的运动/字体/显示器检查。

官方来源：[Multiple resolutions 4.4](https://docs.godotengine.org/en/4.4/tutorials/rendering/multiple_resolutions.html)、[ProjectSettings 4.4](https://docs.godotengine.org/en/4.4/classes/class_projectsettings.html)、[CanvasItem 4.4](https://docs.godotengine.org/en/4.4/classes/class_canvasitem.html)。本页的默认建议来自其机制，不是引擎强制要求。

# 近色审计原创微型工程

测试用 PNG 由 `tests/test_pixel_checks.py` 的 stdlib PNG 写入器生成，没有游戏商业素材。

- actor.png：5×1，毛色 `#FCECD3`/`#FCECD4` 各一个可见像素，暗色 `#0A0A0A`/保护眼睛色 `#0C0A0A` 各一个；最后一个隐藏 RGB 不计色。
- next.png：2×1，上述两种毛色各一个可见像素。
- ui.png：1×1，`#FCECD4` 一个可见像素，属于独立 UI 组。
- world 预期两对近色候选；`#FCECD3`/`#FCECD4` 各 2 像素/2 文件，暗色各 1 像素/1 文件。UI 使用不并入 world。

仓库根执行 `python -X utf8 skills/gdev-verify/scripts/check_project.py check --project tests/fixtures/palette-audit`。候选 warning 不阻断 CI；本例只验证文件审计，不启动引擎、不证明美术观感。

测试批准退役时仅操作临时副本：在 world 移除旧色 `#FCECD4` 并加入直接到 `#FCECD3` 的 approved_remaps，原图应触发回流 error；UI 不受影响。实际图像替换需要单独授权，不能为使审计通过而修改受测输入。

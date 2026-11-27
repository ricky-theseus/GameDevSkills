# v0.3 独立只读审查

审查结论：在下述范围内，未发现有足够证据、需要另行修复的代码缺陷。此结论不是 v0.3 全部验收通过；UI 引擎矩阵及最终宿主产物审阅仍应以主任务收尾时保存的结果为准。

## 审查范围

- 对照实施计划及 `.work/v03-baseline/skills`，检查六技能入口、新增像素/UI references 和安装随附模板。参数、分组例外、用户既有决定与通用建议分开；生成参考、原生重绘、机器检查、AI 视觉复核和用户确认没有混为一项完成声明。追加的单物品 Status 用途规则保留了多选/跨页/前提说明例外。
- 逐段审查 `pixel_checks.py`、`static_assets.py`、`check_project.py`、`contract_schema.py` 和 `test_pixel_checks.py`。检查了 RGBA/RGB/tRNS、打包索引、过滤器、隐藏 RGB、可见色并集、单文件预算、APNG/隔行/位深未支持分流、数量限制、路径校验、旧契约可选扩展及退出码。
- 审查原创 UI 的实际 Theme/StyleBoxTexture 复用、真实 Label/Button 文本、数据驱动机制、语言切换、焦点和行为断言，及五种变异的失败门禁。
- 审查 `scripts/run_validation.py` 和 CI 调用链。UI runner 是 required 命令；非零退出或缺少通过标记会使该阶段失败。变异须退出 1 且出现指定失败断言，解析错误不会冒充检出。
- 审查 `tests/run_art_ui_behavior.py` 与 `art-ui-cases.json`。其成功状态为 `executed-needs-review`，没有把模型完成、退出 0 或纯文本匹配写成审美通过；原文件保护与新增文件人工审查的边界已明确。

## 实际执行与证据

1. `python -m unittest discover -s tests -p test_pixel_checks.py -v`：24 项通过，耗时 13.422 秒。
2. `python scripts/validate_collection.py`：`status=pass`、`errors=[]`；六技能入口、格式、技能内相对资料引用和契约 Schema 校验通过。
3. 独立运行 UI runner，使用 Godot `4.4.1.stable.mono.official.49a5bc7b6`、新临时目录和 `--mutations`。基线报告完成 112 条行为断言且无失败；随后 runtime-import 失败，运行期间 fixture 源码也发生并行修改，runner 最终正确返回 fail，未进入五项变异。该样本不作为稳定版本 UI 通过证据，也不把并行修改或已知环境故障报告为新的产品缺陷。原始证据位于 `C:/Users/rick/AppData/Local/Temp/gdev-v03-review-7bb58eefeb7348aab9be4b9310031227/`。
4. 核对 `.work/v03-behavior-{ui,pixel,coexist,art-route}` 的实际报告：均为 `executed-needs-review`，保护原文件未变、未标记工具受阻；各报告 `source_hashes` 与对应案例 `before.json` 中实际复制的技能逐文件一致。这仅验证证据版本和保护范围，不代替产物质量复核。

## 收尾边界

- 宿主 harness 明确允许 UI 的主脚本、场景和两个翻译文件修改；这些文件内部是否偷偷改玩法，以及新增文件是否超范围，仍须读取产物/差异并做行为验证。当前报告已明确这一限制，不应在最终汇总中将 `protected_originals_unchanged` 扩张为“全部范围及玩法均自动验证通过”。
- 独立审查时可见的 `.work/v03-ui-fixture/final-4.4.1` 和 `final-4.5.1-unit` 仍为 fail；主任务已在定位环境/引擎问题。后续若未获得完整通过样本，必须保留未完成状态，不据已有 112 条基线或部分变异结果声称 UI 矩阵通过。
- 没有调用真实生成服务或 Aseprite，没有执行用户级安装、提交、推送或远端 CI。未用字符串证明审美、烘焙文字不存在或原生重绘真实性。
- 除本审查记录外未修改源码、技能或测试。测试自身可能产生常规 Python 缓存；运行工程与日志位于新临时目录。

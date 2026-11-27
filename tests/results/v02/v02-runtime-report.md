# v0.2 隔离运行检查验收

慢首帧修复补充：主任务实际 Linux 并发运行暴露 60ms 计时检查点可能只完成一次 _process，相机自检需要两次采样。load_scene 现固定等待 3 次 process_frame 信号后再等待原有 60ms；无重试，原有 90 秒超时不变。新增合法首帧 OS.delay_msec(100) 回归，恢复源文件后才执行十种原变异。本机 Windows 4.4.1/4.5.1 慢首帧均返回 0；4.4.1 慢首帧叠加相机非整数错误仍返回 1、命中 camera_sample_safe 失败。证据 three-frames-4.4.1/ 和 three-frames-4.5.1/。旧探针加 100ms 在本次 Windows 没有复现，不能据此否定主任务的真实 Linux 失败；修复后的 Linux 全矩阵由主任务独立执行。

最终冻结前补充：完整契约结构在引擎启动前复用 validate_contract 校验；非法 schema_version、未知顶层字段和非法 pixel 结构三种反例均未创建输出/未启动引擎，见 unit-full-contract.log。声明版本与真实 Godot 不一致时，engine-version / engine_version 规则失败并返回 1，只运行 --version、不导入工程；4.4.1 与 4.5.1 各自的匹配/反向不匹配测试均通过，日志 unit-version-gate-4.4.1.log、unit-version-gate-4.5.1.log。测试同时声明未在工程显式配置的静态 expected_settings，匹配版本仍通过，证明没有混入静态规则的 incomplete 阻断。engineering 契约 engine_version 显式 null，以支持两版矩阵；冻结后的两版正常工程均重新返回 0，见 frozen-4.4.1/report.json 与 frozen-4.5.1/report.json。

本机 Windows，原创 engineering 工程；不修改参考游戏、用户级技能或真实 user://。最终源文件哈希前后相同；实际 user:// 路径在输出 user/APPDATA 下。HOME、USERPROFILE 不变；未吞掉任何引擎 ERROR。

| 引擎 | 正常工程退出码 / 规则 | 真实变异 | 主循环 p95（headless） | Godot 静态内存 |
|---|---|---|---|---|
| 4.4.1 Mono | 0 / 23 条通过 | 10/10 返回 1 且命中预期规则 | 6.944 ms | 18.34 MiB |
| 4.5.1 Mono | 0 / 23 条通过 | 10/10 返回 1 且命中预期规则 | 6.938 ms | 21.44 MiB |

变异涵盖：局部过滤、嵌套 Resource 共用、取消 await 回调失效、旧版本迁移、焦点、长文案溢出、移动相机非整数采样、损坏存档回退、缺失字形、内存预算。每个错误均要求进程非零和预期规则失败；正常值来自真实引擎输出，并非模拟通过。最终独立正常检查：`final-4.4.1/report.json`、`final-4.5.1/report.json`。十种变异完整日志分别在 `4.4.1-final/` 和 `4.5.1-final/`。

单测：两版各运行 3 个 unittest，2 通过、1 跳过（当前 Windows 权限不能创建符号链接）；真实引擎测试内部包含正常+十种变异的断言。日志为 `unit-4.4.1-final2.log` 与 `unit-4.5.1-final.log`。符号链接自动安全用例因系统权限跳过，不能据此宣称已在本机验证 symlink/junction 拒绝；实现执行 lstat/reparse 检查。

4.5.1 `--render` 返回 0，OpenGL Compatibility，NVIDIA GeForce RTX 3060 Laptop GPU；见 `render-4.5.1/runtime.log` 与 `report.json`。这只是桌面窗口运行，不是设备认证或 GPU 性能测试。该证据早于最后增加工具哈希与空声明 not_checked 字段，场景/规则探针行为未变。

每个报告保留引擎版本和可执行文件 SHA-256、命令、源与契约哈希；最终正常报告还含 wrapper/probe SHA-256。每次输出根必须新建或为空，不复用旧导入缓存。工程副本和隔离存档随证据一起保留。

未验：物理设备、人工像素/相机移动视觉采样、真实键鼠手柄/触摸焦点与完整模态拦截、辅助功能、平台认证、GPU 时间/显存/RSS、中文字符覆盖。zh locale 使用加长拉丁文字，避免把本机系统字体当成可分发字体。Linux 运行留给 CI；macOS 当前在运行前显式拒绝，因为无可靠的不修改 HOME 隔离方案。帧 p95 含调度和限帧，headless 无 GPU 结论；内存仅 Godot MEMORY_STATIC。

调试历史目录保留早期失败证据：隔离 USERPROFILE 曾触发 Windows known-folder 错误，最终方案已停止修改 USERPROFILE，未特判吞错误；损坏存档变异曾同时修改实现与期望，最终修为只修改 decode 返回值，十种变异均已核验。

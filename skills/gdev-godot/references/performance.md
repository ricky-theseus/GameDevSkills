# 性能预算与证据

MUST：先记录实际目标设备、渲染模式、测试场景、采样区间和项目预算，再优化。没有预算时报告观察数据，不编造通用帧率/内存限值。保留玩法与质量决定，性能不足不自动授权删功能或降低画质。

DEFAULT：使用 Godot profiler/monitors 定位热点；区分 CPU 脚本耗时、渲染/GPU、资源加载与内存。预热后采样，以 p95/峰值及稳定复现条件评估，不只报平均 FPS。优化前后用同一场景、设备、引擎和输入比较；记录后台负载与测试时长。

`runtime.performance` 的 frames、warmup_frames、max_frame_p95_ms、max_memory_mb 全部来自项目。检查器可验证进程帧间隔与监视器内存预算，但 headless 没有真实 GPU 工作；桌面单次测量也不代表手机温控、长时间运行或最低配置。若怀疑泄漏，增加项目已有的循环测试/稳定期采样，而不是根据一张截图判断。

EXCEPTION：未指定预算、缺目标硬件或 profiler 不可用时，保存可重复场景与当前数据，标记未完成项；不要用高端开发机结果承诺最低配置。

来源：[Profiling 4.4](https://docs.godotengine.org/en/4.4/tutorials/scripting/debug/the_profiler.html)、[Performance 4.4](https://docs.godotengine.org/en/4.4/classes/class_performance.html)。范围是 Godot 4.x 的性能证据方法，不保证各次版本监视器完全相同。

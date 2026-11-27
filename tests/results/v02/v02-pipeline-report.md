# 0.2 分层流水线报告

修改范围仅 `scripts/run_validation.py` 与 `tests/test_pipeline.py`，未改运行探针或工程源文件。

先执行新测试，旧 runner 因无 profile/exit/provenance/Runner 等接口产生 7 个预期失败；重构后这 7 项通过，新增摘要来源绑定和未锁定模板检查，总计 9 项通过。

已实现 static（默认）/engine/release，旧 --export 映射 release；--toolchain 逐文件 sha256 核验（含多引擎文件和模板），支持手工 --godot/--template。每次执行创建 .work/ci/<UTC+uuid> 或用户指定空目录，拒绝来源目录与链接路径。隔离 APPDATA/LOCALAPPDATA/TEMP/TMP/XDG；不改 HOME/CODEX_HOME。

结果包含 run_id、输入逐文件及总 sha256、引擎版本/hash、模板 hash、命令/日志/evidence、required/optional/not-applicable 与 pass/fail/blocked/not-run。required fail 优先退出 1，required blocked/not-run 退出 2；未运行的可选项不使 static 失败。退出 0 的 Godot 仍扫描 SCRIPT ERROR/Parse Error/ERROR。预期变异失败同时要求非零退出与精确失败断言。

static 对 fixture 唯一未完成的 engine-version 检查拆出 optional not-run，保留原始检查 JSON 和退出码，不假传引擎版本。engine 在 4.4.1/4.5.1 上仅调整隔离 reward 契约版本并记录。保留 reward、asset-import、with-skills56、repair17、coexist11、共享状态变异回归；调用通用 engineering headless/render，使用 capture.gd 验证截图产出。release 只在隔离 fixture 生成 Windows Desktop/Linux 预设，custom_template/debug 指定模板绝对路径，导出后启动可执行程序。

全量命令 `python -m unittest discover -s tests -v`：58 个测试通过，3 项跳过，耗时 19.925 秒。随后对 XDG_RUNTIME_DIR 与摘要测试隔离的最后调整，`python -m unittest discover -s tests -p test_pipeline.py -v` 再次 9 项通过，耗时 0.430 秒。没有设置 GODOT_BIN，不将跳过的引擎回归声称通过。真实本机两版本 runner 集成由主代理执行；本报告不预报结果。

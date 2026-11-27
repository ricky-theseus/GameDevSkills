# 0.2 契约与静态检查实施报告

## 先复现再修复

命令：`python -m unittest discover -s tests -p test_contract_v2.py -v`。

最初 8 个测试全部失败（旧实现）：审计 pixel.native_unit_px="16"、viewport=[-1,0]、scale_policy=7、engine_version="99.99.99" 的输入退出 0；截断至 IHDR 尺寸字段的 PNG 也退出 0。其余失败覆盖新增可选元数据、PO、模块边界、版本实参和运行契约结构。

修复后同一命令通过 14 个测试。真实 PNG 包含完整 IHDR/IDAT/IEND 与 CRC；增加 CRC/截断/尾随、解压长度、非法过滤器、超大预期尺寸、元数据/源文件/导入记录、例外不可掩盖坏图、PO context/plural/多行、未声明项、标准 Draft 2020-12 Schema 与运行验证/模板一致性验证。

## 实现范围

- schema_version 保留 1；严格校验 pixel/decisions/元数据与共享 runtime 结构，使用同一 Python 定义生成标准 JSON Schema。
- PNG 完整容器、关键块顺序、CRC、Adam7 扫描行长度、64 MiB 单文件/解压边界、最多 100000 块与 zlib 严格流结束检查；明确不宣称真实像素解码。
- 可选 import_settings、frames、pivot、source_path；可选 PO key/占位符与显式目录模块依赖边界。
- --engine-version 比较显式实际版本；仅有契约记录返回 incomplete。新增 coverage/evidence，保留 status/findings/manual。
- 旧安装保护测试没有删除、放宽或改写；旧 PNG 伪造头 fixture 替换为真实 PNG。

## 全量回归

命令：`python -m unittest discover -s tests -v`。

本次执行：44 个测试，全部通过，3 个跳过，耗时 18.007 秒。跳过原因分别是当前 Windows 身份无符号链接创建权限（运行检查与安装各 1）、未设置 GODOT_BIN 的真实引擎测试。Windows junction 拒绝、安装/更新/卸载保护、失败回滚及恢复备份测试全部通过。

运行引擎探针由其他任务实现，本任务未将静态 metadata、headless 逻辑帧时间或人工/设备验证写作通过。所有工程检查只写临时测试目录；没有安装技能、提交或推送。

收尾自审新增无空行相邻 PO context 反例：修复前失败（退出 1），修复后通过；并分别验证 pixel 各字段，避免版本格式先拒绝而掩盖字段校验。

## 独立审查修复

新增两个回归先复现错误通过：core 内多行 preload 指向禁止 ui 依赖返回 0；PO header/已有条目后无空行的 fuzzy 注释使 Hello 错误返回 0。先执行 16 项契约测试，新增两项均失败。

修复为 GDScript 词法扫描（跳过注释、普通/raw/三引号字符串，跨行识别单字面 load/preload；复杂调用记录 review），不再把字符串内代码样例作为真实引用。PO 完成条目后遇注释先收尾，fuzzy 归属下一条目；条目数据保存独立字典快照，避免 clear 清除 fuzzy 等元数据。保留合法多行 msgstr/context/plural。

修复后契约 16 项通过；全量 `python -m unittest discover -s tests -v` 执行 70 项，OK，4 项跳过（22.226 秒）。跳过为符号链接权限 2 项和未设置 GODOT_BIN 的引擎检查 2 项。旧测试仅将字符串代码样例的预期从 incomplete 调整为 pass；真实 UID/缺文件预期保持 incomplete。本轮没有修改 runner。

# 项目参数契约 v1（0.3 扩展）

可选文件 `game-dev-contract.json` 放项目根。普通小修可直接引用既有决定，不强制创建。检查器接收 `--contract` 另选文件；只验证显式字段，不推测引擎默认值。`schema_version` 仍为 1，原合法字段保持兼容。机器结构见 `../assets/game-dev-contract.schema.json`（JSON Schema Draft 2020-12）；运行检查无需第三方库。新增字段全部可选，未知字段会拒绝，元数据不等于运行验证。

- `schema_version`：必须为 1。
- `engine_version`：Godot 4.x 的三段版本字符串或 null，例如 `4.4.1`。检查时传 `--engine-version 4.4.1.stable.mono.official` 提供实际程序的 `--version` 输出；比较显式版本，不启动或自动切换引擎。只有契约记录、未提供实际版本会返回 incomplete。
- `expected_settings`：`project.godot` 的「section/key」→ JSON 标量（字符串、有限数字或布尔值）。只放已决定且要守护的字段。缺少显式配置、复杂 Variant 或 feature/平台覆盖需引擎确认，不当作最终有效值已验证。
- `pixel`：`native_unit_px` 为正整数或 null，`viewport` 为两个正整数或 null，`scale_policy`、`font_policy`、`camera_policy` 为非空字符串或 null。这里只校验设计记录结构；需要自动守护的设置同时加入 `expected_settings`，局部过滤、相机、字体与最终显示需运行探针及视觉复核。
- `pixel_profiles`：可选命名像素策略数组，每项必填 `name`、非空 `palette`（`#RRGGBB`）、正整数 `max_visible_colors`、`alpha_policy`（binary/opaque/any）。名称唯一；资产的可选 `pixel_profile` 引用策略名称。检查单个 PNG 的可见 RGB、色板与透明度，统计范围及编码边界见 [像素策略](../../gdev-pixel/references/palette-checks.md)。不填此节不执行颜色检查，不引入默认色数或修改文件。
- `decisions`：非空字符串组成的摘要列表；不写令牌、签名密钥或个人信息。
- `assets`：每项必填项目相对文件 `path`、非空来源说明 `source`、授权说明 `license`。可选 `size`、`frame_size` 均为两个正整数；`sha256` 为 64 位小写十六进制。资产路径不可重复。source/license 仅是声明，不能代替授权证据。
- `exceptions`：必填 `rule`（仅允许 `setting-value`、`asset-size`、`asset-grid`）、`target`（设置键或资产相对路径）、`reason`、`evidence`，全部非空。只豁免该规则/对象的偏差，不能忽略越界、缺文件、坏契约、损坏 PNG 或哈希不一致。例外不授权修改。

所有本地资源路径均使用正斜杠，必须在工程内，不能含空段、`.`、`..`、驱动器或链接；大小写必须匹配实际交付。Schema 负责字段结构，文件存在、路径安全、重复资产路径、模块归属等跨记录/工程语义由运行检查器检查。

每个 `pixel_profiles` 还可声明 `palette_audit`（必填 `max_channel_delta`，可选带理由的 `protected_colors`）与 `approved_remaps`（`from`/`to`/`reason`）。均按组生效，格式与候选/退役门禁见 [近色审计](../../gdev-pixel/references/palette-audit.md)。不填时保留旧行为；保护色归属、退役来源与目标等跨字段语义由检查器验证。新增字段需要支持此扩展的工具，v1.0.0 原版会拒绝未知字段，不能混用新契约与旧检查器。

## 资源元数据

`assets` 的可选字段：

- `source_path`：项目内原始源文件路径，检查是否存在；工程外来源用 `source` 记录说明。
- `import_settings`：`.import` 中「section/key」到 JSON 标量的映射，例如 `{"params/mipmaps/generate": false}`。缺少侧车文件或非标量值会报告未验证；静态记录匹配也不代表缓存或真实导入已经验证。
- `frames`：帧数组，每项 `{"rect":[x,y,width,height],"duration_ms":100}`，起点为非负整数、宽高为正整数、时长为有限正数。检查矩形在 PNG 内；播放顺序及最终动画交给引擎。
- `pivot`：两个有限数值组成的坐标。单位由项目约定，可以超出画布；只记录类型，不猜测锚点或运行语义。

所有声明的 PNG 都检查完整块序列、关键块、CRC、IDAT 连续性、IEND、合法 IHDR 和扫描行过滤器。支持 Adam7 的扫描行长度计算。单文件、预期解压结果各限制 64 MiB，块数最多 100000；超限会明确失败并要求单独验证，不继续分配。解压必须恰好结束且无尾随压缩数据。没有像素策略时这是受限结构验证；指定像素策略时再对受支持编码解码，增加 4,194,304 像素上限，并验证调色板索引/透明数据。完整引擎导入仍单独验证；非 PNG 的尺寸/帧/像素检查返回未验证。

## 按需翻译与依赖边界

`translations` 示例：

```json
{"po_files":["locales/zh.po"],"required_keys":["Hello {name}"],"check_placeholders":true}
```

`po_files` 必填且非空。支持 PO 多行字符串、context 和 plural；检查重复 key/context、缺少 key、空翻译和 fuzzy。启用后比较 `{name}`/格式说明以及常用 printf 占位符，保留重复次数，忽略转义的 `%%`。不宣称支持 ICU MessageFormat 或所有自定义格式；语言复数规则、字形、焦点、文本溢出与排版需运行检查。没有声明此节时不检查项目 PO。

`dependencies` 示例：

```json
{"modules":[{"name":"core","path":"src/core","allow":[]},{"name":"ui","path":"src/ui","allow":["core"]}]}
```

模块目录必须存在且不能重叠或嵌套，名称唯一，allow 只能引用已声明模块。同模块内部引用允许；跨模块只允许来源模块 allow 中的目标。只覆盖文本 ext_resource 和字面量 load/preload；未归属模块的文件、动态路径、UID-only、类名、autoload 和 C# 引用不在此边界检查范围内。没有声明此节时不推测分层。

## 可选运行契约

静态工具仅校验 `runtime` 结构，始终标记运行规则 not-run；由匹配版本的 `inspect_project.py` 消费以下结构：

```json
{"runtime":{"scenes":["res://main.tscn"],"properties":[{"scene":"res://main.tscn","node":"Sprite2D","property":"texture_filter","expected":1}],"ui":[{"scene":"res://main.tscn","node":"Menu/Button","locales":["en","zh"],"require_focus":true,"require_fit":true,"glyphs":"测试"}],"performance":{"scene":"res://main.tscn","frames":120,"warmup_frames":30,"max_frame_p95_ms":25.0,"max_memory_mb":256.0}}}
```

scene 使用 `res://` 路径；properties 必填 scene/node/property/expected（expected 可为任意 JSON 值）。ui 必填 scene/node，其余字段可选；performance 必填 scene，可选 frames 为正整数、warmup_frames 为非负整数、预算为有限正数。headless 帧时间只作逻辑回归，不代表 GPU 或目标设备性能。

## 报告与退出码

保留 `status`、`findings`、`manual`；新增规则级 `coverage` 与工具/显式版本 `evidence`。每条覆盖包含 rule、target、applicability、status、evidence、tool。checked 表示执行过该范围的检查，结合 failed/exception 及 findings 判断结果；metadata-only、not-run、not-applicable 都不代表运行验证通过。

退出码 0 表示声明的静态规则未发现错误或阻塞，1 表示规则失败，2 表示输入无效或有待引擎/人工确认的检查。即使静态退出 0，也必须阅读 manual 与 coverage；真实解码、动态资源、视觉、物理设备与平台认证未执行就不能写通过。

近色候选使用 `warning` / `needs-review`，不改变退出码；它表示应复核的美术候选，不是已失败的确定性约束。`palette-audit` 的 checked 仅表示审计算法执行过，是否覆盖全组须另看 `coverage_complete`。

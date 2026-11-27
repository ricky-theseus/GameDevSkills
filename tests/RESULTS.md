> 这是 0.1 历史验收，保留当时结果与限制。0.2 改进及最新证据见 [0.2 验收](RESULTS-v02.md)。

# 首版验收报告

日期：2026-11-25。合集 0.1.0。实际环境：Windows、Python 3.11.5、Codex CLI 0.163.0、Godot `4.4.1.stable.mono.official.49a5bc7b6`，桌面截图使用 OpenGL 3.3 / NVIDIA RTX 3060 Laptop GPU。

首版源码、模板、检查器、专属安装工具和行为测试已实现。自动检查与真实引擎行为已通过下表范围内的验证；**Windows 导出被缺失模板阻塞，不是全项通过**。用户级仅预览，未安装。

## 结果与证据

| 验证 | 实际结果 | 原始证据 |
|---|---|---|
| 官方 skill-creator quick_validate | 六技能全部通过 | [汇总](results/latest/summary.json)，各 format 日志 |
| 技能相对引用 / Python 语法 | 可达、可解析 | [仓库检查](results/repository-check.json) |
| Python 工具 | 21 用例：20 通过、1 跳过 | [完整日志](results/latest/unit.log) |
| 无新技能基线 | 真实引擎 17 断言通过 | [基线报告](results/baseline/baseline-report.md) |
| 使用技能生成 | 真实引擎 56 断言通过，包含双实例、信号、重复开关、离树重入、焦点、翻译 | [行为报告](results/with-skills/behavior-report.md)、[主代理复验](results/latest/with-skills-runtime.log) |
| 描述触发 | 独立选择者 10/10 与案例预期一致，含3个非适用请求及高清 UI 边界 | [原始选择](results/repair/routing.json) |
| 错误识别和修复 | 修复前4项行为失败 + 过滤配置偏差；修复后17项通过；仅预先允许的3文件变化 | [修复报告](results/repair/repair-report.md)、[主代理复验](results/latest/repair-runtime.log) |
| Superpowers 共存小修 | 11断言通过；18文件仅中文翻译文件变化 | [共存报告](results/with-skills/coexist-report.md)、[主代理复验](results/latest/coexist-runtime.log) |
| PNG 交付与导入 | 原创16×16几何 PNG 真实导入通过 | [引擎日志](results/latest/asset-import.log) |
| 故障检出回归 | 再次注入共享状态错误，测试真实非零退出并出现预期失败 | [mutation 日志](results/latest/mutant-shared-state.log) |
| 真实渲染 | 原生视口截图成功；中文菜单单帧未见缺字或明显溢出 | [基线截图](results/latest/render.png)、[生成工程中文截图](results/latest/with-skills-zh.png) |
| Windows 导出/导出包启动 | 导出失败：所需 Windows debug/release 模板不存在；未生成包，未启动导出包 | [失败日志](results/latest/windows-export.log)，summary 标记 blocked / not-run |
| 安装/更新/卸载 | 临时目录预览及完整生命周期通过；其他技能保持原字节 | unit 中 InstallTests |
| 实际用户级安装 | 只读预览，无同名冲突；未执行安装 | [安装清单](../docs/install-preview.json) |

跳过项为操作系统未授权创建普通符号链接；Windows junction 拒绝用例实际通过。安装测试也覆盖碰撞、用户修改/额外文件、伪造路径、坏清单、中途失败回滚、回滚失败保留恢复备份。测试不模拟断电或恶意并发修改。

## 实际发现及修正

- Windows Python 子进程默认编码与调用方 UTF-8 不一致，最初 JSON 解码失败；两个工具统一 UTF-8 输出，之后测试通过。
- 截图脚本的 Variant 类型推断导致 Godot 导入日志报错，虽然导入退出码为0，验证器仍正确判失败；修正类型后导入/截图通过。[首次日志](results/first-run/engine-import.log)保留。
- 有技能生成工程首次启动翻译资源加载失败、图标被 Container 拉高；执行者根据真实引擎证据修正，完整行为集通过。尺寸探针误用变换接口也保留失败记录，未为探针改项目参数。
- 仅存在 export_templates 版本目录并不意味着 Windows 模板齐全。实际导出明确报告缺 `windows_debug_x86_64.exe` 和 `windows_release_x86_64.exe`。没有下载、修改用户模板或把源码启动算作导出通过。
- 根据独立反馈补充了 `--quit`、Windows UTF-8 和 AppData 隔离说明。安装器复核时补充回滚再次失败后保留 old 备份的保护和回归测试。
- 最终边界检查增加显式主场景缺失与 GDScript UID 引用用例；脚本文本扫描可能匹配字符串内的示例代码，因此疑似脚本引用错误标为 review 并交给引擎判定，避免伪装成完整语法解析器。

## 隔离与范围

参考工程只读取了结构、配置及已有规则，未启动引擎导入或修改；未复制商业代码/素材。原创工程和所有主动产品修改位于本仓库的测试目录。基线及早期生成测试启动 Godot 时，曾由引擎自动在 AppData 写日志/recovery lock，这不属于游戏存档修改，但严格进程隔离并不成立；原报告已披露，没有为清理而删除用户目录。最终统一验证运行器将 Windows 子进程 APPDATA/LOCALAPPDATA/TEMP/TMP 和引擎日志定向至测试位置。

范围检查按文件 SHA-256，排除再生缓存；不把“检查器只读”与“引擎导入不写缓存”混为一谈。用户级技能目录只读取并预览，真实安装生命周期在临时目录测试。

## 能证明与不能证明的内容

- 无新技能基线已经通过，不能将不同断言数解读成质量提升，也没有统计证据证明新技能优于基线。本轮证明所列任务在独立执行中能落地，并能检出具体故障。
- 路由是独立模型根据描述选择的单轮10样本测试，不是宿主实际自动发现测试或长期准确率保证。官方格式通过不等于模型行为保证。
- Superpowers 样本读取真实安装文件；其 using-superpowers 对子代理有忽略条款。验证了当前小修与 evidence discipline 共存，不声称覆盖主代理所有规划/审批组合。
- 真实截图补充了中文静态呈现证据；没有相机移动录像、真实手柄、HiDPI 多显示器、商业审美评分或全语言字形检查。headless 尺寸矩阵只证明坐标映射。
- Windows 导出缺模板尚未解决，需准备匹配引擎/语言版本的模板后复跑；没有导出成功或目标包启动的证据。
- C# 编译、Godot 3.x / 4.5+、3D、移动/主机、存档迁移、联网与商店发布不在本次已验证范围。

## 复跑

从仓库根运行 README 中 `scripts/run_validation.py` 命令；它复制原创 fixture 与两份独立产物到新的 `.work/validation-*`，运行引擎、行为集、共存探针、资源导入、故障注入及可选截图/导出。正常项通过但有 blocked/not-run 时返回2；确定失败返回1。结果写入 `results/latest/summary.json`，历史独立报告不改写。

独立代理报告内命令/绝对路径是当时真实执行记录，不保证迁移机器后原样可运行；使用统一运行器的 `--godot` 和 `--skill-validator` 提供当前机器路径。描述路由与自主生成需要新独立模型按 [案例](behavior-cases.md) 复验，不能由 Python 单元测试冒充。

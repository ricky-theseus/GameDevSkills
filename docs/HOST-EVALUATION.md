# 真实 Codex 宿主评测

`scripts/evaluate_host.py` 使用标准库启动真实 `codex exec --json`，将当前合集复制到新建隔离工程的 `.agents/skills`。不安装或覆盖用户级技能、不修改参考游戏、不复制认证文件、不更改用户配置。需要宿主已有可用身份和模型服务；不可用时返回非零并记录 blocked。

```powershell
python scripts/evaluate_host.py --codex PATH_TO_CODEX --superpowers PATH_TO_SUPERPOWERS --output .work/v02-host-run --timeout 180
python -m unittest discover -s tests -p test_host_eval.py -v
```

默认忽略用户配置。若现有身份依赖已配置的模型服务，可额外传 `--use-user-config`（此模式需要 Python 3.11+）：CLI在原位置读取已有配置，不复制或输出凭据；命令行覆盖关闭 notify、配置中的 MCP 与 plugin。该模式仍受现有用户指令和其他设置影响，报告明确标记。子进程移除桌面专用工具管道、registered-core和会话标识环境变量，避免把独立CLI连接到桌面内部工具执行器；保留认证环境，不设置 HOME 或 CODEX_HOME。

输出目录必须尚不存在，避免覆盖旧证据。跨平台可传 PATH 中的 `--codex codex`；npm 的 Windows 包装器会解析到同目录官方 JavaScript 入口。`--superpowers` 只从已安装本地目录复制 `using-superpowers` 与 `verification-before-completion`，不下载第三方技能。未提供该目录时宿主仍可能通过全局技能找到它们；事件证据缺失时报告缺口，不会自动跳过。

可以重复传 `--case explicit-file-read`、`--case explicit`、`--case implicit-pixel`、`--case negative-office`、`--case coexist`、`--case multi-turn-scope` 选择案例。每次启动限时，stdout/stderr 各受 `--output-limit` 字节上限控制，超时或超量会结束进程树。runner 不发起登录、不输出环境变量；日志只保存任务、工具事件和CLI错误，并对常见凭据模式脱敏。原始日志仍按本地开发证据管理，不应直接上传公开服务。

## 判定依据

| 案例 | 可核对证据 |
|---|---|
| 显式文件读取探针 | 明确要求工具读取 gdev-task/gdev-verify，创建包含实读视口的报告；不评价自动发现 |
| 显式 `$技能名` | 请求宿主采用指定技能；缺少SKILL工具读取事件时单列观察缺口，不把正确的自动注入判作技能失效 |
| 自然像素请求 | 未指定技能名，由宿主发现并实际读取 gdev-pixel，保留已确认混合 UI 和视口 |
| 非游戏同词负例 | Office 文案含 UI/像素词，未实际读取任何 gdev 技能，仅交付润色文件 |
| Superpowers 共存 | 同一个主宿主真实读取两项 Superpowers 与 gdev-verify，交付局部事实证据且不改工程 |
| 两轮决定保持 | 首轮仅在对话确认决定且无工程写入；按返回的同一 session UUID 调用 exec resume，第二轮只改 Label 文案，保护配置、存档与导出 |

正例只计 `item.completed` 中 `command_execution` 成功读取、正文包含对应技能 `name:` 的事件。模型最终声称“使用了技能”、仅列目录、echo 文件名、失败命令均不算读取证据。工具改用尚未支持的文件读取事件形式时会出现证据缺口，需要扩展解析器及测试，不能据自述补分。负例的结论限于已支持的可见事件，不证明宿主内部完全未接触描述。

持久化会话还有一种独立证据：按精确session UUID定位原生rollout，仅抽取 `<skill>` 消息的技能名和正文哈希；消息路径必须指向当前隔离副本，正文必须与该副本一致。该证据标记 `native-skill-injection`，与 `actual_reads` 工具读取分列，不复制完整会话，也不读取账户文件。显式 `$技能名` 案例配置 `persist_session: true`，以观察无需工具读取的原生注入。历史 ephemeral 记录保留为 observation-gap，不覆盖或事后推断注入。

每个案例保存真实命令、stdout JSONL、stderr、末条响应、前后SHA-256清单和 `project.diff`；聚合报告包含本次技能源码哈希、CLI版本、实际读取技能名、session UUID及每项判定。工具/网络/身份失败和未完成轮次为 blocked（退出2）；产物或范围不满足为 failed（退出1）；其他行为正确但只有技能读取事件缺失时为 observation-gap（退出1），不推断技能失效。全部完成并满足判定才返回0。

## 范围和限制

项目级技能副本隔离的是待测输入与工程写入；`--ignore-user-config` 仅忽略用户配置，不隐藏所有用户级技能，也不复制或重设认证环境。不要把该结果称为完全干净宿主或无技能对照实验。

普通单轮使用 `--ephemeral`；显式注入探针的 `persist_session: true` 和真实多轮保留CLI正常会话历史。`exec resume <UUID>` 才算续轮，单轮保留记录不构成多轮证据。两段文本拼成一次请求不是多轮，无法取得/恢复session时明确保留缺口。多轮首轮明确保留范围与项目决定，第二轮再给局部修改要求，以文件差异验证约束保持；这只是小样本，不能证明任意长对话的记忆可靠性。

本评测不运行 Godot，不证明渲染、输入、引擎兼容或游戏正确性。测试有技能读取、局部产物与最终工程差异证据；无法检测已在进程中写入后恢复的瞬时变更，也不声称验证所有内部推理。案例不覆盖模型选择；使用CLI默认模型或显式启用的既有用户配置模型。原始事件/末条文本留作复核。模型行为具有随机性，失败和误触发应保留而非不断重跑至成功。

真实执行结果见 [宿主验收报告](../tests/results/v02/v02-host-report.md)，云端 CI 可以执行解析器和边界单测；需要账号的宿主评测应单独按需执行，不在普通无秘密凭据CI中伪造通过。

## 0.3 美术与 UI 产物任务

`tests/run_art_ui_behavior.py` 与 `tests/art-ui-cases.json` 补充需要实际素材、Godot UI 和内容复核的案例。`--skills-root` 可选冻结的旧版本或当前技能；prompt 保持相同来比较规则更新。现成 fixture 是原创几何素材、原生 Godot 控件和中英文文本，不读取商业项目。

```text
python tests/run_art_ui_behavior.py --skills-root skills --case ui --case pixel --case coexist --case art-route --godot GODOT_CONSOLE --output NEW_OUTPUT --use-user-config
```

共存案例读取本地 Superpowers verification-before-completion 和 impeccable 的相关方法；按 `--superpowers` / `--impeccable` 指定本机安装位置，只向隔离工程复制必要文件，不改用户安装。缺工具美术案例仅评估继承基准、例外和后续交付计划，不能算实际生成或 Aseprite 绘制通过。

该 harness 的 `executed-needs-review` 表示任务执行完且既有保护文件未变，**不是行为验收通过**。必须另读实际产物和新建文件，核对 kit/文本分离、初始文案必要性、机制事实与逐图结论；运行独立引擎探针并查看画面，记录检查者。模型自报完成不能替代这些证据。单次样本不提供触发概率保证。0.3 的失败、修正规则及复测见 [验收记录](../tests/RESULTS-v03.md)。

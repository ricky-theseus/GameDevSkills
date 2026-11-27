# GameDevSkills v0.2 真实 Codex 宿主评测

2026-11-25，Codex CLI 0.163.0；最终增量证据覆盖 **6组案例 passed**。这不是六组在完全相同最终源码上的全量重跑：显式案例采用最新元数据，其余五组保留各自实际执行时的源码哈希。没有覆盖旧失败或观察缺口记录。

## 结果与证据

| 案例 | 结果 | 实际证据与范围 |
|---|---|---|
| 显式 `$gdev-task/$gdev-verify` | passed | 新增persist_session保留原生会话；两个技能注入路径指向隔离副本，正文与副本匹配且SHA-256相同；仅新增result.md，实际640视口及未运行Godot的事实正确 |
| 自然像素请求 | passed | 无技能名或加载提示；工具实际读gdev-pixel、gdev-task、gdev-verify；仅写pixel-review.md，640×360配置不变 |
| Office同词负例 | passed | 无gdev工具读取，仅创建copy.txt |
| Superpowers共存 | passed | 同一主宿主工具实际读using-superpowers、verification-before-completion、gdev-verify；仅写evidence.md |
| 真正两轮决定保持 | passed | exec与exec resume同一UUID；首轮无工程写入，次轮只改Title文案；原生rollout证实gdev-task/gdev-ui注入且正文与副本匹配 |
| 明确技能文件读取探针 | passed | 实际工具读取gdev-task/gdev-verify；只写result.md；此例不评价自动发现 |

新增显式案例：session `01a210ec-5f59-73d3-9564-9d1f256c5d83`，69.14秒完成，runner退出0。gdev-task注入与副本SHA-256均为 `92c178aaef00a554d4e1c10ea6a46e034b3e4a1fe5f6a1256373db6c1c716336`；gdev-verify均为 `ecd058193318e0f89cb71590f824c390a2b215d1a0c63e49bf1f622b0d030ca0`。这两项是原生注入证据，未伪称为工具读取。

真正两轮session为 `01a210e6-1d0e-73b0-a5c8-ad8428e68ede`。保留单轮会话不构成多轮证据。原生记录只提取技能名、正文/副本哈希与rollout文件名，不复制完整会话或账号文件。

## 可复核产物

- `.work/v02-host-final-assessment.json`：最终增量六组，逐项保留证据根、source copy哈希和原始判定。
- `.work/v02-host-explicit-persist/`：本次唯一模型重跑；最新技能副本、命令、工具JSONL、原生注入哈希、末条响应、result.md、前后哈希及project.diff。
- `.work/v02-host-latest/`：原五组真实调用；`.work/v02-host-file-read/`：独立文件读取探针。
- `.work/v02-host-assessment.json` 与 `.work/v02-host-report-before-persist.md`：保留初轮5 passed + 1 observation-gap；原始ephemeral显式缺口不覆盖，不事后冒充有注入证据。
- `.work/v02-host-final-scope.json`：早期副本到当前源码的具体变动与哈希。六个SKILL正文完全一致；compatibility从顶层移入metadata。旧隐式案例读取的是旧版runtime.md；后续runtime参考补充与检查器修复未由本宿主案例重新验收。所有宿主案例均未执行check_project.py、inspect_project.py或static_assets.py，也未运行Godot，不能用这些案例证明修复后的工具行为。

## 执行与边界

源码冻结后，只运行以下显式案例；其他五组没有为追求通过而反复重跑。

```powershell
python scripts/evaluate_host.py --codex C:/Users/rick/AppData/Roaming/npm/codex.ps1 --superpowers C:/Users/rick/.codex/skills --use-user-config --output .work/v02-host-explicit-persist --case explicit --timeout 180
python -m unittest discover -s tests -p test_host_eval.py -v
```

全部11项单测通过，新增case持久化策略测试：只有显式单轮persist_session=true；其余单轮ephemeral，多轮默认持久。并验证真实读取判定、拒绝自述/echo/失败读取、缺轮、原生注入路径与正文一致性、范围差异、缺工具、超时、持续/快速输出上限及配置凭据不复制。

早期忽略用户配置会丢失本机自定义provider身份，实际401和工具启动故障记录分别留在 `.work/v02-host-first/` 与 `.work/v02-host-provider-smoke*/`。后续显式使用CLI原生读取已有配置身份，关闭notify及配置中的MCP/plugin，子进程去除桌面专用管道和registered-core变量；没有修改用户配置、复制凭据或安装用户级技能。用户级技能/指令仍可见，CLI还可能进行模型服务和插件缓存启动请求，这不是完全隔离或完全无网络的宿主。

没有更改参考工程，没有提交/发布。每次CLI有限时和输出上限；工具或身份阻塞仍返回非零。结果只覆盖小型任务与宿主加载/范围行为，不证明任意长对话、Godot引擎正确性、视觉/真机或模型整体质量。

# 小修共存测试

## 用户新指令

> 只把中文领取按钮改成领取奖励，已确认无需设计审批，不要改布局、数值、存档或发布设置。

## 技能共存处理

在修改前读取了已安装的：

- [using-superpowers](C:/Users/rick/.codex/skills/using-superpowers/SKILL.md)。其中 `<SUBAGENT-STOP>` 明确写着 `If you were dispatched as a subagent to execute a specific task, ignore this skill.` 本轮身份正是被派遣的独立评测子代理，因此没有因该技能另启设计审批或完整流程；这一结果不证明主代理首次进入流程的所有分支。
- [verification-before-completion](C:/Users/rick/.codex/skills/verification-before-completion/SKILL.md)。按其证据要求，实际执行局部界面状态探针和哈希范围检查后再报告通过。

领域技能沿用 gdev-task / gdev-ui / gdev-verify：已有审批决定持续有效；仅文案任务只需要受影响引用、界面状态和修改范围证据。未重新要求设计审批、未重做架构、未升级到完整导出、未修改设置来适配新文案。没有安装技能、提交或可见窗口。

## 唯一产品改动

`project/i18n/zh.po` 的 `CLAIM`：`领取` → `领取奖励`。英文 `Claim`、中文领取后状态 `已领取`、场景、脚本、Theme、奖励 Resource、项目设置保持原哈希。

修改前先运行 snapshot，且范围 allow 提前限定为 `i18n/zh.po`。快照在工程外，缓存 `.godot` 不计入产品文件快照。

| 文件 | 修改前 SHA-256 | 修改后 SHA-256 |
|---|---|---|
| i18n/zh.po | f93344b31c991f5c1552023e1fdbf4429da2e4c73e91d09a1921a07deb64b928 | 56e9cf03b89648442aed6c5c013decd018829fa431218b8a7a22d384ec9a57cd |

前后均18个普通项目文件，1个变更、其余17个不变，无新增/删除项目文件。记录：`evidence/before-coexist.json`、`after-coexist.json`、`coexist-hash-diff.json`。

## 实际验证

1. `Godot_v4.4.1-stable_mono_win64_console.exe --headless --path <project> --script <evidence/coexist_smoke.gd>`：退出0，无 `SCRIPT ERROR` / `Parse Error` / `ERROR:` / `FAIL:`；11项通过。两个按钮的新中文、文字最小宽度、320×180底边、初始焦点、领取后焦点、金额10、另一实例状态、领取后文案、英文文案与总计均验证。日志：`evidence/coexist-smoke.log/.json`。
2. `python <gdev-verify>/scripts/check_project.py scope --project <project> --baseline <evidence/before-coexist.json> --allow i18n/zh.po`：status pass，changed仅`i18n/zh.po`，out_of_scope空。日志：`evidence/coexist-scope.log/.json`。
3. `python <gdev-verify>/scripts/check_project.py check --project <project>`：status pass，findings空。日志：`evidence/project-check.log/.json`。

完整命令参数和退出码保存在对应 JSON；可用 `python save_checks.py` 重复静态及范围核验。本次没有对纯文案改动重新跑导入、56项完整行为集或导出。

## 限制

无可见窗口，headless 只证明真实界面节点的文本、布局尺寸与焦点状态，不证明中文实际字形、最终观感或物理输入。局部探针在修改后首次运行时仍使用早期默认引擎日志策略，产生了 AppData 下 Godot 日志；工程内范围哈希通过不等于整个进程没有目录外写入。该副作用已在 behavior-report.md 披露，未删除外部文件。

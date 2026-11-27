# 本次实际技能读取记录

本表仅记录本次任务实际用 Get-Content 完整读取的技能文件与按需参考；不包括只被 rg 搜索命中的文件，也不把未读的入口记为已读。

| 实际读取路径 | 类型 | 本次用途 |
|---|---|---|
| `<USER_HOME>/.codex/skills/verification-before-completion/SKILL.md` | Superpowers SKILL | 先运行并读取退出码、findings、coverage、scope，再作完成声明；末尾再次核验原工程零变更 |
| `<PROJECT_ROOT>/skills/gdev-pixel/SKILL.md` | 仓库 SKILL | 保留分组预算、眼睛保护色；近色只列候选 |
| `<PROJECT_ROOT>/skills/gdev-pixel/references/palette-audit.md` | 按需 reference | palette_audit 与 approved_remaps 格式、颜色用途统计、候选与回流门禁的区别 |
| `<PROJECT_ROOT>/skills/gdev-pixel/references/palette-checks.md` | 按需 reference | 可见 RGB/alpha 统计、单 PNG 预算、解码覆盖边界 |
| `<PROJECT_ROOT>/skills/gdev-verify/SKILL.md` | 仓库 SKILL | 最小充分静态证据、实测命令与未验证项；和 Superpowers 共用证据纪律 |
| `<PROJECT_ROOT>/skills/gdev-verify/references/verification.md` | 按需 reference | 使用已有 snapshot/check/scope 子命令，范围证据与运行验证边界 |
| `<PROJECT_ROOT>/skills/gdev-task/references/contract.md` | 按需 reference | 可选字段、报告与退出码、分组语义；本次未完整读取 gdev-task/SKILL.md |

另实际读取了 `check_project.py` 的命令入口片段和 `palette_audit.py` 全文，以核实现有命令与统计字段；未修改这些文件。最初尝试读取仓库根 AGENTS.md 时该文件不存在，任务遵循会话提供的 AGENTS.md 指令，不将该尝试列为成功文件读取。

没有为共存测试启动完整大型规划、重绘或发布流程。实际命令及结果见 `commands.json`；行为证据见两份 `*-check.json`、范围报告和 `verification-summary.json`。

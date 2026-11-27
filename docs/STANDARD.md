# 技能格式与维护约定

核对日期 2026-11-25。依据是 [Agent Skills specification](https://agentskills.io/specification)、已安装官方 skill-creator 的 SKILL.md 与 references/openai_yaml.md、本机 Codex CLI 0.163.0 帮助。Superpowers writing-skills 提供行为案例与验证方法，通用工作流不复制进本合集。

## 格式

- 每个技能独立目录，SKILL.md 必有 YAML name/description；名称匹配目录、最长 64 字符、只用小写字母数字与单连字符；描述最长 1024 字符，明确何时用/不用。
- metadata 使用字符串映射，记录合集版本与兼容范围。公开格式允许顶层 compatibility，但本机 skill-creator quick_validate 仍拒绝该字段，因此本合集把兼容信息放在 metadata 和正文，保持两者可验证的交集；没有更改官方校验器。
- agents/openai.yaml 是 Codex 产品元数据：短描述 25–64 字符、default_prompt 引用 `$skill-name`、允许隐式选择；不虚构 MCP 依赖。
- 本合集要求入口少于 500 行，细节分配到 references/assets/scripts。这个长度是渐进加载的维护建议，不是专业程度指标。
- 不声明未经选择的许可证或作者身份。现有字段不能替代完整授权证据。

`scripts/validate_collection.py` 校验本合集采用的格式、局部引用、元数据和契约 Schema；不声称覆盖所有宿主扩展。可再运行本机 skill-creator/scripts/quick_validate.py。两种格式检查都不是行为验证。

## 规则分级与兼容

MUST 表示正确性、范围和证据约束；DEFAULT 是常用策略；EXCEPTION 记录具体规则、对象、原因与验证，不扩大任务授权。字段 null 表示未知/未决定，不是推荐默认。项目版本、像素尺寸、性能预算和发布目标由项目决定。

契约 schema_version=1，0.2/0.3 新键均可选；0.3 加命名像素策略而不改变旧契约含义。原来类型错误但被旧检查器漏放的输入现在拒绝，属于校验修复。未来移除键、改变语义或改默认输出须先明确兼容策略并增加迁移测试。合集版本号在六个 metadata 与安装器保持一致。

## 维护验收

修改规则时保存“触发任务→预期选中规则→产物→正/反例→任务外文件保护→未覆盖项”。格式、静态、引擎、真实宿主和人工证据分别报告，不使用场景数、代码行数或目录数量评分。

公共指南按 Godot 次版本链接并注明范围。社区方案标注为社区，不以流行程度作为强制要求。运行矩阵只是已测基线；C#、3D、平台认证按实际项目单独验证。

安装器默认预览，只接受本合集六个目录，清单哈希识别归属；冲突或用户修改时拒绝覆盖。新增技能需要同时更新管理器清单、格式校验、安装测试、触发案例与说明。执行项目中的代码不等于取得修改用户项目或发布权限。

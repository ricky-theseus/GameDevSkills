# CI、复跑与故障证据

工作流：`.github/workflows/ci.yml`。触发 push、pull_request 和 workflow_dispatch；没有部署、上传商店、推送代码或发布 release 步骤。GitHub 仓库为 `ricky-theseus/GameDevSkills`；实际发布检查见 [1.0.0 发布记录](../tests/RELEASE-v1.0.0.md)。提交工作流文件不等于云端已通过。

近色扩展由现有 unittest discovery 自动纳入：`tests/test_palette_audit.py` 使用真实 PNG 和只读 CLI，验证候选提示、保护色、分组用途、退役回流及漏检边界。项目 CI 仍调用同一个 `check_project.py`；近色候选 warning 不阻断，确定性的退役/色板/alpha 违规退出 1，输入或覆盖受阻退出 2。规则及配置见 [近色审计](../skills/gdev-pixel/references/palette-audit.md)，行为任务见 [案例](../tests/palette-audit-cases.md)。没有新增付费服务或商业软件依赖。

公开资料另设隐私门禁：静态 job 核对当前提交内容与作者/提交者邮箱，全部 job 上传前导出脱敏副本；导出失败不会回退上传原始目录。ZIP 与附注标签在发布前独立检查，详见 [公开发布说明](PUBLICATION.md)。

## 门禁与矩阵

1. Ubuntu 24.04 / Python 3.11：actionlint、Agent Skills/产品元数据/引用/JSON Schema 校验、工具反例、安装生命周期。
2. Windows 2022 和 Ubuntu 24.04 × Godot 4.4.1、4.5.1：官方校验引擎/模板、干净副本导入、正常与故障回归、隔离运行探针、本平台 debug 导出与可执行包启动。
3. Linux 使用 Xvfb 执行 Compatibility renderer 与截图；这是虚拟显示，不是目标设备 GPU 认证。Linux 图形步骤使用 RUNNER_TEMP 下的 ALSA 空设备配置，避免无声卡产生启动错误；不验证真实音频输出，也不改变用户配置。Windows 云端默认不要求桌面渲染。本地 Windows 另跑 `--capture`。
4. 十种工程变异另跑真实引擎，日志保存在 `.work/runtime-tests/`。失败也尝试导出脱敏证据；副本通过检查才上传，保留 14 天。
5. 0.3 静态单测增加真实 PNG 的色板/色数/alpha 正反例与不支持编码；两版引擎矩阵增加原创 `ui-kit` fixture 和错误变体，验证皮肤复用、独立译文、数据、焦点和状态。`--capture` 同时生成英/德文界面；截图生成后仍需视觉复核。

首次设置远端后应先实际完成所有 5 个 job，再由仓库维护者把 `Skill format and tools` 与四个 Godot 矩阵 job 设为 required checks。不能以本机日志代替 GitHub 的成功运行；发布流程不自动启用计费服务或修改分支保护。

CI 不接触 Codex 凭证。真实宿主评测是受信任本地任务，独立命令和真实会话证据见 `HOST-EVALUATION.md`；没有用静态测试代替模型行为。更换技能描述或重要约束后应重跑相关宿主案例，新增负例留在 cases 中。

美术与 UI 门禁只读实际交付文件，不联网生成、不自动减色、不改色板预算、不重绘源图。Aseprite 不作为公共 CI 必装项；只检查已导出 PNG 时，源文件再导出和人工美术验收仍列未验证。颜色合规、文本独立和视觉质量分别报告，不能用一个“通过”替代三者。

## 可重复工具链

- `toolchain-lock.json` 固定两版 Godot 官方 godot-builds release、资产名和 SHA-512；`setup_godot.py` 下载校验后只提取所需引擎和当前平台 debug 模板。输出 manifest 另有文件 SHA-256，runner 使用前重新比对。
- 不使用用户的 export_templates；自定义模板路径只写入原创测试副本。真实用户项目不得照抄 CI 的测试预设覆盖发布配置。
- `requirements-dev.txt` 固定开发依赖和全部发行哈希；`pip --require-hashes` 安装。生产检查脚本仍只用标准库。
- checkout/setup-python/upload-artifact 固定完整提交 SHA（2026-11-25 解析官方 v4/v5/v4 标签）；actionlint 1.7.7 也固定官方 SHA-256。不使用浮动 latest。
- `contents: read`、checkout 不保存凭证、矩阵 fail-fast=false、并发取消过期运行、job/命令超时。没有 pull_request_target、shell 拼接 PR 文本或发布秘密。

### 本地等价命令

先准备虚拟环境和锁定依赖（README），然后：

```text
python scripts/lint_workflow.py
python scripts/run_validation.py --profile static
python scripts/setup_godot.py --version 4.4.1 --templates --output .work/toolchain.json
python scripts/run_validation.py --profile release --toolchain .work/toolchain.json
```

将版本替换为 4.5.1 重跑；Linux 的渲染档位使用 `xvfb-run -a python ... --capture`，Windows 有可用桌面/GPU时直接追加 `--capture`。Windows 建议 `python -X utf8`，工作流已设 PYTHONUTF8=1。已有锁定归档可用 `setup_godot.py --archive-cache DIR` 只读复用；仍核验原始校验和，不信任同名文件。

引擎故障测试需要 GODOT_BIN 指向控制台可执行文件、RUNTIME_EVIDENCE_DIR 指向全新目录，再运行 `python -m unittest discover -s tests -p test_runtime.py -v`。不设 GODOT_BIN 会显式跳过真实引擎测试；CI 的独立步骤必须设置。

## 结果解释与维护

每次 runner 生成新目录，不覆盖旧结果。summary 记录源码哈希集合、运行前后来源一致性、工具版本/哈希、命令、退出码、预期失败断言、截图/导出工件。原始工具退出 2 若仅缺版本实测，static 档位可将静态子集记通过，但另列版本未核验，不能外推成引擎兼容通过。

`required` fail→1，blocked/not-run→2；optional 未运行仍列出；not-applicable 说明档位依据。Godot 退出 0 但日志有错误仍失败。故障变体必须命中预期规则/对象或指定断言，解析失败不能算检出目标错误。修改源码期间生成的证据若前后哈希不同，整次运行失败；冻结代码后再跑。

版本更新步骤：核对官方发布与校验和→更新锁和规则版本说明→干净目录运行全部矩阵→保存失败/成功证据→重跑受影响宿主场景→更新兼容性声明。依赖或 action 自动更新只允许提出可审查修改，不配置自动发布/自动合并。完整二进制缓存和导出包位于 `.work`，不提交到技能库。

官方依据：[GitHub Actions secure use](https://docs.github.com/en/actions/reference/security/secure-use)、[Godot 4.4 command line](https://docs.godotengine.org/en/4.4/tutorials/editor/command_line_tutorial.html)、[Godot 官方发布](https://github.com/godotengine/godot-builds/releases)。公开标准提供工程原则，不能据此宣称已通过某公司的内部认证。

本轮补充在 WSL2 Ubuntu 本地验证两版 Linux 导出与启动，最终均通过。挂载盘 I/O 超时后切到 Linux 文件系统；并发 WSL 异常退出的运行保留为失败/未完成，最终串行验证使用同一源码。WSL 不代替云端；Linux 最终档位未请求渲染。GitHub Ubuntu 24.04 镜像的 Xvfb 依据 [官方镜像清单](https://github.com/actions/runner-images/blob/main/images/ubuntu/Ubuntu2404-Readme.md) 核对，云端结果以 1.0.0 发布记录链接的具体 run 为准。

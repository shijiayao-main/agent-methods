# swarm（分层蜂群）

[← 返回 README](../README.md) · [文档索引](README.md)

**多层级组织执行**：用户只面对主对话；主对话把需求原样交给独立 `swarm-executive`，由 executive 组织多个 `swarm-director` → `swarm-lead` → 专家 worker，层层判断、设计、执行、评审并逐级汇报，最终由 executive 交付闭环。

## 结构

```text
用户 ⇄ 主对话（薄壳：传令 / 原样呈现 executive 的大节点汇报，过程静默）
          └─ swarm-executive（executive：需求转译、组织设计、排期、终审汇报）
              └─ swarm-director（director：按领域拆分、评审门禁）
                  └─ swarm-lead（lead：按方向技术设计、派 worker）
                      └─ worker 蜂群（11 位专家 agent）
```

三个管理角色只写 `.swarm/` 管理产物；实际业务代码只由 worker 层的 `coder` 等按任务单修改。

## 什么时候用

- 大型、多领域、多方向，需要多层级规划、并行实施与逐级评审的复杂任务；
- 用户希望 AI 自己组织闭环交付，不反复被拉去拍板；
- 需要 executive 做跨领域仲裁、风险披露与统一终审。

**不适用**：单一工程改造流水（用 `/expert-team`，更快更直接）、只读多视角对抗分析（用 `/council`）、单点小改动/闲聊、纯创造类任务。需要更重评审/更大规模时用 `/xqc-swarm`。

## 使用方式

```text
/swarm <任务描述>
```

- 仅显式触发；模型认为适合时只会建议，不会自动启动。
- 任务根目录默认取用户指定路径 > 项目路径 > 当前工作目录；有 `.swarm/state.md` 时自动按续跑处理，已完成验收的部分不重派。
- **过程静默**：中间派单/回传不向用户播报；只在开工、波次验收、终审等大节点原样呈现 executive 汇报。随时说 **停止蜂群** 可中止派发。
- **最终报告**必须包含：结论、交付物、各领域结果、验证与评审证据、被驳回与返工记录、剩余风险与未验证项、下一步，以及**成功 agent 数**与**运行统计**（模型请求数、输入/输出 token、reasoning token、缓存命中及占比、未缓存输入、总 token、工具调用次数、时间跨度、按角色分表；不可得记 `N/A`）。缺任一项时主对话会要求 executive 补报。

## 治理机制

- **与其他入口的分工**：swarm 是「多层级组织执行」，`/council` 是「只读对抗核对」，`/expert-team` 是「单任务专家流水」；同一阶段不并行跑两套，先后衔接合法（如先 `/council` 钉方向，再 `/swarm` 组织落地）。
- **治理策略卡**：开工时确定 `运行强度`、`规模档`、`预算口径`、`评审强度`、`决策升级阈值`、`风险披露程度`，写入任务宪章 `<任务根目录>/.swarm/charter.md`；未指定时默认 `standard` 档，由 executive 按任务规模自判。
- **强制评审门禁**：需求规格过 `spec-reviewer` 需求门、技术方案过方案门；代码改动后必接 `verifier` + `reviewer`；涉及认证/权限/密钥/外部接口/依赖升级由 `security-reviewer` 评审；含图任务由 `vision` 看图（唯一看图角色）。
- **机械验收门**：下级报告首段固定 `SUMMARY:` 行；`P0 > 0` 必返工；`gaps > 0` 需处置；`verifier` 返回 `FAIL` 或 `NO_COMMANDS` 有明确分支；缺 `SUMMARY` 判不通过。验收看产物与证据，不看转述。
- **熔断与失败处理**：同一子任务返工 ≤ 2 次、波次上限默认 8；单个领域/worker 失败不影响整体，过半领域失败终止并报告已完成部分；缺关键信息或需不可逆决策时返回 `BLOCKED`。
- **双模式降级**：宿主派单工具不可用或不支持嵌套时，executive 返回计划书，主对话逐波代执行并回传结果；验收与下一步决策仍归 executive。各层同样不模拟调度、不编造下级结果。
- **上下文与流程优化**：任务单与回报以路径 + `SUMMARY` 引用为主，不重复贴宪章/计划书全文；同域小改动可合并派单（独立评审优先不硬并）；不重复查读前序产物（复核例外）；工具循环软预算只是收敛提醒，质量与验证完备优先；上下文膨胀且连续性要求不高时可凭产物接力。

## 产物与命名

| 产物 | 路径 |
|---|---|
| 任务宪章 / 调度台账 | `.swarm/charter.md`、`.swarm/state.md` |
| executive 最终报告 | `.swarm/artifacts/executive/EXEC_REPORT.md` |
| director 报告 | `.swarm/artifacts/<领域>/DIRECTOR_REPORT.md` |
| lead 报告 | `.swarm/artifacts/<领域>/<方向>/LEAD_REPORT.md` |
| worker 报告 | `.expert-team/artifacts/<阶段号>-<专家>-<子任务号>.md` |

面向用户汇报与产物路径使用英文注册名/代号（executive / director / lead / worker）；领域和方向目录可用中文技术名。建议业务仓库 `.gitignore` 忽略 `.swarm/` 与 `.expert-team/`。

## 前提与边界

- 需要部署三份 `swarm-*.md` 与 11 位专家 agent；缺失时入口明确报错并终止，不会模拟执行。
- agents 的 `model: sonnet` 需宿主映射到实际模型；`vision` 要求映射模型支持图像输入。
- 多层级组织比单模型直接回答更耗 token 与时间；简单/单任务请直接用主模型或 `/expert-team`。更重评审与更大规模用 `/xqc-swarm`。

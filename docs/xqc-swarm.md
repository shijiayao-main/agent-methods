# xqc-swarm（agent 自管理蜂群 · 加压猛干档）

[← 返回 README](../README.md) · [文档索引](README.md)

`xqc-swarm` 是 [`swarm`](swarm.md) 的**薄壳加压档**：复用同一套 agent-owned 管理闭环、三种协调 profile、按需选出的 minimum topology 与全部产物/汇报/传输恢复协议；不新增 agent，不重写调度逻辑。executive 仍拥有拓扑、派单、验收、返工和汇报权。差异只在默认治理策略卡与执行口径。

## 与 swarm 的关系

```text
/swarm      → 同一引擎 + 默认 standard 档（由 executive 按规模自判）
/xqc-swarm  → 同一引擎 + 默认 xqc 档：重评审 / 大规模 / 预算放开 / 少打扰用户
```

执行时先遵循 `swarm` 全部流程协议，再把本档策略卡写入任务宪章；冲突时策略卡覆盖优先，其余协议以 swarm 为准。

## 默认治理策略卡

| 字段 | xqc-swarm 默认 | 说明 |
|---|---|---|
| `运行强度` | `xqc` | 用户可能加压/挑刺/追问；AI 更谨慎，但不盲从字面 |
| `规模档` | `heavy` | 默认提高评审与并行容量；director 只在真正可分离的领域创建，不以人数凑层级 |
| `预算口径` | `放开（尽量不设硬顶）` | 容许大量 token 消耗；保留安全熔断与成本披露 |
| `评审强度` | `heavy` | 每级门禁 + 独立评审/反方复核 + 关键结论复验 |
| `决策升级阈值` | `仅极端阻塞` | 层层内部判断裁决，只上送真阻塞/不可逆需求 |
| `风险披露程度` | `全量` | 未验证项、假设、剩余风险全量披露 |
| `组织模式` | `split acceptance + adversarial re-check（默认开启）` | 产出与验收结构分离（裁判 ≠ 运动员）；关键结论终审前证伪式复核 |

用户显式说出的要求覆盖上述默认值。

## 加压口径

1. **不盲从、不怯场**：用户的压力/催促不等于照字面盲干；executive 分辨真正目标与情绪表达，转译成任务宪章，能凭证据判断的自行裁决并记入台账。
2. **更谨慎**：关键决策至少两条候选/两路证据；重要结论经独立评审或反方复核；不做无证据断言，不把“完成了”说成“已验证”。
3. **更重评审与复验**：director 评审门禁执行独立复核；lead 关键产出需验证 worker 实跑取证；executive 终审对关键结论复验，必要时加派评审风控领域。
4. **更大规模**：不够就增加真正独立的 workstream、lead/worker 与波次（在安全上限内）；不要把同一耦合文件集改名成多个 workstream，也不为人数硬造 director。
5. **层层处理**：director 消化领域决策、lead 消化方向技术决策、executive 消化跨域仲裁；用户只看 executive 的大节点汇报与最终报告。
6. **成本透明（必填）**：最终报告必须列出按唯一逻辑 handle 统计的成功 agent 数（按角色分列 + 合计）、独立传输会话与复用/续接计数，以及运行统计（模型请求数、输入/输出 token、reasoning token、缓存命中及占比、未缓存输入、总 token、工具调用次数、时间跨度、按角色分表；不可得记 `N/A`，不得编造），并附波次数/返工数/失败逻辑 appointment 数。报告还必须包含逻辑管理图、独立传输诊断和启动时间线。
7. **默认独立验收**：`split acceptance` + `adversarial re-check` 默认开启——产出与验收结构分离；验收线只裁不修，返工经产出线路由。
8. **更细拆分**：安全上限内优先更细粒度的独立所有权单元；高不确定区域用 `exploratory decomposition`（探针先行、收敛再拆），不逐项问用户。
9. **创造性结构**：宪章有依据时 executive 可任命非常规结构（探针方向、并行子方向竞标、收敛砍失败方向）——swarm 的模式库是菜单，不是上限。

## 安全熔断（放宽但不拆除）

- 同一子任务返工 ≤ 3 次，超过即 `BLOCKED`；
- 波次上限默认 16，超限 `BLOCKED`；
- 网关故障重试 ≤ 1 次并逐级缩编；
- 以上上限可由 executive 写入宪章覆盖，但不得无上限空转。

## 使用方式与产物

```text
/xqc-swarm <任务描述>
```

- 仅显式触发，模型不得自动调用；标准档普通任务用 `/swarm`，只读多视角对抗分析用 `/council`，单一工程改造流水用 `/expert-team`，单点小改动/闲聊直接用主模型；先后衔接合法（如先 `/council` 钉方向，再 `/xqc-swarm` 加压落地）。
- 主对话仍是薄壳传令/界面：过程静默，原样呈现 executive 大节点汇报与最终报告。
- 产物路径与命名沿用 swarm：`.swarm/charter.md`、`.swarm/state.md`、`.swarm/artifacts/executive/` 下自包含 HTML 报告与 `.md` 镜像（`KICKOFF_REPORT.html`、`OUTCOME_FORECAST.html`、`WAVE_ACCEPTANCE-<n>.html`、`EXEC_REPORT.html`，HTML 权威）、`DIRECTOR_REPORT.md`、`LEAD_REPORT.md`；worker 报告在 `.expert-team/artifacts/`，治理运行时在 `.governance/`。
- 管理者自持派单的 nonce 门禁、同逻辑 appointment 的 follow-up/transport continuation、断点续跑、写边界、禁中文职位称呼、`SUMMARY:` 门禁和最终活动可视化全部与 swarm 一致；缺少嵌套派单能力时在生产前返回 `manager_dispatch_unavailable`，主对话不代执行层级；单层宿主可走 swarm 的显式 `transport_mode: host_relay` 适配器（`skills/swarm/references/host-relay-transport.md`）。

## 边界

- 默认 heavy/放开意味着更高 token 与时间成本；只在确实需要重组织/重评审时使用。
- 需要先部署 `swarm`、`swarm-executive`、`swarm-lead` 与 12 位专家 agent；只有 director-fanout 拓扑还要求 `swarm-director`。缺必需 profile 会明确报错，不模拟调度。
- 模型映射前提与 swarm 相同：`model: sonnet` 需宿主映射；`vision` 的模型必须支持图像输入。

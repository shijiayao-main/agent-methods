# swarm（agent 自管理蜂群）

[← 返回 README](../README.md) · [文档索引](README.md)

**agent 自行管理闭环**：用户只面对主对话；主对话把需求原样交给独立 `swarm-executive`。executive 拥有目标解释、任务宪章、拓扑选择、调度、验收、返工、升级和最终汇报权；宿主派单与工作流原语只执行或强制这些决定，不能替 executive 管理。executive 按方向归属选择最小充分拓扑：一个产出方向走 `lead-direct`；两个及以上独立方向必须创建不参与产出的 `swarm-director`，每个方向各有一名 `swarm-lead`。面向用户的节点/最终报告由 `user-writer` 呈现服务从 executive 的事实 brief 成文（事实不变，executive 校验并签名；不可用时 executive 自写）。初步调研后、进入全量执行前，executive 会先交付一版面向投资人的**效果汇报（outcome forecast）**：能做到什么效果、证据、边界、选项与代价。

## 结构

```text
用户 ⇄ 主对话（薄壳：传令 / 原样呈现 executive 的大节点汇报，过程静默）
          └─ swarm-executive（executive：完整管理闭环）
              ├─ user-writer（呈现服务：把 executive 的事实 brief 写成用户可读报告；一次性、off-chain）
              ├─ lead-direct：swarm-lead → worker 蜂群（12 位专家 agent）
              ├─ director-fanout：swarm-director → swarm-lead(s) → worker 蜂群
              └─ mixed-portfolio：executive 按领域选择上述拓扑
```

管理角色只写 `.swarm/` 管理产物（orchestrator 在 expert-team mode one 另有 `.governance/capabilities/<run_id>/` 受限治理 Write）；实际业务代码只由 worker 层的 `coder` 等按任务单修改。`user-writer` 是呈现服务（不是管理层）：executive 在节点处一次性派单，不占 span、不进返工/除名记录；它不决策，只把事实 brief 写成 `.swarm/artifacts/executive/` 下的自包含 HTML dashboard 与 `.md` 镜像（事实不变，越界不写其他文件）。

**文档受众边界**：`anti-doc-ddos` 只作用于用户可读输出（`user-writer` 成文的节点/最终报告、交付给用户的文档、主对话自己的用户可见消息）；内部过程文档（`.swarm/charter.md`、`.swarm/state.md`、task order、`DIRECTOR_REPORT.md`/`LEAD_REPORT.md`、worker 报告、`SUMMARY:` 行、证据/义务表格）是 agent-facing 协议件，保持固定结构、不做可读性重排。

## 组织模式（executive 按任务选择）

三层 director 链只是一种拓扑；executive 在开工组织设计时从模式库选择最小充分结构并写入任务宪章。五条原则绑定所有拓扑：

1. **裁判 ≠ 运动员**：产物的最终裁定者不得是它的产出管理者；独立门禁（reviewer / verifier / spec-reviewer）不可省略。
2. **按需展开、任务毕即散**：特设结构（如独立验收线）只为本次宪章存在，收尾即解散，绝不常设。
3. **路径优先交接**：跨结构交接只传产物路径 + `SUMMARY:` 行，接收方直接读落盘产物，不层层转述。

| 模式 | executive 任命什么 | 适用 |
|---|---|---|
| `standard` | 按方向归属选择最小充分拓扑：单方向走 `lead-direct`，两个及以上独立方向才用 `director-fanout` | 默认，低风险任务 |
| `lead-direct` | executive 直派一个 `swarm-lead`；lead 负责技术设计、最少 worker、执行控制和 workstream 验收 | 单个耦合交付物或单一文件所有权边界 |
| `director-fanout` | 未参与产出的 director 管理至少两个独立方向，以及它们的边界、接口和验收 | 同一领域包含多个独立交付物、证据线、方法或验收口径 |
| `split acceptance` | 任命一位**未参与产出**的 director 实例任 acceptance director：产出域过完自身门禁后转交，其细分验收方向派 acceptance lead，再派 reviewer/verifier/spec-reviewer 实质验收；跨线交接一律经 executive 中转，两线实例不重叠 | 高风险交付、多产出域统一验收口径 |
| `adversarial re-check` | 终审前对关键结论派独立证伪式复核 | 高风险技术决策 |
| `exploratory decomposition` | 高不确定区先派小规模探针方向，收敛后再完整拆分 | 探索型目标 |
| `mixed` | 按领域混搭 | 大型异质风险任务 |

门槛：`standard` 表示最小充分组织，不表示必须凑足三层。一个产出方向等于一个 workstream 和一名 `swarm-lead`；不同问题、方法、证据归属或验收口径的证据线即使汇入同一份报告，也仍是独立方向。两个及以上独立方向必须使用 director，并要求每个方向各有一名 lead；单一方向才走 `lead-direct`。重模式只在高风险（关键交付、多产出域、用户加压）时开启，不在每次运行开满结构。另设 leaf 专家 `arbiter`（冲突裁决）：评审结论冲突、双门 P0 争议、方案僵局、前提/可行性争议、返工责任争议时给出基于证据的裁定建议；仲裁不替代评审，无真实冲突不派，终裁权仍在派出方。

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
- **过程静默**：中间派单/回传不向用户播报；只在开工、初步调研后的效果汇报（outcome forecast）、波次验收、终审等大节点原样呈现 executive 汇报。随时说 **停止蜂群** 可中止派发。
- **效果汇报（outcome forecast）**：kickoff 后先做轻量 preliminary research/feasibility；executive 按「能做到什么效果 / 调研发现（含证据类型）/ 做不到或部分能做到 / 选项与代价（预估值标注）/ 风险假设与反证 / 投资人 ask」成稿，`user-writer` 成文、executive 签名、主对话原样呈现，落盘 `.swarm/artifacts/executive/OUTCOME_FORECAST.html`（`.md` 镜像；HTML 权威）。报告返回前不派主执行波次；改变可达效果/范围/成本或给出选项时等用户决策；仅确认宪章方案则注明「无需决策，继续」。
- **最终报告**必须包含：结论、交付物、各领域结果、验证与评审证据、被驳回与返工记录、**逻辑管理图与独立传输时间线**、剩余风险与未验证项、下一步，以及按唯一逻辑 handle 统计的**成功 agent 数**、传输会话复用/续接计数和**运行统计**（模型请求数、输入/输出 token、reasoning token、缓存命中及占比、未缓存输入、总 token、工具调用次数、时间跨度、按角色分表；不可得记 `N/A`）。缺任一项时主对话会要求 executive 补报。

## 治理机制

- **与其他入口的分工**：swarm 是「多层级组织执行」，`/council` 是「只读对抗核对」，`/expert-team` 是「单任务专家流水」；同一阶段不并行跑两套，先后衔接合法（如先 `/council` 钉方向，再 `/swarm` 组织落地）。
- **治理策略卡**：开工时确定 `运行强度`、`规模档`、`预算口径`、`评审强度`、`决策升级阈值`、`风险披露程度`、`组织模式`，写入任务宪章 `<任务根目录>/.swarm/charter.md`；未指定时默认 `standard` 档，由 executive 按任务规模自判。决策升级阈值默认包含**结构性产品取舍**（改变用户可见行为/输出格式/失败语义/兼容性/接受限制的选项）。
- **强制评审门禁**：需求规格过 `spec-reviewer` 需求门、技术方案过方案门（含强制 **Premise audit**：核心前提、证据状态、反证条件、逻辑矛盾检查；自相矛盾是 P0 而非边界说明）；代码改动后必接 `verifier` + `reviewer`；涉及认证/权限/密钥/外部接口/依赖升级由 `security-reviewer` 评审；含图任务由 `vision` 看图（唯一看图角色）。
- **机械验收门**：下级报告首段固定 `SUMMARY:` + `INSTANCE:` 行；`P0 > 0` 必返工；`gaps > 0` 需处置；`verifier` 返回 `FAIL` 或 `NO_COMMANDS` 有明确分支；缺 `SUMMARY`/`INSTANCE` 判不通过；义务台账为 `Obligation | Evidence type | Evidence path | Checked by | Verdict`。验收看产物与证据，不看转述。
- **方向判断与证据校准**：证据分层——只有真实输出回放（真实输入/模型输出/数据跑真实 pipeline，含误杀/漏放阈值）或用户 ground truth 能支撑真实世界主张；合成样本、静态检查、单测、设计自洽、同模型/同上下文 review（只是程序独立，不是认识论独立）只证明内部一致性。真实数据/模型输出类交付物必须在宪章写真实输出回放义务，验收标准须含真实运行可测结果；拿不到则标 `unverified`。约束（fail-closed、不擅自改产品等）不是前提成立的证据。
- **结构性产品取舍升级**：改变用户可见行为、输出/数据格式、失败语义（fail-closed/open、误杀/漏放取舍）、兼容性或接受限制的选项必须 `BLOCKED (category: needs user decision)` 交回用户，带选项/影响/代价/推荐；不默认选程序上最省事的 no-approval 选项。
- **实例花名**：每个逻辑 appointment 自取 `<注册角色>-<昵称>`（昵称取自用户输入语言的名著/影视特色角色，不取普通人名或演员名），并必须使用该输入语言的正常文字：中文请求使用汉字，禁止拼音或拉丁转写；英文请求使用拉丁文字。报告头写 `INSTANCE: <handle>`，账本 instance registry 登记唯一性；返工/续跑沿用同花名。因传输层丢 payload 而创建 fresh session 时，只要职责、作者身份和验收边界未变，就用同一 handle 记录为 transport continuation；因执行失败而 replacement 才起新花名。per-instance 表按逻辑 handle 一行归并，成功 agent 数按去重 handle 计数；`user-writer` 与 `arbiter` 是 off-chain 服务，标 `user-writer#N` / `arbiter#N`，不进入主管理图、直接下属或 span。
- **熔断与失败处理**：同一子任务返工 ≤ 2 次、波次上限默认 8；单个领域/worker 失败不影响整体，过半领域失败终止并报告已完成部分；缺关键信息或需不可逆决策时返回 `BLOCKED`。
- **管理者自持派单（fail closed）**：主对话只派发初始 executive；executive、director、lead 都必须证明自己持有可调用的 spawn/follow-up/message 工具，并在生产前完成 nonce 往返。缺失能力时返回 `BLOCKED (category: manager_dispatch_unavailable)`，主对话不代执行层级或转述专家结果。已建立的逻辑 appointment 优先通过同会话 follow-up 续接；只有 nonce/follow-up 证明传输会话失联时，才由所属管理者用同一 handle 记录 transport continuation。逻辑 appointment 与传输会话分别统计，最终报告必须展示账本驱动的逻辑管理图、独立传输诊断和启动时间线。单层宿主（如 ZCode，仅根对话持有 `Agent`/`SendMessage`）下唯一例外是显式 `transport_mode: host_relay` 传输适配器（`skills/swarm/references/host-relay-transport.md`）：管理者仍自写任务单与验收并输出 `RELAY_DISPATCH`/`RELAY_FOLLOWUP`/`RELAY_DONE` 指令，主对话只机械代传指令与产物路径 + `SUMMARY:`，不承担管理、设计或验收。
- **上下文与流程优化**：任务单与回报以路径 + `SUMMARY` 引用为主，不重复贴宪章/计划书全文；同域小改动可合并派单（独立评审优先不硬并）；不重复查读前序产物（复核例外）；工具循环软预算只是收敛提醒，质量与验证完备优先；上下文膨胀时在同一逻辑 appointment 内做紧凑的产物路径接力，不能仅因上下文大就新建逻辑 agent。
- **增值回报**：内部每条回报（worker → lead → director → executive）= `SUMMARY:` 行 + 产物路径 + 一句最有信息量的增量信号（关键发现/风险/偏差）；纯状态回报不展开成段、不为过程叙述耗 token；executive 主业是成果汇报（各节点）与管理下游，把有用信号攒进下一个节点汇报。
- **用户出口呈现**：executive 在每个节点写「事实 brief」（结论、数字、表格、必填字段），派单 `user-writer` 成文，校验事实不变后签名；主对话仍原样呈现。可读性规范（`anti-doc-ddos`）只在用户可读输出上应用，过程文档不参与。

## 产物与命名

| 产物 | 路径 |
|---|---|
| 任务宪章 / 调度台账 | `.swarm/charter.md`、`.swarm/state.md` |
| 初步调研效果汇报 | `.swarm/artifacts/executive/OUTCOME_FORECAST.html`（`.md` 镜像） |
| executive 最终报告 | `.swarm/artifacts/executive/EXEC_REPORT.html`（`.md` 镜像） |
| director 报告 | `.swarm/artifacts/<领域>/DIRECTOR_REPORT.md` |
| lead 报告 | `.swarm/artifacts/<领域>/<方向>/LEAD_REPORT.md` |
| worker 报告 | `.expert-team/artifacts/<阶段号>-<专家>-<子任务号>.md` |

面向用户汇报与产物路径使用英文注册名/代号（executive / director / lead / user-writer / worker）；领域和方向目录可用中文技术名。实例花名（`<注册角色>-<昵称>`）是实例身份、不是角色名，报告/表格按花名归并。面向用户报告默认使用自包含 HTML dashboard（inline CSS/JS，无外链）与 `.md` 镜像；模板见 `skills/swarm/references/report-template.html`。建议业务仓库 `.gitignore` 忽略 `.swarm/`、`.expert-team/` 与 `.governance/`。

## 前提与边界

- 需要部署 `swarm-executive`、`swarm-lead` 与 12 位专家 agent；只有选择 `director-fanout` 时才需要 `swarm-director`。并携带 `skills/swarm/references/`（报告模板、agent-owned 编排契约、host capability 清单、governance 模型与 portable deployment 清单）及 `skills/swarm/tools/`；缺失必需 profile 时入口明确报错并终止，不会模拟执行。`user-writer` 可选：未部署或派单失败时 executive 自行撰写用户报告，不阻塞交付。
- 便携部署清单 `skills/swarm/references/deployment.yaml` 默认 `signable: false`（fail-closed）；只有 required assets 齐全、selftest/validate 通过且上下文能力声明满足后才可声明可签发。
- agents 的 `model: sonnet` 需宿主映射到实际模型；`vision` 要求映射模型支持图像输入。
- 多层级组织比单模型直接回答更耗 token 与时间；简单/单任务请直接用主模型或 `/expert-team`。更重评审与更大规模用 `/xqc-swarm`。

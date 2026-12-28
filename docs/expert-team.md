# expert-team（专家团）

[← 返回 README](../README.md) · [文档索引](README.md)

**单任务专家流水线**：把需要「调研 → 方案 → 改代码 → 验证 → 评审」或「需求 → 方案 → 规格评审 → 用例 → 文档」的任务交给独立 `orchestrator`，由它拆解、派专家、验收并汇总。适合跨多文件/多模块的工程改造，以及需要多专长协作的单任务。

## 结构

```text
用户 ─▶ 主对话（/expert-team）
          └─ orchestrator（总指挥：拆解 / 派单 / 验收 / 汇总，不写代码）
              ├─ 工程流水：researcher → Plan → coder → verifier → reviewer
              └─ 设计流水：analyst → spec-reviewer（需求门）→ architect
                          → spec-reviewer（方案门）→ 可选 test-designer / security-reviewer / tech-writer
```

`expert-team` 入口只负责环境检查、任务适配、初始委派和结果呈现；协议细节在 `agents/orchestrator.md` 与 12 位专家定义中。主对话只派发 `orchestrator`，不派发单个专家、不代写台账、不转述专家结果。orchestrator 必须证明自己持有可调用的 spawn/follow-up/message 工具并完成 nonce 往返，否则在生产前返回 `BLOCKED (category: manager_dispatch_unavailable)`。它拥有 `.expert-team/state/expert_team_state.md` 调度台账和 `.governance/capabilities/<run_id>/` 受限治理记录。

## 专家名册

| 角色 | 职责 |
|---|---|
| `orchestrator` | 总指挥：任务分解、路由、派单、验收、最终汇总；mode one 仅可写 `.governance/capabilities/<run_id>/` 受限治理记录 |
| `researcher` | 只读调查：代码定位、依赖梳理、环境与版本取证、技术调研 |
| `analyst` | 需求定义：把模糊诉求收敛成可评审规格与可判定验收标准 |
| `architect` | 方案设计：候选对比、权衡矩阵、接口/数据流、兼容迁移与风险；列出核心前提与反证条件 |
| `spec-reviewer` | 需求/方案独立评审门禁（只评不改）；含强制 premise audit（前提/证据状态/反证/逻辑矛盾） |
| `coder` | 编码实现：按任务单做最小改动并自验 |
| `reviewer` | 代码评审：正确性/完整性/影响面三维评审（只评不改） |
| `security-reviewer` | 安全评审：攻击面、权限矩阵、密钥、依赖与隐私风险 |
| `test-designer` | 测试设计：验收标准转用例与覆盖矩阵 |
| `verifier` | 验证取证：跑测试/lint/类型检查/构建，附真实输出；每条证据标注证据类别（真实输出回放/单测/合成/静态） |
| `tech-writer` | 技术文档：把已定稿的行为变更写成可交付文档草稿 |
| `vision` | 唯一看图角色：截图分析、UI 走查、设计稿比对（需多模态模型） |
| `arbiter` | 冲突裁决：评审结论冲突、双门 P0 争议、方案僵局、前提/可行性争议、返工责任争议时给出基于证据的裁定建议（只裁不评质量，终裁权归派出方） |

## 什么时候用

- 跨多文件/多模块、需要调查→实现→验证→评审的工程改动；
- 需要多种专长协作（调研 + 实现 + 评审 + 取证，或需求 + 方案 + 测试 + 文档）；
- 任务包含截图/设计稿，需要看图和改代码联动；
- 需求模糊，需要先做需求规格、方案设计或独立评审。

**不适用**：单点小改动、一次检索能回答的问题、纯讨论/闲聊。不满足时直接用主模型，省 token。

## 使用方式

```text
/expert-team <任务描述>
```

- 仅显式触发，模型不会自动调用；命中适配判据时会先给出带规模和波次预估的建议行，等用户确认。
- 任务描述可附路径、约束与验收期望；不明确时入口会先澄清再委派。
- 启动时主对话只提示已交给 orchestrator；随时可说 **停止专家团** 中止。专家级进度由 orchestrator 管理，主对话只呈现它实际返回的 milestone、最终结果或 BLOCKED，不编造不可观察的进度。

## 质量与协作机制

- **强制门禁**：需求规格过 `spec-reviewer` 需求门、方案过方案门（含强制 premise audit：核心前提、证据状态、反证条件、逻辑矛盾检查；自相矛盾是 P0 而非边界说明；`P0 > 0` 返工）；代码改动后必接 `verifier` 取证与 `reviewer` 评审；涉及认证/权限/密钥/外部接口/依赖升级触发 `security-reviewer`；含图任务只派 `vision`；评审结论真冲突时派 `arbiter` 仲裁并按其建议裁决。
- **证据校准与产品取舍升级**：只有真实输出回放（真实输入/模型输出/数据跑真实 pipeline）或用户 ground truth 才能支撑真实世界主张；合成样本、静态检查、单测、设计自洽、同模型/同上下文 review 只证明内部一致性（同源不是认识论独立）。改变用户可见行为/输出格式/失败语义/兼容性或接受限制的选项属结构性产品取舍，必须返回 `BLOCKED (category: needs user decision)` 交回用户，不默认选无需请示的选项。
- **任务单自包含**：每张任务单含目标、范围边界、上下文、硬约束、可判定验收标准与产物路径六项，并带实例身份规则（自取花名 `<注册角色>-<昵称>`，报告头 `INSTANCE: <handle>`）；专家看不到主对话历史。
- **产物落盘**：专家报告写到 `<任务根目录>/.expert-team/artifacts/<阶段号>-<专家>-<子任务号>.md`，首段 `SUMMARY:` + `INSTANCE:` 固定行；orchestrator 读取落盘产物验收并维护调度台账。
- **熔断与阻断**：同一子任务返工不超过 2 次；累计派单上限 12、波次上限 8；缺信息、需用户决策或管理者缺少可调用派单能力时返回结构化 `BLOCKED`，不猜测、不编造。
- **管理者自持派单**：主对话只派发 orchestrator；orchestrator 用自身可调用工具派发、follow-up、验收和返工。会话传输失联时保留同一逻辑 appointment 与 handle 续接，不把层级交给主对话代执行。
- **上下文优化**：路径优先引用、独立小改动可合并派单、前序结论不重复调查；工具调用软预算只是收敛提醒，质量与验证完备优先。

## 产物与依赖

- 运行产物：`<任务根目录>/.expert-team/artifacts/` 与治理运行时 `.governance/`（建议业务仓库 `.gitignore` 忽略）；便携部署携带 `skills/swarm/tools/` 与 `skills/swarm/references/governance.model.yaml`，默认 deployment `signable: false`，缺失必需资产或 selftest 失败时不得宣称可签发。
- 模型前提：agents 的 `model: sonnet` 是宿主别名，需映射到实际模型；`vision` 依赖的模型必须支持图像输入。
- 无管理者派单能力的环境：入口在创建生产工作前 fail closed，返回 `manager_dispatch_unavailable`；不会生成由主对话代执行的计划书。

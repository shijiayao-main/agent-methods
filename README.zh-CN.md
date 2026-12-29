# agent-methods

[English](README.md) | **简体中文** | [日本語](README.ja.md)

一套面向 Claude Code / ZCode 的多智能体协作与文档输出方法，包含 9 个 skill 与 17 个 agent。

| Skill | 作用 | 触发 | 详细说明 |
|---|---|---|---|
| `expert-team` | 单任务专家流水线（调研/需求/方案/编码/评审/验证/文档/看图/安全/测试设计） | 显式 `/expert-team` | [docs/expert-team.md](docs/expert-team.md) |
| `swarm` | agent 自管理蜂群：executive 负责完整闭环，并选择最小充分拓扑（`lead-direct` 或条件式 `director-fanout`） | 显式 `/swarm` | [docs/swarm.md](docs/swarm.md) |
| `xqc-swarm` | `swarm` 的加压档：重评审、大规模、预算放开 | 显式 `/xqc-swarm` | [docs/xqc-swarm.md](docs/xqc-swarm.md) |
| `council` | 议会对抗分析：N 视角并行 → 高置信主张对抗核对 → 共识攻击 → 终审仲裁（只读） | 显式 `/council` | [docs/council.md](docs/council.md) |
| `combo` | 组合编排：议会钉方向 → 专家团落地，段间用结构化 brief（`combo_brief.md`）移交 | 显式 `/combo` | [docs/combo.md](docs/combo.md) |
| `anti-doc-ddos` | 面向用户的输出规范：结构分层 + 简洁克制的措辞（不处理 AI 过程文档） | 起草用户可读文档/回答前自动加载（也可显式） | [docs/anti-doc-ddos.md](docs/anti-doc-ddos.md) |
| `skill-creator` | 创建/优化/评测 skill（内置英文优先与输出语言约定） | 创建、修改、评测 skill 时 | `skills/skill-creator/SKILL.md` |
| `commit-fusion` | 时间衰减式 git 历史融合：越早的提交按日/周/月/季/年逐级合桶，内容逐字节校验不变，时间戳归一为桶周期起点 | 显式 `/commit-fusion` | `skills/commit-fusion/SKILL.md` |
| `expert-team-cleanup` | 归档 expert-team 过期产物：扫描各任务根的 `.expert-team/artifacts/`，把不活跃任务中超过 7 天的报告移入 `.expert-team/archive/`，并报告可二次清理的旧批次 | 显式 `/expert-team-cleanup` | `skills/expert-team-cleanup/SKILL.md` |

前五个是多 agent 协作入口，只在你显式触发时启动；`anti-doc-ddos` 是横向写作规范，仅在生成面向用户的输出——报告、方案、评审、复盘、总结、指南或面向用户的实质性回答——时自动生效，**不处理 AI 生成的过程文档**（agent 间报告、task order、台账、`SUMMARY:` 行、证据表格），不替代任何入口。`skill-creator`、`commit-fusion` 与 `expert-team-cleanup` 为独立工具，同样仅显式触发。

## 一张图看结构

```text
用户 ─▶ 主对话
        ├─ /expert-team ─▶ orchestrator ─▶ 12 位专家（含 arbiter 冲突裁决）
        │
        ├─ /council ─▶ N 个视角（并行）─▶ 对抗核对 ─▶ 共识攻击 ─▶ 终审仲裁（议会内部步骤）
        │
        ├─ /combo ─▶ 议会段（钉方向）─▶ combo_brief.md ─▶ 专家团段（落地）
        │
        └─ /swarm 或 /xqc-swarm ─▶ executive（完整管理闭环 + 最小充分拓扑）
                                     ├─▶ user-writer（从 executive 的事实 brief 成文用户可读报告）
                                     ├─▶ lead-direct：lead → 同一批 12 位专家
                                     └─▶ director-fanout（仅 2+ 个独立归属方向）：
                                           director → leads → 同一批 12 位专家

用户可读输出 ──▶ 主模型生成面向用户的报告/文档/回答时自动加载 anti-doc-ddos
                   （AI 过程文档不是它的目标；swarm 用户报告由 user-writer 成文）
```

协作入口共享同一批 agent 文件；区别只在组织方式和治理强度。swarm 是 **agent 自管理闭环**：executive 拥有宪章、拓扑、排期、验收、返工、升级和汇报权，宿主派单与工作流原语只负责执行或强制这些决定。一个产出方向等于一个 workstream 和一名 `swarm-lead`；不同问题、方法、证据归属或验收口径的证据线即使汇入同一份报告，也仍是独立方向。两个及以上独立归属方向必须创建不参与产出的 director，并给每个方向一名 lead。`xqc-swarm` 改变评审压力和容量，不改变管理归属。每个委派管理者都必须先证明自己持有可调用的 spawn/follow-up/message 工具并完成 nonce 往返，否则生产开始前返回 `BLOCKED (manager_dispatch_unavailable)`。逻辑 appointment 通过 follow-up 复用，同 handle 的 transport continuation 单独记账；最终报告把逻辑管理图、off-chain 服务车道、独立宿主传输诊断和启动时间线分开呈现。`council` 全程只读，走 Workflow 工具而非派发 agent 文件。`combo` 用结构化 brief 衔接两个引擎、不新增运行规则。`anti-doc-ddos` 只管用户可读输出。

## 怎么选

| 场景 | 用哪个 |
|---|---|
| 一个工程任务，需要"调查 → 方案 → 改代码 → 验证 → 评审" | [`/expert-team`](docs/expert-team.md) |
| 大型任务需要 agent 自行管理闭环，并且只为真正可分离的工作流增加协调层 | [`/swarm`](docs/swarm.md) |
| 同样复杂，但希望更重评审/复验、更大规模、不轻易把问题抛回给你 | [`/xqc-swarm`](docs/xqc-swarm.md) |
| 只读多角度对抗分析 / 重要结论交付前交叉验证 | [`/council`](docs/council.md) |
| 一次搞定：对抗分析钉死方向，再工程落地 | [`/combo`](docs/combo.md) |
| 写/改报告、方案、评审、复盘、总结或长回答 | 自动加载 [`anti-doc-ddos`](docs/anti-doc-ddos.md)，也可显式 `/anti-doc-ddos` |
| 个人单分支仓库攒了一堆 commit 历史，想融合/衰减压缩 | [`/commit-fusion`](skills/commit-fusion/SKILL.md) |
| 已收尾任务的 `.expert-team/` 产物堆积，需要归档清理 | [`/expert-team-cleanup`](skills/expert-team-cleanup/SKILL.md) |
| 单点小改动、一次检索能答、闲聊 | 主模型直接处理 |

## 仓库结构

```text
agent-methods/
├── README.md                 # English
├── README.zh-CN.md           # 简体中文
├── README.ja.md              # 日本語
├── install.sh
├── docs/                     # 各 skill 详细说明
│   ├── README.md             # 文档索引
│   ├── expert-team.md
│   ├── swarm.md
│   ├── xqc-swarm.md
│   ├── council.md
│   ├── combo.md
│   └── anti-doc-ddos.md
├── skills/
│   ├── expert-team/SKILL.md
│   ├── swarm/
│   │   ├── SKILL.md
│   │   ├── references/{agent-owned-orchestration.md, agent-visualization.md, host-capabilities.json, host-relay-transport.md, report-template.html, governance.model.yaml, deployment.yaml}
│   │   └── tools/            # 便携治理校验器与 schema
│   ├── xqc-swarm/SKILL.md
│   ├── council/SKILL.md
│   ├── combo/SKILL.md
│   ├── anti-doc-ddos/
│   │   ├── SKILL.md
│   │   └── references/{TEMPLATES.md, WRITING_STYLE.md}
│   ├── skill-creator/        # skill 编写与评测工具链
│   ├── commit-fusion/        # 时间衰减 git 历史融合（仅手动触发）
│   └── expert-team-cleanup/  # expert-team 过期产物归档（仅手动触发）
└── agents/                   # 17 个：orchestrator + 12 位专家 + 3 个 swarm 管理角色 + user-writer
```

## 安装

把本目录放到一个固定位置，然后运行：

```bash
cd /path/to/agent-methods
./install.sh
```

默认会查找已有的 `~/.claude`、`~/.zcode`、`~/.agents`，把 9 个 skill 和 17 个 agent 软链进去（都不存在时默认 `~/.claude`）；已存在的同名项会先备份为 `*.bak-<时间>`。重启对应会话后生效。

常用选项：

```bash
./install.sh --host all        # 同时部署到 .claude / .zcode / .agents
./install.sh --host claude     # 只部署到 Claude Code
./install.sh --copy            # 复制文件而不是软链
./install.sh --uninstall       # 移除本脚本部署的软链/副本
```

部署位置：

```text
~/.claude/skills/{swarm,xqc-swarm,expert-team,council,combo,anti-doc-ddos,skill-creator,commit-fusion,expert-team-cleanup}/SKILL.md
~/.claude/agents/{orchestrator,researcher,...,arbiter,swarm-lead,user-writer}.md
（~/.zcode、~/.agents 结构相同）
```

## 使用前要确认的两件事

1. **模型映射**：agent 文件里的 `model: sonnet` 是别名，需要宿主把它映射到实际模型（在 Claude Code / ZCode 的模型设置里配置）。换模型只改部署层映射，不用改本仓库文件。
2. **看图角色**：`vision` 是专家团唯一看图角色，映射到的模型必须支持图像输入；否则含图任务会明确返回阻塞，不会编造结果。

宿主若不向 owning manager 暴露可调用的嵌套派单和 follow-up 能力，协作入口会在生产开始前以 `BLOCKED (category: manager_dispatch_unavailable)` 停止。主对话只能派发初始 orchestrator 或 executive，绝不代执行层级或转述专家报告。管理者先用 nonce 证明任务送达和同 appointment follow-up；若某个传输会话无法接收后续消息，该管理者在同一逻辑 appointment 和 handle 下记录 continuation。以主对话为中心的扁平传输星图属于能力门禁失败，不是组织设计。在只有主对话持有 `Agent`/`SendMessage` 的单层宿主（如 ZCode）上，可走 `skills/swarm/references/host-relay-transport.md` 定义的显式 `transport_mode: host_relay` 适配器：管理者仍自写任务单与验收并发出 `RELAY_DISPATCH` / `RELAY_FOLLOWUP` 指令，主对话只机械代传指令并回传产物路径 + `SUMMARY:`，不拥有管理权。`anti-doc-ddos` 不依赖模型别名或派单工具。

## 运行时会写哪些文件

任务过程中的报告写在任务根目录下，建议在业务仓库的 `.gitignore` 中加上：

```gitignore
.expert-team/
.swarm/
.governance/
```

| 入口 | 产物位置 |
|---|---|
| `expert-team` | `.expert-team/artifacts/<阶段>-<专家>-<子任务>.md` |
| `swarm` / `xqc-swarm` | `.swarm/charter.md`、`.swarm/state.md`、`.swarm/artifacts/...`（自包含 HTML 报告 + `.md` 镜像，如 `EXEC_REPORT.html`/`.md`；`DIRECTOR_REPORT.md`、`LEAD_REPORT.md`）、治理运行时 `.governance/` |
| `council` | 不写文件（只读）；产出为对话中呈现的分析裁定 |
| `combo` | 任务根目录的 `combo_brief.md`（议会段裁定）+ 落地段的 `.expert-team/artifacts/...` |
| `anti-doc-ddos` | 无管理产物；仅显式审阅/改写文本时生成新文件（默认 `<原名>_clean.<扩展名>`，不覆盖原文件） |

所有专家报告有统一的摘要首行，便于续跑和验收；管理层只写管理产物，`orchestrator` 拥有 `.expert-team/state/expert_team_state.md` 与 `.governance/capabilities/<run_id>/` 受限治理记录，`user-writer` 只写 `.swarm/artifacts/executive/` 下的用户报告 HTML/MD；实际业务代码只由 `coder` 等执行角色按任务单修改。swarm 与 `xqc-swarm` 最终报告还包含账本驱动的逻辑管理图、独立传输会话诊断和按启动时间排列的时间线。`anti-doc-ddos` 的自动加载依赖宿主按 description 触发 skill，不自动加载时可显式 `/anti-doc-ddos`；它只管面向用户的输出，AI 过程文档（agent 间报告、task order、台账、`SUMMARY:` 行、证据表格）保持协议格式，不是它的处理对象。

## 更多说明

- 各 skill 详细说明：[docs/README.md](docs/README.md)
- 设计要点、边界与质量门禁：见各 skill 文档；快速了解可从 [docs/swarm.md](docs/swarm.md) 与 [docs/anti-doc-ddos.md](docs/anti-doc-ddos.md) 看起。

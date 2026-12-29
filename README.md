# agent-methods

**English** | [简体中文](README.zh-CN.md) | [日本語](README.ja.md)

A set of multi-agent collaboration and document-writing methods for Claude Code / ZCode, containing 9 skills and 17 agents.

| Skill | Purpose | Trigger | Docs |
|---|---|---|---|
| `expert-team` | Single-task expert pipeline (research / requirements / design / coding / review / verification / docs / vision / security / test design) | Explicit `/expert-team` | [docs/expert-team.md](docs/expert-team.md) |
| `swarm` | Agent-owned swarm: the executive runs the closed management loop and selects the minimum sufficient topology (`lead-direct` or conditional `director-fanout`) | Explicit `/swarm` | [docs/swarm.md](docs/swarm.md) |
| `xqc-swarm` | Pressure-test variant of `swarm`: heavier review, larger scale, looser budget | Explicit `/xqc-swarm` | [docs/xqc-swarm.md](docs/xqc-swarm.md) |
| `council` | Adversarial council analysis: N perspectives in parallel → adversarial cross-checking → consensus attack → final arbitration (read-only) | Explicit `/council` | [docs/council.md](docs/council.md) |
| `combo` | Combined orchestration: council pins the direction → expert team lands the work, with a structured handoff brief (`combo_brief.md`) | Explicit `/combo` | [docs/combo.md](docs/combo.md) |
| `anti-doc-ddos` | User-facing output conventions: layered structure + concise, filler-free prose (not for internal process artifacts) | Auto-loaded before user-facing documents/answers (or explicit) | [docs/anti-doc-ddos.md](docs/anti-doc-ddos.md) |
| `skill-creator` | Create, improve, and benchmark skills (with English-by-default authoring conventions) | Create/edit/optimize a skill | `skills/skill-creator/SKILL.md` |
| `commit-fusion` | Time-decayed git history fusion: commits merge into progressively coarser time buckets as they age (day/week/month/quarter/year), content byte-verified, timestamps normalized to bucket period starts | Explicit `/commit-fusion` | `skills/commit-fusion/SKILL.md` |
| `expert-team-cleanup` | Archive stale `expert-team` artifacts: scan each task root's `.expert-team/artifacts/`, move reports older than 7 days in inactive tasks to `.expert-team/archive/`, and report purgeable old batches | Explicit `/expert-team-cleanup` | `skills/expert-team-cleanup/SKILL.md` |

The first five are multi-agent entry points and start only on explicit invocation. `anti-doc-ddos` is a cross-cutting writing standard that takes effect automatically when producing user-facing outputs — reports, designs, reviews, retrospectives, summaries, guides, and substantive answers addressed to the user — and **not** for AI-generated internal process artifacts (agent-to-agent reports, task orders, ledgers, `SUMMARY:` lines, evidence tables); it does not replace any entry point. `skill-creator`, `commit-fusion`, and `expert-team-cleanup` are standalone toolkits — explicit-only as well.

## Architecture at a glance

```text
User ─▶ Main conversation
        ├─ /expert-team ─▶ orchestrator ─▶ 12 experts (incl. arbiter for verdict clashes)
        │
        ├─ /council ─▶ N perspectives (parallel) ─▶ adversarial cross-check ─▶ consensus attack ─▶ arbiter merge (in-council step)
        │
        ├─ /combo ─▶ council segment (pins direction) ─▶ combo_brief.md ─▶ expert-team segment (lands the work)
        │
        └─ /swarm or /xqc-swarm ─▶ executive (closed management loop + minimum topology)
                                     ├─▶ user-writer (words user-facing reports from the executive's factual brief)
                                     ├─▶ lead-direct: lead → same 12 experts
                                     └─▶ director-fanout (only for 2+ independently owned directions):
                                           director → leads → same 12 experts

User-facing output ──▶ anti-doc-ddos auto-loads when the main model writes user-facing reports/documents/answers
                                   (internal process artifacts are not its target; swarm user-facing reports are worded by user-writer)
```

The collaboration entry points share the same set of agent files; they differ only in organization and governance intensity. Swarm is an **agent-owned closed loop**: the executive owns chartering, topology, scheduling, acceptance, rework, escalation, and reporting; host dispatch and workflow primitives only execute or enforce those decisions. One producing direction equals one workstream and one `swarm-lead`; different evidence lanes remain separate directions even when they feed one report. Two or more independently owned directions require a non-producing director with one lead per direction. `xqc-swarm` changes review pressure and capacity, not this ownership model. Every delegating manager must prove its own callable spawn/follow-up/message tools and complete a nonce round trip before production; otherwise the run returns `BLOCKED (manager_dispatch_unavailable)`. Logical appointments are reused through follow-up, while same-handle transport continuations are recorded separately. Final reports show the logical management graph, off-chain service lane, separate transport diagnostic, and launch timeline. `council` is read-only and uses the Workflow tool instead of dispatching agent files. `combo` chains the two engines with a structured handoff brief instead of new rules. `anti-doc-ddos` works across all entry points for user-facing output only.

## Choosing a skill

| Scenario | Use |
|---|---|
| One engineering task needing "investigate → design → change code → verify → review" | [`/expert-team`](docs/expert-team.md) |
| Large task where an agent should own the closed loop and only create coordination for genuinely separable workstreams | [`/swarm`](docs/swarm.md) |
| Same complexity, but with heavier review/re-verification, larger scale, and less bouncing decisions back to you | [`/xqc-swarm`](docs/xqc-swarm.md) |
| Read-only multi-angle adversarial analysis / cross-verifying important conclusions | [`/council`](docs/council.md) |
| Both in one go: adversarial analysis to pin the direction, then engineering landing | [`/combo`](docs/combo.md) |
| Writing/editing reports, designs, reviews, retrospectives, summaries, or long answers | Auto-loads [`anti-doc-ddos`](docs/anti-doc-ddos.md); can also be invoked as `/anti-doc-ddos` |
| Personal single-branch repo with piled-up commit history to fuse / decay-compress | [`/commit-fusion`](skills/commit-fusion/SKILL.md) |
| Piled-up `.expert-team/` artifacts from finished tasks need archiving | [`/expert-team-cleanup`](skills/expert-team-cleanup/SKILL.md) |
| Small single-point edits, questions answerable by one lookup, chit-chat | Handled directly by the main model |

## Repository layout

```text
agent-methods/
├── README.md                 # English
├── README.zh-CN.md           # 简体中文
├── README.ja.md              # 日本語
├── install.sh
├── docs/                     # Detailed skill docs (Chinese for now)
│   ├── README.md             # Docs index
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
│   │   └── tools/            # portable governance validators + schemas
│   ├── xqc-swarm/SKILL.md
│   ├── council/SKILL.md
│   ├── combo/SKILL.md
│   ├── anti-doc-ddos/
│   │   ├── SKILL.md
│   │   └── references/{TEMPLATES.md, WRITING_STYLE.md}
│   ├── skill-creator/        # skill authoring + eval toolkit
│   ├── commit-fusion/        # time-decayed git history fusion (manual-only)
│   └── expert-team-cleanup/  # stale expert-team artifact archiver (manual-only)
└── agents/                   # 17: orchestrator + 12 experts + 3 swarm management roles + user-writer
```

## Installation

Clone or place this directory at a fixed location, then run:

```bash
cd /path/to/agent-methods
./install.sh
```

By default it detects existing `~/.claude`, `~/.zcode`, and `~/.agents` directories and symlinks the 9 skills and 17 agents into them (falling back to `~/.claude` if none exist). Existing entries with the same name are backed up as `*.bak-<timestamp>`. Restart the corresponding session to take effect.

Common options:

```bash
./install.sh --host all        # deploy to .claude / .zcode / .agents at once
./install.sh --host claude     # deploy to Claude Code only
./install.sh --copy            # copy files instead of symlinking
./install.sh --uninstall       # remove symlinks/copies deployed by this script
```

Deployment locations:

```text
~/.claude/skills/{swarm,xqc-swarm,expert-team,council,combo,anti-doc-ddos,skill-creator,commit-fusion,expert-team-cleanup}/SKILL.md
~/.claude/agents/{orchestrator,researcher,...,arbiter,swarm-lead,user-writer}.md
(same layout under ~/.zcode and ~/.agents)
```

## Two prerequisites

1. **Model mapping**: `model: sonnet` in agent files is an alias that the host must map to a concrete model (configure in the Claude Code / ZCode model settings). Switching models only changes the deployment-layer mapping; no files in this repo need to change.
2. **Vision role**: `vision` is the only image-capable role in the expert team; the mapped model must support image input. Otherwise image tasks explicitly report a blocker instead of fabricating results.

If the host does not expose callable nested dispatch and follow-up to the owning manager, collaboration entry points stop with `BLOCKED (category: manager_dispatch_unavailable)` before production. The main conversation may dispatch only the initial orchestrator or executive; it never executes the hierarchy or relays expert reports. Managers first prove payload delivery and same-appointment follow-up with nonces. If a transport session cannot receive a follow-up, that manager records a continuation under the same logical appointment and handle; a flat main-centred transport star is a failed capability gate, not an organization. On single-level hosts (e.g. ZCode) where only the root conversation has `Agent`/`SendMessage`, the run may use the explicit `transport_mode: host_relay` adapter in `skills/swarm/references/host-relay-transport.md`: managers still write all orders and acceptance and emit `RELAY_DISPATCH` / `RELAY_FOLLOWUP` directives, while the root conversation only mechanically carries directives and returns artifact paths + `SUMMARY:` without management authority. `anti-doc-ddos` does not depend on model aliases or dispatch tools.

## Runtime files

Task reports are written under the task root. Add the following to your project's `.gitignore`:

```gitignore
.expert-team/
.swarm/
.governance/
```

| Entry point | Artifacts |
|---|---|
| `expert-team` | `.expert-team/artifacts/<stage>-<expert>-<subtask>.md` |
| `swarm` / `xqc-swarm` | `.swarm/charter.md`, `.swarm/state.md`, `.swarm/artifacts/...` (self-contained HTML reports + `.md` mirrors such as `EXEC_REPORT.html`/`.md`; `DIRECTOR_REPORT.md`, `LEAD_REPORT.md`), governance runtime `.governance/` |
| `council` | No file writes (read-only); output is an analysis verdict presented in the conversation |
| `combo` | `combo_brief.md` at the task root (council-segment verdict) + `.expert-team/artifacts/...` for the landing segment |
| `anti-doc-ddos` | No management artifacts; only creates new files on explicit review/rewrite (default `<name>_clean.<ext>`, never overwrites the original) |

All expert reports start with a unified summary line for resumption and sign-off. Management roles only write management artifacts; `orchestrator` owns `.expert-team/state/expert_team_state.md` and restricted governance records under `.governance/capabilities/<run_id>/`, while `user-writer` writes only user report HTML/MD under `.swarm/artifacts/executive/`; actual code changes are made solely by execution roles such as `coder` per task orders. Swarm and `xqc-swarm` final reports also include the ledger-backed logical management graph, separate transport-session diagnostic, and chronological launch timeline. Auto-loading of `anti-doc-ddos` depends on the host triggering skills by description; invoke `/anti-doc-ddos` explicitly when it is not auto-loaded. It applies to user-facing output only — internal process artifacts (agent-to-agent reports, task orders, ledgers, `SUMMARY:` lines, evidence tables) keep their protocol format and are not its target.

## More

- Detailed skill docs: [docs/README.md](docs/README.md)
- Design notes, boundaries, and quality gates: see each skill doc; start with [docs/swarm.md](docs/swarm.md) and [docs/anti-doc-ddos.md](docs/anti-doc-ddos.md).

---
name: xqc-swarm
description: "Pressure-test tier of swarm (`/xqc-swarm`): same executive → director → lead → worker engine, defaults intensity xqc, heavy scale/review, relaxed budget, split acceptance + adversarial re-check. Use when the user wants to go heavy, pressure-test, or demand acceptance under pressure, or names the xqc tier. Invoke only via `/xqc-swarm`; the model must not call it automatically. Not for: standard tasks (`/swarm`), read-only analysis (`/council`), single engineering pipelines (use `/expert-team`)."
---

<!-- governance:begin context=xqc-swarm -->
context: xqc-swarm
entry: skills/xqc-swarm/SKILL.md
managed_scope_version: 1.0
<!-- governance:end -->

# Hierarchical Swarm · Pressure-test Tier (xqc-swarm)

This skill is the **thin pressure-test tier** of `swarm`: the inner engine, the three management roles, artifact paths, reporting protocol, and manager-owned fail-closed capability gate all follow `/swarm` (`skills/swarm/SKILL.md`) and the three `swarm-*` agent definitions; no new agents, no rewritten scheduling logic. The only difference from `/swarm` is **the default governance policy card and execution stance**.

## 1. Relationship to swarm and boundaries

- **Same inner engine**: main conversation dispatches only the independent executive (`swarm-executive`); that executive dispatches directors (`swarm-director`), directors dispatch leads (`swarm-lead`), and leads dispatch workers through their own callable tools. Level-by-level review reports, `SUMMARY` gate, management writes `.swarm/`, worker artifacts `.expert-team/artifacts/`, ledger `.swarm/state.md`, and checkpoint/resume are identical to `/swarm`. If any manager lacks callable dispatch/follow-up tools, the run is BLOCKED before production; there is no main-relayed fallback outside the explicit single-level `transport_mode: host_relay` adapter defined in `skills/swarm/references/host-relay-transport.md`.
- **Agent-owned authority is unchanged**: the executive still owns the closed management loop and selects the minimum topology from `skills/swarm/references/agent-owned-orchestration.md`. `xqc` increases review pressure and scale; it never turns a fixed workflow or the main conversation into the manager.
- Before executing, read the full process protocol in `skills/swarm/SKILL.md`, then merge this file's policy overrides into the task charter; **if swarm SKILL conflicts with this file, this file's policy-card defaults win; all other protocols follow swarm SKILL**.
- **Explicit trigger only**: run only when the user runs `/xqc-swarm` or explicitly asks for "xqc-swarm / heavy tier / pressure tier"; the model must not call it automatically, only recommend it to the user.
- **Not-for routing**: normal standard tasks use `/swarm`; read-only multi-perspective adversarial analysis uses `/council`; single engineering pipelines use `/expert-team`; purely creative tasks (no objective criteria) and single-point edits or chit-chat are handled by the main model.
- **Never run both in parallel for the same stage**; **sequencing is valid** (e.g. use `/council` to pin down the direction first, then `/xqc-swarm` to execute under pressure).
- The main conversation remains the thin relay/UI: no process narration, only present the signed one-line conclusion + artifact link of the executive's milestone reports and final report (never the body), no management decisions; the executive still independently manages domain organization and final reporting.

**Language**: Respond in the language the user writes in; write reports, task orders, and artifacts in the same language unless the user specifies otherwise. Protocol field names (`SUMMARY:`) and registered role/report identifiers stay as specified.

## 2. Default governance policy card (the core difference)

When dispatching the executive, pass this default card directly (explicit user statements override defaults):

| Field | xqc-swarm default | Notes |
|---|---|---|
| `Run intensity` | `xqc` | Pressure-test: the user may push back / nitpick / press; the AI is more careful and **does not blindly follow** literal wording |
| `Scale` | `heavy` | Heavy review and parallel capacity by default; create directors only for genuinely separable domains, never to satisfy a headcount. Each level may increase worker capacity and waves within safe limits. |
| `Budget stance` | `Relaxed (avoid hard caps where possible)` | Allows large token consumption; safety breakers and cost disclosure remain |
| `Review intensity` | `heavy` | Every-level gate + independent review/adversarial re-check + re-verification of key conclusions |
| `Decision escalation threshold` | `Extreme blockers only` | Decisions resolved within levels, rarely bounced back to the user; only real blockers/irreversible requirements escalate |
| `Risk disclosure level` | `Full` | Unverified items, assumptions, and remaining risks disclosed in full |
| `Structure pattern` | `split acceptance` + `adversarial re-check` (auto-on) | Producing and accepting are structurally separated (judge ≠ player); key conclusions get a falsification-style re-check before final review; see swarm SKILL §1a |

xqc inherits swarm's HTML report contract (**self-contained HTML**; `KICKOFF_REPORT.html` / `OUTCOME_FORECAST.html` / `EXEC_REPORT.html` paths per swarm SKILL §7) and span rule (a producing director requires **at least two workstreams**; single workstream compresses to lead-direct). xqc's finer decomposition does not license renaming one coupled file set into two workstreams.

Safety breakers still apply (relaxed, not removed): same deliverable defect class rework ≤ 2 (round 3 forbidden → BLOCKED/redesign; round 2 requires prior attempts + rotation), default wave limit 16 (beyond → BLOCKED), gateway failure retry ≤ 1 then scale down level by level; these limits may be overridden in the charter by the executive, but never run unbounded.

## 3. Pressure-test stance (binding on the executive and all levels)

1. **Don't follow blindly, don't flinch**: user pressure/nitpicking/urging is not a reason to follow literal wording blindly; it demands more accurate judgment — the executive separates "real goal + pressure expression" and translates it into the task charter; decides from context and evidence and records it in the ledger; only real blockers (missing key material, irreversible product decisions) become BLOCKED.
2. **More careful**: key decisions have at least two candidates / two lines of evidence; important conclusions get independent review or adversarial re-check; no unsupported assertions; never call "done" "verified".
3. **Heavier review and re-verification**: director gates must perform independent review (review worker or peer review); lead key outputs require a verification worker's actual-run evidence; executive final review in heavy mode re-verifies key conclusions and adds a review/risk domain when needed.
4. **Larger scale**: heavy by default; add directors/leads/workers and waves if not enough (within safety limits); each level judges how many agents are needed from the task, no need to ask the user item by item.
5. **Resolve at each level**: directors resolve domain decisions, leads resolve workstream technical decisions, executive resolves cross-domain arbitration and charter interpretation — rarely ask the user; the user only sees the executive's milestone reports and final report.
6. **Cost transparency (mandatory; reporting to the user is a hard requirement)**: both the final report and the main conversation's closeout must explicitly list the "successful agent count" (by registered role + total) and "run statistics" (**token consumption and elapsed time: model requests (incl. retries), input token, output token (of which reasoning token), cache-hit (cache read) token and its share of input, uncached input, total token, tool calls (main conversation / subagents separately) and cumulative tool duration, failed requests/tool calls, start/end time (`+08:00`) and total duration + per-phase elapsed time, per-role table, per-instance workload table**; plus wave count / rework count / failed agents / BLOCKED count; large consumption is allowed but must never be hidden). **Data must be measured**: per `skills/swarm/SKILL.md` §10, first query the host telemetry DB `~/.zcode/cli/db/db.sqlite` read-only (`session` recursively for descendant subagent sessions, `model_usage` for tokens/requests/errors, `tool_usage` for tool calls; include the main conversation's `zcode-agent` `main_turn` requests and list them separately); `agent_*/metadata.json` is for cross-check only (resume overwrites it, so do not sum directly); only if truly unavailable record `N/A` with a reason, never fabricate or present an estimate as measured data; if the executive report misses any item, the main conversation must not treat the work as delivered (request a supplement, or fill from the telemetry DB read-only and state the source). Reports are **self-contained HTML** dashboards; report `management share` / per-role share and duplicate cost.
   The final report also includes the mandatory ledger-backed logical management graph, separate host transport-session diagnostic, and session launch-order timeline from `skills/swarm/references/agent-visualization.md`. Logical agents and transport sessions are counted separately; reuse-first follow-up is mandatory, and missing reporting edges or a main-centred transport star fail the topology gate rather than being presented as the design.
7. **Independent acceptance by default**: `split acceptance` + `adversarial re-check` are on by default — producing and accepting are structurally separated (judge ≠ player); the acceptance line rules but never patches, and rework routes back through the producing line. Appoint an acceptance director only when acceptance decomposes into at least two workstreams; otherwise dispatch a non-producing acceptance lead directly.
8. **Finer decomposition**: prefer finer workstream/worker splits within safety limits; never manufacture extra leads for span; heavy still requires at least two workstreams per producing director; for high-uncertainty areas use `exploratory decomposition` — small probe workstreams first, then split fully on what survives — without asking the user item by item.
9. **Creative structure**: the executive may appoint unconventional structures per task (probe workstreams, competing parallel sub-directions with converge-and-cut) when the charter justifies it — the pattern library in swarm SKILL §1a is a menu, not a ceiling.

## 4. Artifacts, boundaries, and fallback

- Artifact paths, write boundaries, and naming guard all follow `/swarm`: management writes only `.swarm/` artifacts; worker reports go to `.expert-team/artifacts/` with a fixed `SUMMARY:` first paragraph; actual code changes only by the worker layer; user-visible role names use English registered names/codes (executive/director/lead/worker), reports and level directories use English identifiers (`executive/EXEC_REPORT.md`, `DIRECTOR_REPORT.md`, `LEAD_REPORT.md`), no generic job titles.
- **Context and process optimization**: follow `/swarm`'s path-first references, merged small dispatches, no duplicate lookups, soft tool-loop budget (convergence reminder, not a hard cap), local reads and summarized output, and relay-on-demand rules — xqc's large scale makes removing duplicated-work waste (repeating full plans/charters) even more important, but quality, verification, and review completeness come first; never skip necessary verification to save cost.
- **Run-once-cite-everywhere**: applies equally (one independent authoritative gate per fingerprint; identical full-scope repeats are duplicate cost, not new evidence; independent re-runs on suspicion/negative/tamper are valid).
- **Manager-owned dispatch gate and design gates**: every delegating manager must have callable spawn/follow-up/message tools in its own session; missing capability returns `BLOCKED (category: manager_dispatch_unavailable)` before production. Design/order `preflight_evidence`, worker `design_discrepancy`, P2 one-shot batching, and order-defect debits follow swarm SKILL §8/§9.
- **Fail closed with no simulation**: when tools are missing or nested dispatch is unsupported, stop with the capability blocker; **never let the main conversation execute the hierarchy**, never simulate scheduling, and never fabricate lower-level results.
- The main conversation's task prompt to the executive (registered name `swarm-executive`) must carry the seven policy-card overrides: `run intensity=xqc`, `scale=heavy`, `budget stance=relaxed`, `review intensity=heavy`, `decision escalation threshold=extreme blockers only`, `risk disclosure level=full`, `structure pattern=split acceptance + adversarial re-check`.
- The three reused agents are fixed: `swarm-executive` (executive), `swarm-director` (director), `swarm-lead` (lead); workers reuse existing expert agents.

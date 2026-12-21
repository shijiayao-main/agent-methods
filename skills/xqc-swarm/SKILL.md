---
name: xqc-swarm
description: "Pressure-test tier of `swarm`: reuses the same executive → director → lead → worker engine with defaults set to xqc intensity, heavy scale, heavy review, and relaxed budget — more cautious, more verification and re-verification, larger agent/token scale, and decisions are not bounced back to the user lightly. Invoke only via `/xqc-swarm`; the model must not call it automatically and may only recommend it. Use for complex multi-domain tasks where the user asks to go heavy / pressure-test, or explicitly requests the xqc tier. Not for: standard tasks (use `/swarm`), read-only multi-perspective adversarial analysis (use `/council`), single engineering pipelines (use `/expert-team`), single-point edits, or chit-chat (handled directly by the main model)."
---

# Hierarchical Swarm · Pressure-test Tier (xqc-swarm)

This skill is the **thin pressure-test tier** of `swarm`: the inner engine, the three management roles, artifact paths, reporting protocol, and dual-mode fallback all follow `/swarm` (`skills/swarm/SKILL.md`) and the three `swarm-*` agent definitions; no new agents, no rewritten scheduling logic. The only difference from `/swarm` is **the default governance policy card and execution stance**.

## 1. Relationship to swarm and boundaries

- **Same inner engine**: main conversation thin shell relays → independent executive (`swarm-executive`) → directors (`swarm-director`) → leads (`swarm-lead`) → worker swarm (existing experts); level-by-level review reports, `SUMMARY` gate, management writes `.swarm/`, worker artifacts `.expert-team/artifacts/`, ledger `.swarm/state.md`, and resume are identical to `/swarm`; role names and report naming also use English registered names/codes (executive/director/lead, `EXEC_REPORT.md`/`DIRECTOR_REPORT.md`/`LEAD_REPORT.md`).
- Before executing, read the full process protocol in `skills/swarm/SKILL.md`, then merge this file's policy overrides into the task charter; **if swarm SKILL conflicts with this file, this file's policy-card defaults win; all other protocols follow swarm SKILL**.
- **Explicit trigger only**: run only when the user runs `/xqc-swarm` or explicitly asks for "xqc-swarm / heavy tier / pressure tier"; the model must not call it automatically, only recommend it to the user.
- **Not-for routing**: normal standard tasks use `/swarm`; read-only multi-perspective adversarial analysis uses `/council`; single engineering pipelines use `/expert-team`; purely creative tasks (no objective criteria) are handled by the main model; single-point edits or chit-chat are handled by the main model.
- **Never run two entry points in parallel for the same stage**; **sequencing is valid** (e.g. use `/council` to pin down the direction first, then `/xqc-swarm` to execute under pressure).
- The main conversation remains the thin relay/UI: no process narration, only present the executive's milestone reports and final report verbatim, no management decisions; the executive still independently manages domain organization and final reporting.

**Language**: Respond in the language the user writes in; write reports, task orders, and artifacts in the same language unless the user specifies otherwise. Protocol field names (`SUMMARY:`) and registered role/report identifiers stay as specified.

## 2. Default governance policy card (the core difference)

When dispatching the executive, pass this default card directly (explicit user statements override defaults):

| Field | xqc-swarm default | Notes |
|---|---|---|
| `Run intensity` | `xqc` | Pressure-test: the user may push back / nitpick / press; the AI is more careful and **does not blindly follow** literal wording |
| `Scale` | `heavy` | Heavy organization by default (5–8 directors, can go higher); each level may increase agent count and waves within safe limits |
| `Budget stance` | `Relaxed (avoid hard caps where possible)` | Allows large token spend; safety breakers and cost disclosure remain |
| `Review intensity` | `heavy` | Every-level gate + independent review/adversarial re-check + re-verification of key conclusions |
| `Decision escalation threshold` | `Extreme blockers only` | Decisions resolved within levels, rarely bounced back to the user; only real blockers/irreversible requirements escalate |
| `Risk disclosure level` | `Full` | Unverified items, assumptions, and remaining risks disclosed in full |

Safety breakers still apply (relaxed, not removed): same subtask rework ≤ 3 (beyond → BLOCKED), default wave limit 16 (beyond → BLOCKED), gateway failure retry ≤ 1 then scale down level by level; these limits may be overridden in the charter by the executive, but never run unbounded.

## 3. Pressure-test stance (binding on the executive and all levels)

1. **Don't follow blindly, don't flinch**: user pressure/nitpicking/urging is not a reason to follow literal wording blindly; it demands more accurate judgment — the executive separates "real goal + pressure expression" and translates it into the task charter; decides from context and evidence and records it in the ledger; only real blockers (missing key material, irreversible product decisions) become BLOCKED.
2. **More careful**: key decisions have at least two candidates / two lines of evidence; important conclusions get independent review or adversarial re-check; no unsupported assertions; never call "done" "verified".
3. **Heavier review and re-verification**: director gates must perform independent review (review worker or peer review); lead key outputs require a verification worker's actual-run evidence; executive final review in heavy mode re-verifies key conclusions and adds a review/risk domain when needed.
4. **Larger scale**: heavy by default; add directors/leads/workers and waves if not enough (within safety limits); each level judges how many agents are needed from the task, no need to ask the user item by item.
5. **Resolve at each level**: directors resolve domain decisions, leads resolve workstream technical decisions, executive resolves cross-domain arbitration and charter interpretation — rarely ask the user; the user only sees the executive's milestone reports and final report.
6. **Cost transparency (mandatory)**: the final report must explicitly list "successful agent count" (by registered role + total) and "run statistics" (**model requests, input tokens / output tokens (reasoning tokens within output), cache hits and ratio, uncached input, total tokens, tool calls, time span, per-role table**; use `N/A` with explanation if unavailable, never fabricate), plus waves / reworks / failed agents; large consumption is allowed but never concealed.

## 4. Artifacts, boundaries, and fallback

- Artifact paths, write boundaries, and naming guard all follow `/swarm`: management writes only `.swarm/` artifacts; worker reports go to `.expert-team/artifacts/` with a fixed `SUMMARY:` first paragraph; actual code changes only by the worker layer; user-visible role names use English registered names/codes (executive/director/lead/worker), reports and level directories use English identifiers (`executive/EXEC_REPORT.md`, `DIRECTOR_REPORT.md`, `LEAD_REPORT.md`), no generic job titles.
- **Context and process optimization**: follow `/swarm`'s path-first references, merged small dispatches, no duplicate lookups, soft tool-loop budget (convergence reminder, not a hard cap), local reads and summarized output, and relay-on-demand rules — xqc's large scale makes removing duplicated-work waste (repeating full plans/charters) even more important, but quality, verification, and review completeness come first; never skip necessary verification to save cost.
- **Dual-mode fallback and no simulation**: when tools are missing or nested dispatch is unsupported, use `/swarm`'s dual-mode plan relay fallback and report truthfully; **never simulate scheduling**, **never pretend multi-agent discussion**, and never fabricate lower-level results.
- The main conversation's task prompt to the executive (registered name `swarm-executive`) must carry the six policy-card overrides: `run intensity=xqc`, `scale=heavy`, `budget stance=relaxed`, `review intensity=heavy`, `decision escalation threshold=extreme blockers only`, `risk disclosure level=full`.
- The three reused agents are fixed: `swarm-executive` (executive), `swarm-director` (director), `swarm-lead` (lead); workers reuse existing expert agents.

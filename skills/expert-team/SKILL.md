---
name: expert-team
description: "Multi-agent expert team entry point. Recommend when any holds: multi-file/multi-module engineering change; investigate → design → implement → verify workflow; coding + review + verification collaboration; multi-specialty work (requirements, design, spec review, test design, docs); image tasks needing the vision role. Invoke only via `/expert-team`; the model must not call it automatically; recommend only with matched criteria. Not for: single-point edits, one-lookup questions, pure discussion."
---

<!-- governance:begin context=expert-team -->
context: expert-team
entry: skills/expert-team/SKILL.md
managed_scope_version: 1.0
<!-- governance:end -->

# Multi-Agent Expert Team Entry (expert-team)

This skill is the sole `/` slash-command entry for the "multi-agent expert team" (orchestrator + researcher / coder / reviewer / verifier / vision / analyst / architect / spec-reviewer / test-designer / tech-writer / security-reviewer / arbiter). The expert team's operating protocol is fully defined in `agents/orchestrator.md` (invisible to the main model, loaded only at runtime); this file is a thin shell containing only what **by structure must be handled by the main conversation**: environment awareness, delegation input quality, progress visibility, and fail-closed BLOCKED handling.

**Language**: Respond in the language the user writes in; write reports, task orders, and artifacts in the same language unless the user specifies otherwise. Protocol field names (`SUMMARY:`) and registered role/report identifiers stay as specified.

## 1. Purpose and trigger boundary

- **Explicit trigger only**: run this skill only when the user runs `/expert-team` or explicitly asks to enable the expert team; the model must not call it automatically during normal work, only recommend it to the user.
- **The recommendation line must be structured**: when recommending, output one fixed-format line — `[Suggest expert team] Matched: <list each matched fit criterion> | Estimated: <experts> experts · <waves> waves | Enable?` — putting the scale estimate before the user's nod; the decision on large token spend stays with the user, interaction cost is one confirmation.
- **The expert team is heavy artillery**: multi-agent collaboration costs significantly more tokens than the main model working alone; recommend enabling only when the task truly needs decomposition and collaboration; simple tasks should be handled directly by the main model.

## 2. Environment self-check and parameter check

- **Environment self-check (mandatory before starting)**:
  1. **Check the team exists**: confirm `orchestrator` is in the available agent list (Claude Code/ZCode: check the available agent type list; other hosts: check their agent registration mechanism); if not, tell the user "this entry requires the 13-agent expert team under agents/ deployed (Claude Code/ZCode: ~/.claude/agents/ etc.; other hosts: their agent registration mechanism)" and stop — **never simulate scheduling, never play expert team members and fabricate results**.
  2. **Check main dispatch only to the orchestrator**: confirm this conversation can dispatch the initial `orchestrator`. The main conversation never dispatches individual experts.
  3. **Orchestrator owns the capability gate**: the orchestrator must have callable spawn/follow-up/message tools in its own runtime session before expert work begins. Prompt text or `tools:` metadata is not capability evidence. If the schema is absent or a call returns `unsupported call`, it returns `BLOCKED (category: manager_dispatch_unavailable)` and the run stops before production; there is no scheduling-plan relay fallback.
  4. **Check vision mapping (optional)**: if the host settings are readable and the sonnet alias mapping does not include image input, warn in advance: "vision will not be able to read images; image tasks will be BLOCKED".
- **One input**: the task description (may include relevant paths, constraints, and acceptance expectations).
- If the task description is unclear, **clarify with the user first; don't guess**; the clarified full description becomes the delegation context.
- Relevant context already in this conversation (paths, conclusions, preferences given by the user) is packed into the delegation — experts cannot see the conversation history.

## 3. Task fit assessment

Join the team only if **any** criterion holds (consistent with the frontmatter description criteria):

1. Engineering changes spanning multiple files/modules (single-point edits: the main model is faster and cheaper).
2. A "investigate → implement → verify" multi-stage workflow is needed.
3. Multiple specialties must collaborate: coding + review + evidence gathering.
4. The task includes images requiring visual inspection.
5. Requirements are vague and need structured, reviewable requirements specs and decidable acceptance criteria (analyst).
6. Technical design/selection/trade-offs are needed, or requirements/design need independent review before implementation (architect + spec-reviewer).
7. Acceptance criteria need conversion into test cases and a coverage matrix (test-designer), or finalized behavior changes need a documentation draft (tech-writer), or permissions/keys/external interfaces need a security review (security-reviewer).

If none holds: tell the user directly the main model can handle it (saves tokens); if the user still insists, respect the user's decision.

## 4. Delegation protocol

Call the `orchestrator` agent via the dispatch tool (tool name `Agent` or legacy `Task`, per the current environment); the task prompt must include:

- **User's verbatim request**: the original task description (avoid paraphrase distortion).
- **Full task context**: goal, scope boundaries, relevant paths, known conclusions, constraints, and acceptance expectations; only necessary information, no whole-conversation-history dump; long documents/prior conclusions preferably attach path + summary instead of full text (required paths and key constraints must be stated); task orders may include a suggested soft budget for tool calls and a read-only scope (convergence reminder, not a hard cap; quality and verification completeness first — never drop necessary evidence or review for the budget). If the context already has upstream analysis conclusions or prior reports (e.g. `/combo`'s `combo_brief.md`), pack their final conclusions and key claims as "known conclusions" with report paths, and note in the delegation "upstream conclusions are reusable; do not re-investigate".
- **Routing hint**: when the task involves images (screenshots/designs/photos), remind orchestrator to dispatch vision — the only image-capable role (granularity/batching controlled by orchestrator's dispatch spec).
- **State and progress hint**: tell orchestrator the task root and ledger path. The orchestrator owns expert dispatch and state updates; missing reverse messaging may reduce progress notifications but never transfers expert dispatch to the main conversation.
- **Artifact directory**: tell it the task root and expert artifact directory `<task root>/.expert-team/artifacts/`, and declare "expert reports must be persisted; returns give only artifact path + summary + SUMMARY line" — artifact persistence is the baseline against context-compression loss; orchestrator should refuse to dispatch if a task order lacks artifact paths.
- **Resume probe (mandatory before delegating)**: first check whether `<task root>/.expert-team/state/expert_team_state.md` exists — if so, attach the ledger path in the delegation context and note "this is a resume: read the ledger first to rebuild state; completed and accepted subtasks are not re-dispatched or re-investigated" (covers re-entry after session interruption, user stop, or gateway failure handoff to a human); **if the user didn't give the root, clarify the root before delegating** (ties to §2 clarification duty), no dangling probes.
- **Fail-closed capability declaration** (fixed at the end of the task prompt): "Probe your own callable spawn/follow-up tools before any expert work. If they are absent or unsupported, return `BLOCKED (category: manager_dispatch_unavailable)`; do not emit a scheduling plan for the main conversation to execute."

## 5. Progress and control protocol

The main conversation dispatches only the orchestrator and presents its
user-visible milestone, final report, or BLOCKED result. It does not receive or
relay individual expert reports and must not describe expert-level progress it
cannot observe.

- After dispatching the orchestrator, emit one line: `[Expert team] Started → orchestrator`; include "say **stop expert team** at any time to abort".
- The orchestrator owns expert dispatch, counters, acceptance, and progress. If
  native reverse messaging is available it may send concise milestones; the
  main conversation presents those verbatim without inventing missing progress.
- If the user says "stop expert team", the main conversation stops presenting
  further work and requests/records orchestrator cancellation using the native
  interrupt capabilities actually available. In-flight results are not accepted.
- The orchestrator, not the main conversation, fills the dispatch description
  and traceability fields on expert dispatches.
- "Blocked" or "no capability" must be shown promptly; silence is never filled
  with fabricated progress.

## 6. Result handling

- **Final summary report** → present the key points (what was done / why / verification evidence / remaining risks / suggested next steps); don't paste long text verbatim; point the user to the artifact directory path to inspect original expert reports.
- **BLOCKED** → present the blocker returned by orchestrator, including `manager_dispatch_unavailable` or missing information, wait for correction, then re-delegate. Completed intermediate artifacts are reused after the input arrives, not rerun.
- **Scheduling plan without a capability-bearing orchestrator is invalid** → treat it as `BLOCKED (category: manager_dispatch_unavailable)`. The main conversation must not enter a delegated execution loop, dispatch named experts, write the orchestrator ledger for it, or relay reports as a substitute for manager-owned dispatch.

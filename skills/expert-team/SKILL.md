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

This skill is the sole `/` slash-command entry for the "multi-agent expert team" (orchestrator + researcher / coder / reviewer / verifier / vision / analyst / architect / spec-reviewer / test-designer / tech-writer / security-reviewer / arbiter). The expert team's operating protocol is fully defined in `agents/orchestrator.md` (invisible to the main model, loaded only at runtime); this file is a thin shell containing only what **by structure must be handled by the main conversation**: environment awareness, delegation input quality, progress narration, mode-two loop, and BLOCKED relay.

**Language**: Respond in the language the user writes in; write reports, task orders, and artifacts in the same language unless the user specifies otherwise. Protocol field names (`SUMMARY:`) and registered role/report identifiers stay as specified.

## 1. Purpose and trigger boundary

- **Explicit trigger only**: run this skill only when the user runs `/expert-team` or explicitly asks to enable the expert team; the model must not call it automatically during normal work, only recommend it to the user.
- **The recommendation line must be structured**: when recommending, output one fixed-format line — `[Suggest expert team] Matched: <list each matched fit criterion> | Estimated: <experts> experts · <waves> waves | Enable?` — putting the scale estimate before the user's nod; the decision on large token spend stays with the user, interaction cost is one confirmation.
- **The expert team is heavy artillery**: multi-agent collaboration costs significantly more tokens than the main model working alone; recommend enabling only when the task truly needs decomposition and collaboration; simple tasks should be handled directly by the main model.

## 2. Environment self-check and parameter check

- **Environment self-check (mandatory before starting)**:
  1. **Check the team exists**: confirm `orchestrator` is in the available agent list (Claude Code/ZCode: check the available agent type list; other hosts: check their agent registration mechanism); if not, tell the user "this entry requires the 13-agent expert team under agents/ deployed (Claude Code/ZCode: ~/.claude/agents/ etc.; other hosts: their agent registration mechanism)" and stop — **never simulate scheduling, never play expert team members and fabricate results**.
  2. **Predict the dispatch mode (awareness; the authoritative check is orchestrator's kickoff mode probe)**: read the orchestrator definition at its deployed location (personal `~/.claude/agents/`, `~/.zcode/agents/`, or project `.claude/agents/orchestrator.md`) — note that frontmatter `tools` always includes `Agent`/`Task` (that field describes orchestrator's runtime capability contract, not the main conversation's actual tool surface when delegating), so **a static pre-check always reports mode one and has no discriminating power**; mode determination is authoritative from orchestrator's runtime tool self-check; this conversation only checks whether its own dispatch tool and SendMessage are present and informs the user before delegating.
  3. **Check the main conversation's own capabilities**: confirm this conversation has a dispatch tool and SendMessage; if SendMessage is missing, inform the user that the "incremental re-dispatch" fallback path will be used.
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
- **State and progress hint**: tell orchestrator the task root (dispatch ledger `expert_team_state.md` defaults here); when SendMessage is missing, remind it to use the incremental re-dispatch fallback.
- **Artifact directory**: tell it the task root and expert artifact directory `<task root>/.expert-team/artifacts/`, and declare "expert reports must be persisted; relays give only artifact path + summary + SUMMARY line" — artifact persistence is the baseline against context-compression loss; orchestrator should refuse to dispatch if a task order lacks artifact paths.
- **Resume probe (mandatory before delegating)**: first check whether `<task root>/expert_team_state.md` exists — if so, attach the ledger path in the delegation context and note "this is a resume: read the ledger first to rebuild state; completed and accepted subtasks are not re-dispatched or re-investigated" (covers re-entry after session interruption, user stop, or gateway failure handoff to a human); **if the user didn't give the root, clarify the root before delegating** (ties to §2 clarification duty), no dangling probes.
- **Relay obligation declaration** (fixed at the end of the task prompt): "If the dispatch tool is unavailable in your environment, return the first-wave scheduling plan per your dual-mode protocol; each later round this conversation relays expert results via SendMessage to proceed."

## 5. Progress narration protocol (process visibility)

During multi-agent runs, the user interface may show nothing for long stretches (the VSCode plugin shows limited background subagent process — a product limitation; subagent output doesn't reach the user's terminal directly). Each beat of the expert team's work is narrated by this conversation to the user — the only process signal visible in all environments, and **only the main conversation can do it**. Narration is one line, no long text.

- **Narrate on dispatch**: immediately after dispatching, output one line without waiting: `[Expert team] Dispatched → <expert>: <one-line goal> (expected output: <stage artifact>)`
- **Narration lines must include running counts**: append at the end of each dispatch/acceptance line `[Cumulative] dispatched N · rework M` (dispatches accumulate from the first order; rework accumulates when acceptance judges rework) — the user can sense from these two numbers whether scale is out of control.
- **Fixed stop command on the first dispatch narration**: include in the same line "say **stop expert team** at any time to abort" — after stop, the main conversation immediately stops dispatching new orders, thanks in-flight expert results without accepting them, and outputs a status summary of completed parts (including ledger path).
- **Never silently end a turn during background work**: when a dispatch returns "started" rather than a final result, before ending the turn leave a user-visible line (e.g. "The expert team is working in the background; I'll narrate each completed stage here; silence in between is normal"). Never end a turn leaving nothing.
- **First action after completion-notification wake-up is narration**: narrate progress first (which expert finished what + one-line acceptance verdict), then continue acceptance and scheduling.
- **Narrate every action during the mode-two loop**: one line before and after each expert dispatch; after receiving scheduling instructions, relay their "stage progress" field.
- **Dispatch traceability**: fill the tool's description parameter on dispatch so environments supporting subagent display show inline status.
- When the user wants to view the full process panel, suggest running the `claude` CLI in a terminal (`/tasks`); this protocol guarantees minimum process visibility.

## 6. Three result-handling branches

- **Final summary report** → present the key points (what was done / why / verification evidence / remaining risks / suggested next steps); don't paste long text verbatim; point the user to the artifact directory path to inspect original expert reports.
- **"Scheduling plan"** → enter the **delegated-execution relay loop**. Iron rule: **you are only an executor; acceptance and next-step decisions always belong to orchestrator**. The plan header notes the scheduling ledger path (default `<task root>/expert_team_state.md`) — **orchestrator supplies ledger content, this conversation writes the file** and echoes the path in narration (orchestrator has no general file-writing tool and only holds restricted governance Write for `.governance/capabilities/<run_id>/` in mode one); on write failure follow the header's fallback protocol via text. Include the path in progress narration so the user can inspect authoritative state anytime.
  1. Execute only the **current wave**: dispatch named experts one by one (parallel only when mutually independent) using the dispatch tool; pass the task order's five elements **verbatim, no rewriting, no merging**; narrate per §5 before dispatch/relay. When orchestrator has no execution tools, its wave acceptance is marked "relayed acceptance" (based on relayed material, not an independent rerun) — reserve a **verifier independent rerun** at wrap-up (with exit codes and full output), codifying what has emerged organically in practice.
  2. After each expert (or small batch) returns, send the result to `orchestrator` by name via SendMessage per the plan header's [relay protocol], then stop and wait for the next scheduling instruction — **never skip the relay and execute later items directly** (the only guarantee of a live "brain").
  3. Incoming instructions can only be: next order (continue loop) / rework (forward to the original expert) / BLOCKED (forward to the user) / final report (present to the user, loop ends).
  4. If SendMessage delivery fails → incremental re-dispatch per the header's fallback: call `orchestrator` again, preferably with only three things — the original task description + **scheduling ledger file path** (orchestrator reads the file to rebuild state) + the current wave's task orders verbatim; if the ledger is unavailable, fall back to "task orders verbatim + cumulative acceptance conclusions" text mode; never re-paste full history.
- **BLOCKED** → relay missing information to the user (category + what is missing), wait for input, then re-delegate; completed intermediate artifacts are reused after the input arrives, not rerun.

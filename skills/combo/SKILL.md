---
name: combo
description: "Combined orchestration: one trigger runs 'council pins the direction → optional custom analysis segment → expert team lands the work' as one continuous job; the council and expert-team engines and their governance are unchanged — this skill is only a thin-shell connector. Invoke only via `/combo`; the model must not call it automatically and may only recommend it. Use for combined tasks needing both multi-perspective adversarial analysis and engineering landing, or when the user explicitly asks for 'council + expert team together / analyze first, then land in one go'. Not for: tasks needing only one segment (read-only multi-angle analysis → `/council`; pure engineering landing → `/expert-team`), or purely creative tasks (handled directly by the main model)."
---

# Combined Orchestration Entry (combo)

This skill is the **combined-orchestration thin shell** between the council and the expert team: one explicit trigger runs, in order, "council segment (multi-perspective adversarial analysis, pinning the direction) → optional custom analysis segment → expert-team segment (engineering landing)", with structured inter-segment handoff packaging done by the main conversation. The two single-entry operating protocols are **followed verbatim from their own SKILL files**; this file does not copy or modify them. The governance skeleton (council read-only discipline/budget, expert-team ledger/circuit breakers/SUMMARY gates) is unchanged.

**Language**: Respond in the language the user writes in; write reports, task orders, and artifacts in the same language unless the user specifies otherwise. Protocol field names (`SUMMARY:`) and registered role/report identifiers stay as specified.

## 1. Trigger boundary and fit criteria

- **Explicit trigger only**: run this skill only when the user runs `/combo` or explicitly asks for "council + expert team combination / analyze first then land in one go"; the model must not call it automatically, only recommend it to the user (when recommending, reuse expert-team's structured recommendation line format, with both segments' scale in the estimate).
- **Fit**: the task hits both segments — it needs multi-perspective adversarial analysis to pin the direction AND engineering changes to land; or the user explicitly says both are wanted.
- **Not for (routing, do not start the combo)**: analysis only, no landing → `/council`; landing only with the direction already settled → `/expert-team`; purely creative tasks (no objective criteria) → handled directly by the main model (following council §1's gate).
- **Never run both in parallel for the same stage**: the combo is a **sequential** job (council first, expert team after), not parallel.

## 2. Pre-start environment double check

1. **Check the Workflow tool** (the council segment and the custom analysis segment depend on it): in environments without it (e.g. headless chains) the council segment must not be simulated — tell the user "this entry's council segment requires Workflow tool support", with a fallback: if the direction is already fairly clear, suggest using `/expert-team` alone.
2. **Check the expert team exists**: confirm `orchestrator` is in the available agent list; if not, tell the user "the landing segment requires the expert team deployed", fallback: run the council segment as planned (it still produces the brief and conclusions) and let the main model handle landing per the user's instructions.
3. **Check the task root** (the shared anchor of both segments): if the user didn't give a root, clarify before starting; the root is where `combo_brief.md` and `expert_team_state.md` land.
4. **Budget reminder**: follow council §2 — both segments of a combo are token amplifiers; suggest the user attach `+Nk` to set a hard cap for the council segment (practical magnitude is roughly 10–30 million tokens per run, so guide with measured magnitudes; `+Nk` works only on the ad-hoc generation path; saved workflow engines have no budget API); the expert-team segment's cost is estimated by its recommendation line (experts/waves).

## 3. Council segment (run per the council SKILL in full)

- The user has explicitly triggered this conversation; the council segment **does not require a second explicit trigger**, but council's pre-start flow is **followed in full**: align scale with the user (3/5/7 perspectives) and budget, close the question definition (no start while any of the four anti-bias clauses is missing), pick perspectives from council §3's seed library and tailor them to the question, **run the council segment per council §4 (saved workflow first, template fallback — same boundary sentence as council §4)**.
- The council segment obeys the read-only discipline throughout (it constrains only the agents inside the council; it does not restrict the main conversation's later brief archiving).
- When the council finishes, present results per council §5's output protocol (verdict / battle report / surviving conclusions / rejected claims / framed risks).

## 4. Handoff packaging (council verdict → combo_brief.md)

After the council segment, the main conversation structurally packs the final verdict and writes it to `<task root>/combo_brief.md`:

```
# combo brief (council segment verdict)
## Final verdict (final_verdict)
## Surviving claims (with evidence)
## Rejected claims and why
## Premortem (when the verdict might be wrong)
## Landing suggestions (by priority)
## Custom analysis segment conclusions (if any)
## Council segment cost (agents/tokens/duration)
```

- The brief is the **cross-session resume carrier**: when /combo is re-triggered after an interruption, probe the task root first — if `combo_brief.md` already exists, skip the council segment and resume directly from the landing confirmation gate (root-directory rules also follow expert-team §4's resume probe).
- Archiving is performed by the main conversation (the council read-only discipline does not constrain the main conversation; the council verdict has confirmed this point).

## 5. Custom analysis segment (optional; runs only if the user declares it)

- When the user declares an **extra analysis/investigation segment** in the task description (what to investigate, what the pass criteria are), the orchestration layer runs it after the council segment: if by nature an independent multi-step investigation, run it as an independent workflow script; if a supplementary perspective, fold it into the council segment's VIEWS (the council segment should then include that perspective, not run it separately).
- The segment's conclusions go into combo_brief.md's "custom analysis segment conclusions" section.
- If not declared, skip this segment — don't ask, don't invent.

## 6. Landing confirmation gate (spend decision stays with the user)

Before entering the expert-team segment, present a one-line confirmation:

`[combo] Council segment done: N perspectives / M claims / K surviving | Landing estimate: <experts> experts · <waves> waves | brief: <path> | Enter landing?`

- Only on the user's nod delegate per §7; if the user wants conclusions only, no landing → this is a **normal ending** (the brief is archived and can be resumed anytime).
- If the user objects to the council verdict, first digest the objection per council's output protocol (revising the question definition and re-running the council segment if needed); do not enter landing with an open dispute.

## 7. Expert-team segment (run per the expert-team SKILL in full)

- Call `orchestrator` per expert-team §2's environment self-check and §4's delegation protocol, assembling its input per the expert-team §4 checklist, with these additions:
  - **Brief packaging**: combo_brief.md's core content (final verdict, surviving claims, landing suggestions) is packed as "known conclusions" with the full task context into the delegation (expert-team §4's existing hook), with the brief file path attached;
  - **Reuse note**: the delegation prompt says "upstream council conclusions are reusable; direction-type subtasks are not re-investigated";
  - **Resume probe** follows expert-team §4 — if `expert_team_state.md` exists, note the resume semantics.
- During landing, narrate per expert-team §5's progress protocol, action by action; handle results per its §6's three branches.

## 8. Narration and cost

- **Inter-segment narration**: council segment start/finish, custom segment execution, the landing confirmation gate, and every dispatch/acceptance in the expert-team segment — one line each.
- **Report the two segments' costs separately**: the council segment per council §5's cost narration (agents/tokens/duration); the expert-team segment per its running counts (dispatched N · rework M). One combined total line at the end.

## 9. Boundaries and self-checks

- **No overreach**: this skill defines no operating rules for the council or the expert team — on conflict inside a segment, that segment's own SKILL wins; the combined orchestration handles only ordering, packaging, and the confirmation gate.
- **Interrupted-run resume**: interruption before the council segment → **two-level judgment**: a named workflow or a kept scriptPath exists → resume via the engine (`scriptPath + resumeFromRunId`; same script and parameters mean the completed prefix hits cache 100%, rerunning only after the interruption point — rerunning the whole segment is the most expensive waste); an inline ad-hoc script without a journal → rerun the whole segment. Interruption after the brief is archived → resume from the landing confirmation gate; interruption in the expert-team segment → per expert-team's resume probe (the ledger is the only durable state source).
- **No silent auto-trigger**: this skill stays explicitly triggered; when the model thinks a combo is worthwhile it can only recommend and wait for the user's confirmation.
- **Failure tolerance**: council segment failure follows council's failure-tolerance clause (terminate and present partial results when more than half the perspectives fail); expert-team segment failure follows its BLOCKED protocol — a failure in either segment does not affect the other segment's completed artifacts (the brief / ledger are each preserved).

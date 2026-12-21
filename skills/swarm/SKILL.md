---
name: swarm
description: "Hierarchical swarm: hands the user's request to an independent executive (`swarm-executive`), which organizes directors (`swarm-director`) → leads (`swarm-lead`) → worker agents to judge, design, execute, and review level by level, with final delivery from the executive. Invoke only via `/swarm`; the model must not call it automatically and may only recommend it. Use for large, multi-domain tasks needing multi-level planning and parallel implementation, where the user wants the AI to run the loop end-to-end. Not for: read-only multi-perspective adversarial analysis (use `/council`), single engineering pipelines (use `/expert-team`), single-point edits, or chit-chat (handled directly by the main model)."
---

# Hierarchical Swarm (swarm)

This skill is the entry point for "hierarchical swarm". The user's only interface is the **main conversation**; the main conversation is a **relay and UI**, while the real management subject is the independent **executive**, who organizes level by level:

```
User ⇄ Main conversation (thin shell: relays / presents executive milestone reports verbatim, no process narration)
          └─ swarm-executive (executive: requirement translation, organization design, scheduling, managing directors, final review and reporting)
              └─ swarm-director (director: domain/technical decomposition and review gates)
                  └─ swarm-lead (lead: technical design, dispatching the worker swarm, managing output)
                      └─ worker swarm (existing expert agents)
```

**Naming and registered names**: use English registered names/codes in all user-facing text — `swarm-executive` (executive) / `swarm-director` (director) / `swarm-lead` (lead) / worker (expert registered names such as researcher / coder / ...); **do not use generic job titles in any language — such as senior management, upper-middle management, middle management, domain director, workstream lead, or chief coordinator — in user-visible reports or artifact paths**. Artifact level directories and report filenames likewise use English identifiers: `executive/EXEC_REPORT.md`, `DIRECTOR_REPORT.md`, `LEAD_REPORT.md` (domain/workstream directories may use technical names in the user's language).

**Main-conversation boundary**: do not make organization, scheduling, or technical judgments for the executive; hand the user's request to the executive verbatim; stay silent during the process and only **present verbatim** the executive-authored milestone reports and final report to the user (no rewriting, condensing, or paraphrasing for the executive). The main conversation acts as an executor only in dual-mode fallback (§5).

**Language**: Respond in the language the user writes in; write reports, task orders, and artifacts in the same language unless the user specifies otherwise. Protocol field names (`SUMMARY:`) and registered role/report identifiers stay as specified.

## 1. Trigger boundary and fit criteria

- **Explicit trigger only**: run only when the user runs `/swarm` or explicitly asks for "hierarchical swarm / enable swarm"; the model must not call it automatically, only recommend it to the user.
- **Use for**:
  - large, multi-domain, multi-workstream tasks needing **multi-level planning and parallel execution**;
  - complex closed loops needing director-level technical decomposition, lead-level workstream design, worker execution, and level-by-level review gates;
  - users who want the AI to organize and judge on its own without being pulled back to decide repeatedly.
- **Not for** (do not start; explain why and route the user):
  - **read-only multi-perspective adversarial analysis / cross-verifying important conclusions** → use `/council`;
  - **single engineering pipeline / one deep sequential task** → use `/expert-team`;
  - **wanting a heavier, pressure-test tier** → use `/xqc-swarm` (the thin pressure-test tier of this skill);
  - **single-point edits, one-lookup questions, chit-chat** → handled directly by the main model;
  - **purely creative tasks (no objective criteria)** → handled directly by the main model.
- **Division of labor with other entry points**: swarm is "multi-level organized execution"; council is "read-only adversarial verification"; expert-team is "single-task expert pipeline". **Never run both in parallel for the same stage**; **sequencing is valid** (e.g. use `/council` to pin down the direction first, then `/swarm` to organize execution).
- **No silent auto-trigger**: when the model thinks a task fits, it may only recommend (e.g. "This looks like a good fit for `/swarm` hierarchical swarm — start it?") and wait for confirmation.

## 2. Environment self-check (mandatory before starting)

1. **Check agent registration**: confirm `swarm-executive` (executive), `swarm-director` (director), and `swarm-lead` (lead) are in the available agent list (if incomplete, tell the user "this entry requires deploying the three `agents/swarm-*.md` definitions and restarting the session" and stop; **never simulate scheduling, never let the main conversation play executive/director/lead and fabricate results**).
2. **Check the dispatch tool**: confirm this conversation has an `Agent` or `Task` dispatch tool. If missing, this entry cannot run standalone — tell the user truthfully and stop (do not pretend multi-agent discussion).
3. **Check resume state**: determine the task root (user-specified > project path the user mentioned > current working directory; ask the user only if truly indeterminable). If `<task root>/.swarm/state.md` exists → this is a resume: pass the ledger path with the task order to the executive and note "read the ledger first to rebuild state; do not re-dispatch or redo parts already completed and accepted"; resume continues with artifact paths recorded in the ledger.
4. **Announce only exceptions**: when the environment is healthy, do not narrate the self-check to the user; report only missing agents, missing dispatch tools, resume state, or other conditions that affect execution.

## 3. Dispatch protocol (main conversation → executive)

Call the executive by name (registered name `swarm-executive`) via the dispatch tool; the task prompt must include:

- **User's verbatim request**: the user's original request text (do not rewrite or technically translate — translation is the executive's first duty).
- **Context**: necessary context already in this conversation (paths, conclusions, preferences, screenshots the user gave; only necessary information, no whole-conversation-history dump).
- **Context slimming**: include the user's verbatim request and necessary context only once; in later relay/re-dispatch rounds pass only the current task order and "path + SUMMARY/minimal summary"; never re-paste the charter, plan, or full historical reports.
- **Governance policy card (if the user explicitly specified one)**: pass through the user's stated scale/budget/intensity verbatim (e.g. "heavy / run loose / pressure / xqc tier"); if the user didn't say, write "default: standard, executive judges by task scale". Policy card fields: `Run intensity` (standard/xqc), `Scale` (light/standard/heavy), `Budget stance`, `Review intensity`, `Decision escalation threshold`, `Risk disclosure level` — set by the executive and written into the task charter (see `agents/swarm-executive.md` §4).
- **Task root and artifact directories**:
  - management artifacts: `<task root>/.swarm/` (`charter.md`, `state.md`, `artifacts/...`; English report and level directory identifiers see §7)
  - worker reports: `<task root>/.expert-team/artifacts/`
  - declare "expert reports must be persisted; relays give only artifact path + summary + SUMMARY line".
- **Reporting requirements**: at milestones (kickoff, wave acceptance, final review) the executive personally writes the user-facing "executive milestone report" and returns it; the main conversation only presents it verbatim; intermediate process is not narrated to the user. **The final report must explicitly give "successful agent count" (by role + total) and "run statistics" (token usage details: model requests, input tokens / output tokens / reasoning tokens within output, cache hits and ratio, uncached input, total tokens, tool calls, time span, per-role table; if unavailable write `N/A` and explain, never fabricate)**.
- **Relay obligation**: tell the executive that if the host dispatch tool is unavailable or nested dispatch is unsupported, return a plan under dual mode; the main conversation executes on its behalf and relays results via SendMessage / next-turn input.

## 4. Result handling and level-by-level reporting

- **On receiving the executive's milestone report or final report** (final report path `.swarm/artifacts/executive/EXEC_REPORT.md`): **present the executive-authored report verbatim** to the user — no rewriting, condensing, compressing key information, summarizing for the executive, or adding main-conversation progress commentary; you may append ledger and artifact paths at the end for reference. Final report structure is guaranteed by the executive (conclusion / deliverable list / per-domain result summary / verification and review evidence / rejected and rework records / remaining risks and unverified items / next steps / **successful agent count and run statistics (model requests, input tokens / output tokens, cache hits, uncached input, tool calls, time span, per-role table)**). **If the final report lacks either "successful agent count" or "run statistics (requests/input/output/cache hits etc.)", the main conversation must not treat it as complete delivery and must ask the executive to supply it.**
- **On receiving BLOCKED**: present the missing information to the user (category + what is missing + options/recommendation from the executive), wait for input, then re-dispatch the executive; keep and reuse completed intermediate artifacts, do not rerun.
- **On receiving organization plan/progress messages**: intermediate process — do not relay or narrate to the user; only feed into the §5 relay loop; if the user asks about progress, read one summary line from `state.md` and report, no level-by-level log.
- If the user objects to a result, relay the objection verbatim to the executive for handling (reopening affected domains if needed); the main conversation makes no technical rulings.

## 5. Dual-mode delegated-execution relay loop (plan fallback)

If the executive returns a "plan" (its environment lacks dispatch tools or nested dispatch is unsupported), the main conversation enters the **delegated-execution relay loop** — iron rule: **the main conversation is only an executor; acceptance and next-step decisions always belong to the executive**:

1. The plan header notes the scheduling ledger path (default `<task root>/.swarm/state.md`); **the executive supplies ledger content, the main conversation writes the file** and echoes the path back to the executive without narrating to the user; if writing fails, fall back to text.
2. Execute only the **current wave** of the plan; pass task orders **verbatim, no rewriting or merging**, without re-attaching duplicate context; do not narrate dispatch and relay to the user.
3. After each director/worker result returns, send it to `swarm-executive` by name via SendMessage per the plan header's [relay protocol] (or the channel specified by the executive), then stop and wait for the next scheduling instruction — **never skip the relay and execute later items directly**.
4. Incoming instructions can only be: next order / rework / BLOCKED / milestone report / final report. If the response includes an executive-authored milestone report, present it verbatim to the user per §6.
5. If SendMessage delivery fails → incremental re-dispatch fallback: call `swarm-executive` again with only three things — the user's verbatim request + scheduling ledger file path + the current wave's task orders verbatim (prefer letting the new instance read the file to rebuild state); never re-paste full history.

When fallback occurs at the director/lead level, the same logic is handled by that level in its own protocol; the main conversation makes no technical judgments for them.

## 6. Reporting throttling and milestone reports

- **Process silence**: the main conversation does not narrate dispatch, relays, intermediate director/lead/worker returns, ledger updates, or per-level counts; tool calls themselves are the process — add no process narration.
- **Single opener**: after the first dispatch, leave at most one minimal line: "Handed to the executive; say 'stop swarm' at any time to abort." After that, no process commentary until the executive milestone report (if the host requires turn-end text, write only a minimal status like "Working" — no levels or progress).
- **Milestones are reported by the executive personally**: the executive writes user-facing "executive milestone reports" only at key milestones — ① kickoff (task charter, policy card, organization and schedule) ② wave/domain acceptance (a wave or batch accepted, major decision, scope change, or blocker; combined into one line, not per lower-level report) ③ final review (final report). Reports are addressed directly to the user as executive (`swarm-executive`) (with titles such as "[executive milestone report · kickoff]"); the main conversation presents the original text verbatim — no rewriting, condensing, or summarizing, and never pastes lower-level raw reports to the user.
- **Stop command**: when the user says "stop swarm", immediately stop dispatching new orders, acknowledge in-flight results without accepting them, and output a status summary of completed parts (including ledger path).
- **Wake-up and Q&A**: when woken by completion notifications, run the relay loop directly without backfilling process narration; when the user asks progress, read the ledger and give a one-line summary; when the user wants details, give `.swarm/state.md` and the artifact directory path.

## 7. Artifacts, naming, and boundaries

- **Management artifacts** (written by executive/director/lead): `<task root>/.swarm/charter.md`, `.swarm/state.md`, `.swarm/artifacts/executive/EXEC_REPORT.md`, `.swarm/artifacts/<domain>/DIRECTOR_REPORT.md`, `.swarm/artifacts/<domain>/<workstream>/LEAD_REPORT.md` (plus plans, task orders, review records at each level). **Reports and level directories use English identifiers (`executive` / `DIRECTOR_REPORT.md` / `LEAD_REPORT.md`)**; domain/workstream directories may use technical names in the user's language (e.g. `knowledge-base/structure/`); protocol fields such as `SUMMARY:` keep the protocol spelling. **No generic job titles in user-visible text or reports**.
- **Worker artifacts** (written by existing experts): `<task root>/.expert-team/artifacts/<stage>-<expert>-<subtask>.md`, with a fixed `SUMMARY:` first paragraph.
- **Write boundary**: executive/director/lead write only their own management artifacts under `.swarm/`; never modify repository source or business files; actual code changes only by the worker layer (coder etc.) per task orders; one owner per file/workstream; shared interfaces/base modules finalized before parallel work.
- **Naming guard**: the three management roles' registered names are fixed as `swarm-executive` (executive), `swarm-director` (director), `swarm-lead` (lead); user-visible text and reports use English registered names/codes, not generic job titles. Do not collide with the expert roster or other agent names; workers always use existing expert agents — do not invent duplicate roles.
- **Resume and checkpoints**: `state.md` is the only durable state source; when `/swarm` is triggered again after interruption, probe the ledger first, continue from the checkpoint, and reuse artifact paths recorded in the ledger.
- **No simulation**: a missing Workflow tool or lack of nested dispatch is not a reason to stall — use dual-mode fallback; but a missing tool never justifies pretending multi-agent discussion or fabricating lower-level results.

## 8. Failures and circuit breakers

- A single domain/workstream/worker failure is handled as a failure without affecting the whole; if more than half of the domains fail, stop and report completed parts and ledger path to the user.
- Same subtask rework ≤ 2 times; beyond that BLOCKED (category: repeated rework still below standard); default wave limit 8; beyond that BLOCKED (category: task not converging, wave limit exceeded).
- Gateway failure: same subtask retry ≤ 1 time; if persistently unstable, scale down progressively (workers first, then leads, then directors); continuous failure outputs BLOCKED with completed parts.
- The main conversation must not modify the executive's final ruling; objections to results can only be relayed back to the executive.

## 9. Context and process optimization (binding on all levels; remove duplicated work, don't hard-cap tokens)

**Principle: the goal is to remove waste caused by duplicated work (re-pasting full text, repeated lookups, unbounded loops, duplicate dispatches), not to hard-cap tokens; quality and complete verification come first — no refinement, soft budget, or relay rule may cause skipping required files, necessary evidence gathering, review gates, or key context. When unsure whether something is necessary, keep it.**

- **Path-first**: charters, policy cards, plans, design documents, and prior artifacts are persisted once; task orders and reports reference "absolute path + SUMMARY line/minimal summary" instead of copying full text; required file paths and key hard constraints must still be stated.
- **Task-order refinement**: keep single task orders concise (~2–3K words is a good target), but never drop necessary constraints, acceptance criteria, or code snippets; split oversized background into files and reference by section.
- **Merged dispatch**: small changes in the same domain/file group may be merged into one dispatch (one worker can take multiple subtasks) to reduce duplicate loading; do not force-merge when parallel work or independent review is needed (review independence first).
- **No duplicate lookups**: when prior investigation/review artifacts have clear conclusions, reference path + SUMMARY instead of re-reading; re-checking when verifying or doubting a prior conclusion is unrestricted; rework orders give a gap list + original order path.
- **Cost breakdown**: report run statistics as "model requests · input tokens · output tokens (reasoning tokens within output) · cache hits and ratio · uncached input · total tokens · tool calls · time span" in a per-role table (write `N/A` when unavailable); cache hits and uncached input must be listed separately; when input/request counts are high, note the main source.
- **Soft tool-loop budget (convergence reminder, not a hard cap)**: task orders may give a suggested reference by complexity (about 20–30 calls for simple tasks; relax as needed for complex tasks) and a read-only scope; when hit, first judge whether evidence is sufficient — if yes, converge and report; if definitely not, state the gap and ask to expand the budget or split the order; **never drop necessary verification or review because of the budget**.
- **Local reads and summarized output**: locate first and read locally; keep key excerpts of command output (failure lines / pass verdict lines / SUMMARY); long logs are persisted and referenced by path; paragraphs and logs needed for failure localization or necessary evidence must be read in full — truncation applies only to irrelevant noise and full long logs; verification and management layers must not truncate evidence paragraphs.
- **Relay on demand when context grows**: when continuity requirements are low, spawn a new instance with artifacts + SUMMARY to relay; when it depends on a continuous reasoning chain/long-context consistency, keep the original session; before relaying, persist key conclusions and open items.

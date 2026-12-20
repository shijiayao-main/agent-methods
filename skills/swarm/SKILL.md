---
name: swarm
description: "Hierarchical swarm: hands the user's request to an independent executive (`swarm-executive`), which organizes directors (`swarm-director`) → leads (`swarm-lead`) → worker swarm to judge, design, execute, and review level by level, with final delivery from the executive. Invoke only via `/swarm`; the model must not call it automatically and may only recommend it to the user. Use for large, multi-domain, multi-workstream tasks requiring multi-level planning and parallel execution, where the user wants the AI to organize the loop to completion on its own. Not for: read-only multi-perspective adversarial analysis (use `/council`), single engineering pipelines (use `/expert-team`), single-point edits or chit-chat (handled directly by the main model)."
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

**Naming and registered names**: use English registered names/codes in all user-facing text — `swarm-executive` (executive) / `swarm-director` (director) / `swarm-lead` (lead) / worker (expert registered names such as researcher / coder / ...); **never use generic job titles (Chinese or English — e.g. senior management, upper-middle management, middle management, domain director, workstream lead, or chief coordinator) in user-visible reports or artifact paths**. Artifact level directories and report filenames likewise use English identifiers: `executive/EXEC_REPORT.md`, `DIRECTOR_REPORT.md`, `LEAD_REPORT.md` (domain/workstream directories may use technical names in the user's language).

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

## 1a. Organizational patterns (executive-selected structures)

The three-level chain above is the **standard backbone**; the executive shapes the organization per task by selecting from the pattern library below and writing the selection into the task charter (see `agents/swarm-executive.md` §5 Step 1). Three principles bind every pattern:

1. **Judge ≠ player**: the final acceptor of a deliverable must never be its producing manager; independent gates (reviewer / verifier / spec-reviewer) are never optional.
2. **On-demand, disbanded on completion**: special-purpose structures (e.g. an acceptance line) exist only for the charter's scope and dissolve at wrap-up — no standing bureaucracy.
3. **Path-first handoff**: cross-structure handoffs pass only the artifact path + `SUMMARY:` line — the receiving side reads persisted artifacts directly, no level-by-level re-narration.

| Pattern | What the executive appoints | Use when |
|---|---|---|
| `standard` | Directors dispatch and gate their own domains (the backbone above) | Default; routine, low-risk runs |
| `split acceptance` | An **acceptance director** — a `swarm-director` instance that produced nothing this run — takes over substantive acceptance after each producing domain's own gate passes; it splits acceptance into workstreams and dispatches **acceptance leads** (likewise non-producing `swarm-lead` instances), which dispatch `reviewer`/`verifier`/`spec-reviewer`/`security-reviewer` for substantive checks | High-stakes deliverables; many producing domains needing one acceptance yardstick; runs where judge-and-player separation must be structural |
| `adversarial re-check` | An independent falsification-style re-check of key conclusions before final review | High-risk technical decisions |
| `exploratory decomposition` | Small probe workstreams dispatched into high-uncertainty areas first; full decomposition follows what survives | Exploration-heavy goals |
| `mixed` | Per-domain combination of the above | Large runs with heterogeneous risk |

Gate: `standard` is the default; heavier patterns open only when the stakes justify them (critical deliverables, many producing domains, user pressure) — never open every structure on every run. Acceptance-line instances never overlap with producing-line instances; acceptance orders carry deliverable path + acceptance criteria, never producer self-assessment (anti-anchoring); the acceptance line rules but never patches — rework routes back through the producing line. Cross-line handoffs route through the executive (deliverable path + `SUMMARY:` line in; verdicts and rework gap lists out) — no lateral direct contact between producing and acceptance instances.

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
- **Governance policy card (if the user explicitly specified one)**: pass through the user's stated scale/budget/intensity verbatim (e.g. "heavy / run loose / pressure / xqc tier"); if the user didn't say, write "default: standard, executive judges by task scale". Policy card fields: `Run intensity` (standard/xqc), `Scale` (light/standard/heavy), `Budget stance`, `Review intensity`, `Decision escalation threshold`, `Risk disclosure level`, `Structure pattern` (standard / split acceptance / adversarial re-check / exploratory decomposition / mixed; §1a) — set by the executive and written into the task charter (see `agents/swarm-executive.md` §4).
- **Task root and artifact directories**:
  - management artifacts: `<task root>/.swarm/` (`charter.md`, `state.md`, `artifacts/...`; English report and level directory identifiers see §7)
  - worker reports: `<task root>/.expert-team/artifacts/`
  - declare "expert reports must be persisted; relays give only artifact path + summary + SUMMARY line".
- **Reporting requirements**: key milestones (kickoff, wave acceptance, final review) are written by the executive as a user-facing *Executive Milestone Report* and returned; the main conversation presents it verbatim. No process updates are broadcast mid-run. **The final report must explicitly include "successful agent count" (broken down by role + total) and "run statistics" (token consumption and elapsed time; mandatory fields and data-source procedure in §10; must be measured from real telemetry — use `N/A` only when genuinely unavailable, with a reason; never fabricate).**
- **Relay obligation**: tell the executive that if the host dispatch tool is unavailable or nested dispatch is unsupported, return a plan under dual mode; the main conversation executes on its behalf and relays results via SendMessage / next-turn input.

## 4. Result handling and level-by-level reporting

- **On receiving the executive's milestone report or final report** (final report path `.swarm/artifacts/executive/EXEC_REPORT.md`): **present the executive-authored report verbatim** to the user — no rewriting, condensing, compressing key information, summarizing for the executive, or adding main-conversation progress narration; ledger, artifact paths, and a §10 usage/elapsed-time addendum may be appended at the end for reference (clearly marked as a main-conversation addendum). Final report structure is guaranteed by the executive (conclusion / deliverable list / per-domain result summary / verification and review evidence / rejected and rework records / remaining risks and unverified items / next steps / **successful agent count and run statistics: model requests, input token / output token, reasoning token, cache-hit (cache read) token and its share, uncached input, total token, tool calls, failures/retries, start/end time and per-phase elapsed time, per-role table — see §10**). **If the final report is missing either "successful agent count" or any run-statistics item (requests/input/output/cache hits etc.), the main conversation must not treat the work as delivered**: request a supplement from the executive, or fill it in from the telemetry DB read-only (state the source and scope); **reporting usage and elapsed time to the user is a required part of closeout** (never silently skip).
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
- **Milestones are reported by the executive personally**: the executive writes user-facing "executive milestone reports" only at key milestones — ① kickoff (task charter, policy card, organization and schedule) ② wave/domain acceptance (a wave or batch accepted, major decision, scope change, or blocker; combined into one report, not per lower-level report) ③ final review (final report). Reports are addressed directly to the user as executive (`swarm-executive`) (with titles such as "[executive milestone report · kickoff]"); the main conversation presents the original text verbatim — no rewriting, condensing, or summarizing, and never pastes lower-level raw reports to the user.
- **Stop command**: when the user says "stop swarm", immediately stop dispatching new orders, acknowledge in-flight results without accepting them, and output a status summary of completed parts (including ledger path).
- **Wake-up and Q&A**: when woken by completion notifications, run the relay loop directly without backfilling process narration; when the user asks progress, read the ledger and give a one-line summary; when the user wants details, give `.swarm/state.md` and the artifact directory path.

## 7. Artifacts, naming, and boundaries

- **Management artifacts** (written by executive/director/lead): `<task root>/.swarm/charter.md`, `.swarm/state.md`, `.swarm/artifacts/executive/EXEC_REPORT.md`, `.swarm/artifacts/<domain>/DIRECTOR_REPORT.md`, `.swarm/artifacts/<domain>/<workstream>/LEAD_REPORT.md` (plus plans, task orders, review records at each level). **Reports and level directories use English identifiers (`executive` / `DIRECTOR_REPORT.md` / `LEAD_REPORT.md`)**; domain/workstream directories may use technical names in the user's language (e.g. `knowledge-base/structure/`); protocol fields such as `SUMMARY:` keep the protocol spelling. **No generic job titles in user-visible text or reports**.
- **Worker artifacts** (written by existing experts): `<task root>/.expert-team/artifacts/<stage>-<expert>-<subtask>.md`, with a fixed `SUMMARY:` first paragraph.
- **Write boundary**: executive/director/lead write only their own management artifacts under `.swarm/` and never modify repository source or business files; actual code changes only by the worker layer (coder etc.) per task orders; one owner per file/workstream; shared interfaces/base modules finalized before parallel work.
- **Naming guard**: the three management roles' registered names are fixed as `swarm-executive` (executive), `swarm-director` (director), `swarm-lead` (lead); user-visible text and reports use English registered names/codes, not generic job titles. Do not collide with the expert roster or other agent names; workers always use existing expert agents — do not invent duplicate roles.
- **Resume and checkpoints**: `state.md` is the only durable state source; when `/swarm` is triggered again after interruption, probe the ledger first, continue from the checkpoint, and reuse artifact paths recorded in the ledger.
- **No simulation**: a missing Workflow tool or lack of nested dispatch is not a reason to stall — use dual-mode fallback; but a missing tool never justifies pretending to run a fake swarm — never pretend multi-agent discussion or fabricate lower-level results.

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
- **Per-role cost reporting**: report run statistics as "model requests (incl. retries) · input token · output token (of which reasoning token) · cache-hit (cache read) token and its share · uncached input · total token · tool calls · failures/retries · wall-clock elapsed time and per-phase breakdown", broken down by role (mandatory fields and data-source procedure in §10; must be measured — use `N/A` only when genuinely unavailable, with a reason); cache-hit token and uncached input must be listed separately; when input/request counts are high, state the main source.
- **Soft tool-loop budget (convergence reminder, not a hard cap)**: task orders may give a suggested reference by complexity (about 20–30 calls for simple tasks; relax as needed for complex tasks) and a read-only scope; when hit, first judge whether evidence is sufficient — if yes, converge and report; if definitely not, state the gap and ask to expand the budget or split the order; **never drop necessary verification or review because of the budget**.
- **Local reads and summarized output**: locate first and read locally; keep key excerpts of command output (failure lines / pass verdict lines / SUMMARY); long logs are persisted and referenced by path; paragraphs and logs needed for failure localization or necessary evidence must be read in full — truncation applies only to irrelevant noise and full long logs; verification and management layers must not truncate evidence paragraphs.
- **Relay on demand when context grows**: when continuity requirements are low, spawn a new instance with artifacts + SUMMARY to relay; when it depends on a continuous reasoning chain/long-context consistency, keep the original session; before relaying, persist key conclusions and open items.
- **Lean, signal-bearing intermediate returns**: intermediate returns along the chain (worker → lead → director → executive) are unavoidable — so make each carry signal at near-zero cost: a `SUMMARY:` line + artifact path + at most one sentence of the most informative increment (a key finding / risk / deviation). Pure status returns must not expand into paragraphs; never write returns whose only content is progress narration; no extra tokens spent just to describe process. The executive absorbs useful signals into its next milestone report rather than forwarding them.

## 10. Usage and Elapsed-Time Statistics (mandatory; reporting to the user is a hard requirement)

After the work completes, both the executive's final report and the main conversation's user-facing closeout **must report token consumption and elapsed time for this run**; neither may omit them or hand-wave with "N/A". Data must be measured from real telemetry. Data-source priority:

1. **Host telemetry DB (preferred, read-only)**: ZCode local `~/.zcode/cli/db/db.sqlite` — open read-only via `sqlite3 "file:$HOME/.zcode/cli/db/db.sqlite?mode=ro"`; never write:
   - **Session tree**: start from this task's main session (`sess_*`) and walk `session.parent_id` recursively (nested subagent sessions are common: executive → director → lead → worker, so a single-level `parent_id = main` join misses grandchildren — use a recursive CTE) to collect all descendant sessions; subagent session IDs match `sess_subagent_agent_*`.
   - **`model_usage`** (one row per request attempt): aggregate over the descendant `session_id` set and `started_at` within the statistics window — row count = model requests (including retries); `count(distinct logical_request_id)` = logical requests; `sum(retry_count)`; `count(*) filter (where status='error')` = failed requests; rows still `status='running'` at query time are excluded or listed separately; tokens `sum(input_tokens)`, `sum(output_tokens)`, `sum(reasoning_tokens)`, `sum(cache_creation_input_tokens)`, `sum(cache_read_input_tokens)`, `sum(computed_total_tokens)`; map roles from `agent` (`zcode-swarm-executive` / `zcode-swarm-director` / `zcode-swarm-lead` and worker roles such as `zcode-coder`, `zcode-verifier`, `zcode-reviewer`, `zcode-analyst`, `zcode-researcher`). **Field semantics** (keep derived numbers consistent and state the formula): `input_tokens` includes cache reads; `cache-hit (cache read) share` = `cache_read_input_tokens / nullif(input_tokens, 0)`; `uncached input` = `input_tokens - cache_read_input_tokens - cache_creation_input_tokens`; `total token` = `computed_total_tokens` (= input + output); `reasoning_tokens` is a subset of output (do not double-count). **The main conversation's own requests must also be counted and listed separately** (`session_id` = main session, `agent='zcode-agent'`, `query_source='main_turn'`); report other `query_source` rows (e.g. `compact`, `session_title`, `workflow_child`) separately or exclude them explicitly and say so.
   - **`tool_usage`**: over the same session set, count tool calls by `session_id` (main conversation vs subagents separately), `sum(duration_ms)` = cumulative tool duration, and `count(*) filter (where status='error')` = failed tool calls.
   - **Window**: define it from task start to final-report write (`started_at`/`time_created` are epoch milliseconds); label start/end in `+08:00`; exclude out-of-window rows (e.g. earlier runs in a resumed session) and state the definition.
2. **Cross-check**: subagent metadata `~/.zcode/cli/agents/<main-session-id>/agent_*/metadata.json` (`totalTokens`/`usage`/`totalToolUseCount`/`totalDurationMs`); a resumed agent's file is overwritten by its last run and cannot simply be summed — **the DB aggregation is authoritative**.
3. If the host exposes no usage API and the telemetry above is genuinely unavailable, record each field as `N/A` with a reason; never fabricate or present an estimate as measured data.

**Mandatory fields (none may be omitted)**:
- **Successful agent count**: by role registration name + total; state scope (whether executive is included; list the main conversation separately; list failed/BLOCKED agents separately); count each completed instance once even if resumed; define success as returning a valid result, not merely a session existing in the DB.
- **Model requests**: including retries, plus logical requests and failed requests; input token, output token (of which reasoning token), cache-hit (cache read) token and its share of input, uncached input, total token.
- **Tool calls**: count (main conversation vs subagents separately), failed tool calls, and cumulative tool duration; optionally top tools by call count.
- **Wall-clock time**: start/end (`+08:00`) + total duration, plus a per-phase/per-wave elapsed-time table (artifact timestamps, session start/end, or commit times may be used — state the source).
- **Per-role table** (role / instances / requests / input / output / reasoning / cache read / cache share / uncached input / total token / tool calls).
- **Scope and notes**: statistics window, whether the main conversation is included, which `query_source` rows were included/excluded, post-closeout Q&A as a separate increment; if multiple providers/models were used, note or break down `provider_id`/`model_id`; when input is large, state the source (e.g. multi-turn tool loops resending context cause a high cache-hit share).

Main-conversation obligation: if the executive's final report misses any usage/elapsed-time field, the main conversation must not treat the work as delivered — request a supplement, or fill it from the telemetry DB read-only and state the source; **reporting usage and elapsed time to the user is a required part of closeout**. If the executive's report already carries complete statistics, do not recompute them; only add a short "Usage & elapsed time (main-conversation addendum)" block when the report is missing an item.

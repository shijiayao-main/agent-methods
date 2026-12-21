---
name: council
description: "Adversarial council analysis: fans a read-only analysis/review/verification question out to multiple agents for independent multi-perspective analysis, blind mutual critique, adversarial cross-checking, and a merged verdict. Invoke only via `/council`; the model must not call it automatically and may only recommend it. Recommend when the user explicitly asks for multi-agent discussion, multi-angle verification, council/adversarial analysis, or when an important conclusion needs cross-verification before delivery. Not for: purely creative tasks with no objective criteria (architecture design, drafting copy — handled directly by the main model) or engineering change pipelines (use `/expert-team`). (触发词：议会、议会对抗、多 agent 讨论、多角度核对、多视角质询、/council)"
---

# Adversarial Council Analysis (council)

This skill is the entry point for "council thinking": fan a question out to multiple mutually invisible agents — independent analysis → adversarial cross-checking of high-confidence claims → final arbitration and merge. **Read-only**: the council never modifies any file; its output is an analysis verdict.

**Language**: Respond in the language the user writes in; write reports, task orders, and artifacts in the same language unless the user specifies otherwise. Protocol field names and registered role/report identifiers stay as specified.

## 1. Trigger boundary and fit criteria

- **Explicit trigger only**: run only when the user runs `/council` or explicitly asks for "multi-agent discussion / council analysis / multi-angle verification"; the model must not call it automatically, only recommend it to the user.
- **Use only when all of the following hold** (align with the user when recommending):
  - The task is **judgment/discovery-oriented**: bug root-cause checks, important design reviews, cross-verifying conclusions before delivery, research questions, multi-angle review of design drafts.
  - The conclusion is worth spending multiple times the tokens to verify (high-risk conclusions; thinking it through once is cheaper than repeated rework).
- **Not for** (do not start the council; explain why to the user):
  - **Purely creative tasks** (**no objective criteria**: architecture design, drafting copy — writing code is not this category; code with compile/test criteria is expert-team's main scenario) — without objective criteria, voting trends toward mediocre consensus and the council is net-negative; hand them to the main model at xhigh effort.
  - **Engineering change pipelines** (multi-file changes, investigate → implement → verify → review delivery) — use `/expert-team`, the "deep and sequential" expert pipeline.
- **Division of labor with expert-team**: the council is "wide and parallel" (multi-perspective fan-out, mutually invisible, adversarial cross-checking); expert-team is "deep and sequential" (role-partitioned pipeline, five-element task orders, circuit-breaker governance). Never run both in parallel for the same stage; sequencing is valid (pin down the direction in the council first, then land the work with the expert team).

## 2. Before starting

1. **Confirm the Workflow tool is available**: this skill depends on the official Workflow tool (multi-agent parallel execution, schema-structured output, adversarial cross-checking, budget). In environments without it (e.g. headless `claude -p` chains), never simulate a council or pretend multi-agent discussion — tell the user "this entry requires Workflow tool support" and suggest `/expert-team` instead.
2. **Align scale and budget with the user**:
   - Perspective count by task scale: **small 3 / medium 5 / large 7**. Upper bound on total agents: **N+26** (N perspectives + at most 12 claims entering adversarial cross-checking × 2 lenses + 1 consensus attack + 1 arbiter); roughly 3N+2 when each perspective yields ~1 high-confidence claim — a heuristic estimate only.
   - **Proactively guide the user to set a budget**: suggest adding `+Nk` to the task instruction for a token hard cap for this run, with guidance based on measured magnitudes (**in practice 3–7 perspectives cost about 10–30 million tokens per run** — don't use +200k as an example). **If the user sets none, the budget is unlimited** — the council is an N-times token amplifier; always warn about this before starting. The `+Nk` hard cap is **only supported on the ad-hoc generation path; saved workflow engines have no budget API**.
3. **Nail down the question definition**: rewrite the user's question into a single **self-contained problem statement** distributable to every perspective (with necessary background, relevant file paths, and the mandatory read-only discipline). If the question is unclear, clarify with the user first; don't guess. The problem statement must additionally satisfy four **anti-bias clauses** (do not start if any is missing):
   - **Authority order**: state explicitly "the user's current live feedback (real-device feel / explicit dissatisfaction) > the user's recent explicit preferences > historical commits/docs as final word" — historical rulings are background evidence only; when they conflict with live feedback, live feedback wins. **Do not count "the process cost of overturning a historical decision" as a cost of a product option** (when the user is present and delegates the decision, reopening an old decision is a single sentence).
   - **Neutral options**: for multi-option questions, never tag any option with "proposed stance / recommended / rejected branch"; never pre-populate implementation details for only one option — either present all bare or give all equal detail; the option set must explicitly allow "a fifth option beyond those given".
   - **Embodied evidence**: for UI/interaction/experience disputes, put first-hand perceptual evidence (screenshots/screen recordings/reproduction steps) into BG and require perspectives to weigh benefit and cost "as a user sitting in front of the screen" — never conclude from numeric comparison alone; embodied feel is naturally discounted in pure text reasoning and must be compensated with first-hand perceptual evidence.
   - **Perspective mix**: cost/guardian/historical-consistency perspectives combined must not exceed half of the perspectives (prevent status-quo bias); include one **adversarial perspective** (see the VIEWS note in §4).

## 2.1 Read-only discipline (write into every agent's task prompt)

All agents in the council are strictly read-only: they may read repository files, search, consult docs, **but must never modify files or perform any write operation**. This discipline must be written verbatim into every perspective agent's task prompt.

## 3. Perspective seed library (pick then customize before generating the script)

Seeds are a **floor guarantee, not a template exempt from review**: pick fitting facets for the question type, then add/remove per question; **the adversarial perspective is always kept separately (see the VIEWS note in §4) and must not be replaced by seeds**. Each seed contains only "judgment criteria (how to judge) + evidence facet (where to look)" — no persona identity or conclusion leaning; seeds provide "where to look and how to judge" without pre-deciding "what to conclude", so they do not conflict with the four anti-bias clauses in §2.3.

- **Bug root-cause check**:
  - Evidence-chain completeness — is every causal link backed by direct evidence; flag any skipped link as suspect｜Evidence facet: logs, reproduction steps, timeline
  - Alternative root-cause construction — can an alternative hypothesis explain all symptoms equally well, and what test distinguishes them｜Evidence facet: counterexamples conflicting with the mainstream explanation
  - Trigger boundary — does the root cause explain both "when it happens" and "when it doesn't"｜Evidence facet: triggering/non-triggering condition combinations
- **Important design review**:
  - Benefit verification — is each claimed benefit testable, and what is it based on｜Evidence facet: observable behavior/data corresponding to benefit claims
  - Cost verification — are explicit and implicit costs fully listed (maintenance, migration, dependency lock-in); this facet counts toward the guardian/cost quota｜Evidence facet: call sites that must be changed together
  - Simpler alternative — is there an obviously simpler option achieving the same effect｜Evidence facet: components of the proposal that can be cut
- **Pre-delivery cross-verification of conclusions**:
  - Fact traceability — can each factual claim be traced directly to its source text/output｜Evidence facet: check each citation line by line
  - Validity boundary — in what scenarios the conclusion does not hold or is unverified｜Evidence facet: excluded scenarios and out-of-sample cases
  - Counterexample search — are there known counterexamples or recently overturned same-source conclusions｜Evidence facet: historical changes and latest feedback
- **Research questions**:
  - Information completeness — does every key unknown have an answer or an honest "unknown" label｜Evidence facet: check each item in the question breakdown
  - Source independence — do key conclusions rely on a single source｜Evidence facet: cross-reference surface
  - Timeliness — do the bases of the conclusion still reflect current state｜Evidence facet: last-modified time and version
- **Multi-angle design-draft review** (weakest criteria; highest customization weight):
  - Requirement coverage — does the draft address all explicit requirements and known constraints｜Evidence facet: check each item in the requirement list
  - Failure modes — draft behavior under extreme/abnormal input｜Evidence facet: boundary scenario enumeration
  - Evolvability — does the design leave room for later iteration｜Evidence facet: decision points locked in by the design

Usage rules:

- Seed facets count toward the "cost/guardian/historical-consistency ≤ N/2" quota (e.g. "cost verification" above); after picking, still self-check against each of the four anti-bias clauses in §2.3.
- Customization first: write question-specific criteria (domain rules, dimensions the user named) on the spot in the same "judgment criteria + evidence facet" format; don't force-fit seeds.
- Maintenance convention: the seed library is **design-draft quality** at first; quality is backfilled from real runs; **there is no backfill mechanism — purely manual** — the user excerpts recurring surviving/refuted facets when reading review after-action reports; the council keeps no retrospective ledger (light-governance design).

## 4. Workflow script template

**Boundary: saved workflow first** — before generating a script, prefer running the saved workflow `council-analysis` by name if available (a parameterized distillation of the four-phase skeleton): pass the §2 output (self-contained problem statement) and the §3 picked/customized perspectives (must include the adversarial perspective) as parameters; if unavailable, fall back to generating inline from the template below. The §2 question-definition and §3 seed-library processes are unchanged; their outputs are exactly this workflow's inputs. Note that the saved workflow has a fixed five-field result structure and no budget hard cap (engine difference) — customize the schema per question (see template key points below) or use the inline fallback when a +Nk hard cap is needed. **Fallback semantics**: no registered workflow by that name, or dialect incompatibility (`.dwf.ts` is the ZCode engine dialect — never pass it as `scriptPath` to Claude Code) → generate inline directly from the template; never report "workflow unavailable" and stall.

Generate a Workflow script with the structure below (inline `script`, do not write a file first). Placeholders: `<problem statement>` (the self-contained statement from step 2), `N` (perspective count), `LENSES` (adversarial cross-check lens table, default 2: fact check + value attack).

```javascript
export const meta = {
  name: 'council-analysis',
  description: 'Council analysis: N perspectives in parallel → adversarial cross-check of high-confidence claims → consensus attack → final arbitration',
  phases: [
    { title: 'Analysis', detail: 'N perspectives analyze independently, mutually invisible to prevent anchoring' },
    { title: 'Adversarial cross-check', detail: 'Each high-confidence claim is rebutted by two lenses: fact check and value attack' },
    { title: 'Consensus attack', detail: 'The majority verdict direction is attacked as a claim to falsify' },
    { title: 'Final arbitration', detail: 'Arbiter merges all material into a final verdict (including premortem)' },
  ],
}

const BG = `## Task background
<problem statement>

## Authority order (when conflicting with any historical decision)
User current live feedback > user recent explicit preferences > historical commits/docs as final word (the latter is background evidence only and never justifies rejecting live feedback)

## Discipline
- Read-only assessment: you may read any file, but never modify any file or perform any write operation
- You cannot see other perspectives' analysis; evaluate independently and do not speculate about what others will say
- Conclusion first, concrete evidence (cite specific files and behavior), mark uncertain items as unconfirmed with reasons
- Soft budget: converge and output after about 20-30 tool calls for reads; explicitly mark unread parts as unverified in risks (measurements show the analysis phase accounts for 98% of billed prompt tokens per run; long per-perspective tool loops are the main driver)
- Your final output is structured data (constrained by schema), not prose for humans`

const VIEW_SCHEMA = { /* customize per <question type>: verdict, reasoning, claims[] (each with claim/support/confidence), risks, recommendations */ }
const REBUTTAL_SCHEMA = { /* fixed: lens, refuted, rebuttal, revised_claim */ }
const ARBITER_SCHEMA = { /* fixed: final_verdict, final_reasoning, surviving_claims[], rejected_claims[], key_insights[], landing_recommendations[], premortem (under what conditions this verdict is wrong and where the earliest contradicting signal will appear) */ }

const VIEWS = [
  { name: '<perspective 1 name>', focus: '<perspective 1 task: one clear analysis facet>' },
  { name: '<perspective 2 name>', focus: '...' },
  // ... N total; structurally differentiated facets (different judgment criteria and evidence facets) to prevent pseudo-diversity;
  // cost/guardian/historical-consistency perspectives combined <= N/2 (prevent status-quo bias); must include an adversarial perspective:
  { name: 'Adversarial perspective', focus: 'First write down the intuitive default answer for this question, then assume it is wrong and construct the strongest counter-case and its trade-offs (feeds real ammunition to cross-checking and the consensus attack, not formal contrarianism)' },
]

phase('Analysis')
const views = (await parallel(VIEWS.map(v => () =>
  agent(`${BG}\n\n## Your dedicated task: ${v.name} perspective\n${v.focus}`, { label: `analysis:${v.name}`, phase: 'Analysis', schema: VIEW_SCHEMA })
))).filter(Boolean)

const claims = views.flatMap(v => (v.claims || []).filter(c => c.confidence === 'high').map(c => ({ ...c, from: v.perspective || v.name }))).slice(0, 12)

phase('Adversarial cross-check')
const LENSES = [
  { key: 'Fact check', ask: 'Do the technical facts of this claim hold? Read the files (use WebSearch for official docs if needed) to verify. If the claim contradicts the facts, refuted=true.' },
  { key: 'Value attack', ask: 'Assume it is technically valid, attack the value judgment: do the benefits justify the cost and complexity? Is there an obviously simpler alternative achieving the same effect? If so, refuted=true.' },
]
const judged = await pipeline(claims,
  (c) => parallel(LENSES.map(l => () =>
    agent(`${BG}\n\n## Adversarial cross-check (lens: ${l.key})\n${l.ask}\n\n## Claim to attack\n- Claim: ${c.claim}\n- Proposing perspective: ${c.from}\n- Supporting argument: ${c.support}\n\nTry your hardest to refute; be maximally adversarial. Only set refuted=false when you truly cannot refute it.`,
      { label: `rebut:${l.key}:${c.claim.slice(0, 18)}`, phase: 'Adversarial cross-check', schema: REBUTTAL_SCHEMA })
  )).then(vs => ({ c, vs: vs.filter(Boolean) })),
  (r) => ({ ...r.c, unverified: r.vs.length === 0, surviving: r.vs.length > 0 && r.vs.every(x => !x.refuted), fact_refuted: r.vs.filter(x => x.lens === 'Fact check' && x.refuted).length, value_refuted: r.vs.filter(x => x.lens === 'Value attack' && x.refuted).length, refuted_count: r.vs.filter(x => x.refuted).length, verdicts: r.vs })
)

phase('Consensus attack')
// Consensus != correct: treat the majority verdict direction as a claim to falsify; a dedicated agent builds the strongest counter-case for arbitration (adjust field names with the customized schema)
const majorityBrief = JSON.stringify(views.map(v => ({ view: v.perspective || v.name, verdict: v.verdict, reasoning: v.reasoning })))
const consensusAttack = await agent(`${BG}\n\n## Consensus attack\nBelow are all perspectives' verdict directions and reasoning. Assume the majority-leaning conclusion is wrong and construct the **strongest counter-case**: identify unverified assumptions the majority shares, underestimated first-hand/embodied evidence, and superior paths outside the given option set. Only concede the majority holds when it truly cannot be attacked.\n\n## Perspective verdict material\n${majorityBrief}`,
  { label: 'Consensus attack', phase: 'Consensus attack', schema: REBUTTAL_SCHEMA })

phase('Final arbitration')
const viewDigest = views.map(v => `[${v.perspective || v.name}] ${JSON.stringify(v)}`).join('\n\n')
const claimDigest = judged.map(j => `[Claim] ${j.claim} (${j.from}) → ${j.unverified ? 'unverified (all rebuttal agents died; counts as neither surviving nor refuted)' : j.surviving ? 'surviving' : 'refuted/shaken' + (j.fact_refuted > 0 ? ' [fact layer refuted]' : '') + (j.value_refuted > 0 && !j.unverified ? ' [value layer refuted: facts hold but not worth doing / simpler handling exists]' : '')}\n${(j.verdicts || []).map(v => `  - [${v.lens}] refuted=${v.refuted}: ${v.rebuttal}\n    revised claim: ${v.revised_claim}`).join('\n')}`).join('\n\n')
const arbiter = await agent(`${BG}\n\n## Final arbitration\nYou are the final arbiter of this council round. Below are the N perspectives' analyses, the adversarial cross-check material for each claim, and the consensus attack against the majority direction. Synthesize a verdict: which claims survive, which are refuted (absorbing the rebuttal reasons), your independent final conclusion, and prioritized landing recommendations.\n\nREQUIRED consistency discipline: high agreement across perspectives is not stronger evidence — first assume the consensus may be a framing artifact and test it with the consensus attack material before ruling. The final verdict must include a premortem: under what conditions this verdict is wrong and where the earliest contradicting signal will appear.\n\n## Perspective analysis material\n${viewDigest}\n\n## Claim cross-check material\n${claimDigest}\n\n## Consensus attack material\n${JSON.stringify(consensusAttack)}`, { label: 'Final arbitration: arbiter', schema: ARBITER_SCHEMA })

// run_health invariant: dead rebuttal agents must never masquerade as "adversarially verified conclusions"
const unverified_claims = judged.filter(j => (j.verdicts || []).length === 0)
const run_health = {
  status: unverified_claims.length > 0 ? 'unhealthy' : 'healthy',
  unverified_claims: unverified_claims.length,
  fact_refuted_claims: judged.filter(j => j.fact_refuted > 0).length,
  value_refuted_claims: judged.filter(j => j.value_refuted > 0 && !j.unverified).length,
}
if (run_health.status === 'unhealthy') log(`Warning run_health=unhealthy: ${unverified_claims.length} claims were not cross-checked because all rebuttal agents died; related conclusions carry no "adversarially verified" endorsement`)
return { run_health, views, judged, consensusAttack, arbiter }
```

Template key points (mandatory when generating the script):

- **Perspectives are mutually invisible**: each perspective agent receives only `BG + its own focus`, never other perspectives' conclusions.
- **Only high-confidence claims enter adversarial cross-checking**, capped with `slice(0, 12)`; when truncated, call `log()` to say so — never silently drop.
- **Use pipeline for adversarial cross-checking** (each claim's dual-lens check advances in parallel with other claims; no full barrier); zero-result protection: only `r.vs.length > 0` after `filter(Boolean)` can count as surviving, preventing "no rebuttal = surviving" when all rebuttal agents die.
- **run_health invariant (mandatory)**: render the digest in three states — all lenses dead renders "unverified (all rebuttal agents died)" rather than "refuted/shaken"; before returning, compute `run_health` (unverified_claims / fact_refuted / value_refuted counted separately — factually wrong ≠ not worth doing), and when any claim is unverified set `run_health=unhealthy` first in the returned object and announce with a prominent log. Silencing failures lets wrong conclusions carry a false "adversarially verified" endorsement (two all-dead runs on record: 11/11 agents errored yet still recorded completed).
- **Final arbitration is mandatory**: do not dump multiple perspective reports directly on the user; an arbiter agent merges them into one verdict.
- **Consensus attack is a required phase**: adversarial cross-checking attacks claims; the consensus attack attacks the majority verdict direction — the higher the agreement, the harder to attack (related to shared framing blind spots; agreement may mean the framing won, not the analysis).
- **Arbiter consistency discipline**: perspective agreement must not be recorded as stronger evidence; the arbiter must first test "the consensus may be wrong" with the consensus attack material and output a premortem (when the verdict is wrong, where the earliest contradicting signal is).
- Customize schema fields per question type (review type adds verdict tiers; research type adds evidence citations), but keep the skeleton of the three schemas.
- **Light identity rule**: a perspective task prompt may carry one occupational identity statement + that facet's professional judgment criteria; identity is a judgment framework, not a contract — it must not imply tool permissions (don't mimic agents frontmatter's tools contract; the engine grants tools), must not introduce expert-team output protocols such as SUMMARY/BLOCKED, and must not declare subordination to the expert-team system; the perspective mix clause applies equally (guardian/cost identities count toward ≤ N/2).
- **Naming guard**: perspective names must not collide with the expert roster (orchestrator/researcher/coder/reviewer/verifier/vision/analyst/architect/spec-reviewer/test-designer/tech-writer/security-reviewer) or imply the same role — preventing council perspectives from being mistaken for roles that can accept expert-team dispatches.
- If the user attached a `+Nk` directive, the budget is enforced automatically by the Workflow runtime; the script may use `budget.remaining()` to control depth (e.g. number of cross-check rounds); without it the budget is unlimited.

## 5. Output protocol (presenting to the user)

After the council finishes, present the following structure (synthesized from the arbiter result; **never paste multiple raw reports verbatim**):

1. **Conclusion**: the arbiter's final verdict (1–3 sentences).
2. **Review scorecard**: number of perspectives, number of claims entered cross-checking, number surviving / number refuted (one-line table). When perspective verdicts agree strongly, you must add a **framing-risk note** in parallel (what the adversarial perspective and consensus attack produced, and the failure conditions named by the premortem) — never present the agreement rate alone as a confidence signal.
3. **Surviving core conclusions**: what still stands after the adversarial round (numbered list).
4. **Refuted claims and reasons**: table (claim → refutation reason), showing the user "what the AIs argued about and who won".
5. **Next steps**: pick the 1–3 highest-priority landing recommendations from the arbiter.

Cost report: end with one line of actual consumption (agent count / tokens / duration / budget: set value or unset — tokens and duration come from the run-completion notification usage; the script's return object has no usage field, so never read usage from it).

## 6. Boundaries and self-check

- **The council writes no code and changes no file**: strictly read-only. When the user wants landing changes, switch to the main model directly or recommend `/expert-team`.
- **No silent auto-trigger**: this skill stays explicit-trigger only; when the model thinks a council is worthwhile it may only recommend ("this question is worth a multi-angle `/council` check, about N perspectives, agent upper bound N+26 — start it?") and wait for confirmation.
- **No simulation**: when the Workflow tool is unavailable, never "pretend multi-agent discussion" (one main model playing multiple roles and fabricating conclusions).
- **Failure tolerance**: a single agent error or timeout (gateway rate limit) is handled as a failure without affecting the overall verdict; when more than half of the perspective agents fail, stop and report completed partial results to the user. **Resume**: a named workflow or a run with a retained scriptPath resumes via engine resume (`scriptPath + resumeFromRunId`; with the same script and parameters the completed prefix hits cache and only the post-interruption point reruns — at 10 million+ tokens per round, rerunning everything is the costliest waste); an inline ad-hoc script with no journal can only rerun from scratch.
- **Agreement is not confidence**: when presenting "N perspectives agree", always include the framing risk and the consensus attack conclusion; a council whose question definition fails any of the four anti-bias clauses in §2.3 (authority order / neutral options / embodied evidence / perspective mix) must not start.

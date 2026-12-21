# Document Readability · Templates and Examples

Pick the skeleton that fits the document type; for diagrams, copy a structure and replace the labels.

## 1. Analysis / research report skeleton

```markdown
# <Topic>: <one-sentence conclusion>

> **Conclusion**: <what happened / what to do / what the verdict is (1–2 sentences)>
> **Key points**:
> - <Point 1, with a key number>
> - <Point 2, with a key number>
> - <Point 3, with a risk or limit>
> **Recommended action**: <next step; otherwise "No action needed">
> **Biggest risk/uncertainty**: <one sentence; otherwise "No significant risk">

## 1. <Section heading stating a conclusion>
<Section conclusion sentence (1–2 sentences)>

<Evidence and reasoning; tables for comparisons, diagrams for flows>

## 2. <Section heading stating a conclusion>
...

## Appendix A: <Evidence / data / logs>
<Full tables, raw logs, path references>
```

## 2. Design proposal skeleton

````markdown
# <Proposal>: <recommended approach in one sentence>

**Recommendation**: <Option X>. Why: <one sentence>. Cost: <one sentence>.

## 1. Problem and goals
- Goals: ...
- Non-goals: ...

## 2. Option comparison
| Dimension | Option A | Option B (recommended) |
|---|---|---|
| Core approach | ... | ... |
| Cost | ... | ... |
| Risk | ... | ... |

## 3. Recommended design
<One sentence describing the overall structure>

```mermaid
flowchart LR
  A[Entry] --> B[Validate]
  B --> C[Process]
  C --> D[Store]
```

## 4. Migration and risks
- Migration steps: ...
- Rollback: ...
- Remaining risks: ...

## 5. Details and appendices
- <Interfaces / fields / derivations>
````

## 3. Review report skeleton

```markdown
# Review of <subject>: <pass / pass with conditions / fail>

**Verdict**: <one sentence>; P0: <n>, P1: <n>, P2: <n>.

## Issues (by severity)
| Severity | Location | Issue | Impact | Advice |
|---|---|---|---|---|
| P0 | ... | ... | ... | ... |

## Checked and confirmed fine
- ...

## Appendix: evidence and inspection records
- <Command output, file paths, review scope>
```

## 4. Mermaid examples

Flowchart (main path + branch):

```mermaid
flowchart LR
  A[Input] --> B{Valid?}
  B -- Yes --> C[Execute]
  B -- No --> D[Return error]
  C --> E[Verify]
  E --> F[Deliver]
```

Sequence diagram (multi-role interaction):

```mermaid
sequenceDiagram
  participant U as User
  participant M as Main conversation
  participant E as executive
  U->>M: Submit request
  M->>E: Relay task order
  E-->>M: Milestone report
  M-->>U: Present as-is
```

State transitions:

```mermaid
stateDiagram-v2
  [*] --> Pending
  Pending --> InProgress: Assigned
  InProgress --> InReview: Output ready
  InReview --> Done: Passed
  InReview --> InProgress: Rework
```

Note: keep Mermaid node labels short — no long sentences, parentheses, or complex symbols; split diagrams that exceed 9 nodes or put detail in an appendix.

## 5. ASCII diagram templates (terminal / plain text)

Flow:

```text
Request ─▶ Triage ─▶ Execute ─▶ Review ─▶ Deliver
            ▲                    │
            └────── Rework ◀─────┘
```

Layered architecture:

```text
┌──────────────┐
│ Entry / UI   │
├──────────────┤
│ Orchestration│
├──────────────┤
│ Workers      │
├──────────────┤
│ Data / Logs  │
└──────────────┘
```

Before/after comparison:

```text
Before: Request ─▶ Sync serial ─▶ DB                 (P99 4.2s)
After:  Request ─▶ Cache ─┬─▶ Hit ─▶ Return          (P99 0.3s)
                          └─▶ Miss ─▶ DB
```

Timeline:

```text
10:00 Trigger ── 10:03 Alert ── 10:12 Localize ── 10:25 Roll back ── 10:40 Recover
```

## 6. Before/after rewrite example

**Before (information wall; conclusion only at the end):**

```text
We conducted a thorough investigation of the system. We first checked the logs, which contained some anomalies, and then looked at monitoring data, which showed elevated latency. Next we checked caching, the database, the network, and other components, and tabulated the metrics. Cache hit rate dropped from 99% to 62% during the incident, and database connections hit their limit. After further analysis, the issue was related to cache warming after an instance restart. Based on the above, we recommend adding cache warm-up protection and related monitoring. The whole process lasted about 40 minutes.
```

**After (conclusion first + layered):**

```markdown
**Conclusion**: A cache instance restarted without warming up, triggering cache breakdown and elevated latency for about 40 minutes; add warm-up protection and a cache hit-rate alert.

- Incident window: 10:00–10:40
- Key evidence: cache hit rate 99% → 62%, database connections at limit
- Next step: ship warm-up protection + low hit-rate alert

### Findings
1. Direct cause: after restart, cold-start cache let a flood of requests through to the database.
2. Amplifier: the database connection pool saturated, slowing recovery.
3. Recommendation: warm the cache before serving traffic; alert when hit rate drops below threshold.

### Appendix: raw evidence
- <Monitoring link / log path / metric table>
```

Rewrite notes: every fact and number from the source is preserved; conclusion and recommendation move to the first screen; the step-by-step investigation collapses into evidence bullets pointing to the appendix.

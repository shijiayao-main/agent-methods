# Agent Activity Visualization Contract

This reference is mandatory for every final `swarm` and `xqc-swarm` report.
The final report must make the run inspectable as a working system, not only as
aggregate token tables.

This contract fixes **meaning and auditability**, not visual composition.
Future models may choose a vertical/horizontal tree, radial layout, layered
DAG, swimlane, flow view, or another representation when it communicates the
required relationships more clearly. Do not freeze one drawing style merely
because the reference generator used it.

## Required Views

### 1. Logical management graph (primary)

The primary graph shows **logical appointments** and management/reporting
ownership:

- one node per persistent instance handle;
- registered role, lifecycle status, assigned work, span, and the current
  transport-session reference;
- a solid reporting edge from the manager that authored the appointment or
  order to the subordinate that must report back;
- off-chain services excluded from the primary management tree. Render
  `user-writer#N`, `arbiter`, and other one-shot services in a separate
  presentation/service lane or table, labeled `off-chain` and owned by the
  summoning role. Service edges may appear only in that separate lane. They are
  never solid reporting edges, management nodes, direct reports, or span.
- make logical depth and `reporting_parent` relationships perceptible in the
  chosen visual encoding. Distinct management depths must not collapse into
  indistinguishable peers. The renderer may achieve this with position, axes,
  grouping, containment, lanes, connectors, typography, or another legible
  channel; no fixed geometry is mandated. The data table remains an accessible
  fallback and must not be the only management visualization.

The ledger is authoritative for logical edges. Never infer a manager from role
names, timing, or filenames. If the ledger does not contain reporting edges,
the final report must show `logical_topology_status: incomplete` and disclose
the missing ownership instead of presenting a transport star as the design.

### 2. Transport-session graph (diagnostic)

Render host transport sessions as a **separate relational view**, not merely a
text edge list or session table. The renderer may use a tree, radial layout,
flow, swimlane, or another relationship view; use `data-transport-node` and
`data-transport-edge` markers so machine validation remains possible without
dictating the drawing surface. Keep the table as an accessible fallback below
the visual. The view shows:

- `transport_parent` from the measured host session tree;
- child-manager dispatch attempts, failures, successes, and follow-up calls;
- main-conversation relay activity;
- duplicate returned handles and missing transport sessions.

A host launch primitive creates a transport session. It does not by itself
create a new logical agent. A star from the main conversation is evidence that the host
capability gate failed: managers lacked callable dispatch tools and should have
returned `BLOCKED (category: manager_dispatch_unavailable)` before production.
It is never a valid flattened substitute for the management design.

For report clarity, the primary topology must show only management
appointments. A service lane is not a management level and must not be drawn as
an executive child in the same tree. The final launch-order table may include
service transport sessions only in a separately labeled section and must not
add them to the logical appointment count.

### 3. Session launch order and parallel timeline

Rows are transport sessions, ordered by measured launch time. Each row shows:

- sequence number;
- logical handle and return handle when they differ;
- role, assigned work, launch/completion time, active interval, and lifecycle
  status;
- `spawn_reason`: initial appointment, transport continuation, replacement, or
  genuinely new capacity;
- whether the row reused an existing logical appointment.

Group or annotate repeated rows for the same logical handle. Reusing one
appointment through the host's same-session follow-up must not create another logical-agent row
or increment the agent count. Show both unique logical appointments and
transport sessions. Maximum observed concurrency comes from session intervals only when every
selected session has an explicit in-window `task_complete` endpoint. Missing
endpoints remain `N/A`/unknown and make numeric peak concurrency unavailable;
never substitute the last record, ledger completion, or statistics-window end.

### 4. Human-readable fallback

The HTML must remain complete with JavaScript disabled. Include a legend and a
text/table representation of node and launch data. The `.md` mirror must retain
the same counts, identities, order, time window, and relationships.

## Data Model

The JSON block below is **legacy diagnostic-only v1**. It is retained only to
show how transport observations may be inspected before ledger ownership is
available. It is not a valid `final` report payload and must not be embedded
as final report-data. The schema-valid v2 minimal final example follows it.

```json
{
  "report_kind": "final",
  "agent_graph": {
    "source": "host_session_log",
    "logical_topology_status": "complete",
    "window": {
      "started_at": "2026-01-01T00:00:00+00:00",
      "ended_at": "2026-01-01T01:00:00+00:00"
    },
    "nodes": [
      {
        "instance": "coder-wukong",
        "role": "coder",
        "status": "success",
        "launched_at": "2026-01-01T00:00:00+00:00",
        "completed_at": "2026-01-01T01:00:00+00:00",
        "sequence": 0,
        "assigned_work": "implement-ui",
        "current_transport_session": "s-a1",
        "transport_session_refs": ["s-a1"]
      }
    ],
    "edges": [
      {
        "from": "swarm-lead-atlas",
        "to": "coder-wukong",
        "kind": "reporting"
      }
    ],
    "transport_sessions": [
      {
        "session_ref": "s-a1",
        "instance": "coder-wukong",
        "transport_parent_session_ref": "root",
        "spawn_reason": "initial_appointment",
        "launched_at": "2026-01-01T00:00:00+00:00",
        "completed_at": "2026-01-01T01:00:00+00:00"
      }
    ]
  },
  "agent_launch_order": [
    {
      "sequence": 1,
      "session_ref": "s-a1",
      "instance": "coder-wukong",
      "role": "coder",
      "status": "success",
      "launched_at": "2026-01-01T00:00:05+00:00",
      "completed_at": "2026-01-01T00:03:00+00:00",
      "assigned_work": "implement-ui",
      "spawn_reason": "initial_appointment",
      "reused_logical_appointment": false
    }
  ]
}
```

`edges` describes the logical reporting graph. Host transport sessions are a
separate measured list. Reporting edges come from the dispatch ledger and must
not be fabricated when absent.

### Valid v2 minimal final example

This compact example has two direction leads, one off-chain service and no
nonzero usage. Every management appointment has one explicitly mapped
management-owned transport session. It satisfies the final schema and
semantic validator.

```json
{
  "run_id": "example-final-v2",
  "report_kind": "final",
  "conclusions": ["Two directions have separate leads."],
  "deliverables": ["report"],
  "metrics": {},
  "validated_output": true,
  "validation_issues": [],
  "diagnostic_non_final": false,
  "agent_graph": {
    "source": "ledger_projection",
    "logical_topology_status": "complete",
    "window": {
      "started_at": "2026-01-01T00:00:00+00:00",
      "ended_at": "2026-01-01T00:05:00+00:00"
    },
    "handle_policy": {
      "input_language": "en",
      "nickname_script": "latin",
      "exempt_roles": ["user-writer", "arbiter"]
    },
    "nodes": [
      {
        "instance": "swarm-executive-Atlas",
        "role": "swarm-executive",
        "reporting_parent": null,
        "assigned_work": "closed-loop management",
        "execution_state": "success",
        "review_state": "passed",
        "product_test_state": "not_applicable",
        "launched_at": "2026-01-01T00:00:00+00:00",
        "transport_session_refs": ["s-exec"]
      },
      {
        "instance": "swarm-director-Beacon",
        "role": "swarm-director",
        "reporting_parent": "swarm-executive-Atlas",
        "assigned_work": "domain coordination",
        "direction_ids": ["signal", "storage"],
        "execution_state": "success",
        "review_state": "passed",
        "product_test_state": "not_applicable",
        "launched_at": "2026-01-01T00:01:00+00:00",
        "transport_session_refs": ["s-dir"]
      },
      {
        "instance": "swarm-lead-Photon",
        "role": "swarm-lead",
        "reporting_parent": "swarm-director-Beacon",
        "assigned_work": "signal direction",
        "direction_ids": ["signal"],
        "execution_state": "success",
        "review_state": "passed",
        "product_test_state": "passed",
        "launched_at": "2026-01-01T00:02:00+00:00",
        "transport_session_refs": ["s-lead-photon"]
      },
      {
        "instance": "swarm-lead-Tensor",
        "role": "swarm-lead",
        "reporting_parent": "swarm-director-Beacon",
        "assigned_work": "storage direction",
        "direction_ids": ["storage"],
        "execution_state": "success",
        "review_state": "passed",
        "product_test_state": "passed",
        "launched_at": "2026-01-01T00:03:00+00:00",
        "transport_session_refs": ["s-lead-tensor"]
      }
    ],
    "edges": [
      {"from": "swarm-executive-Atlas", "to": "swarm-director-Beacon", "kind": "reporting"},
      {"from": "swarm-director-Beacon", "to": "swarm-lead-Photon", "kind": "reporting"},
      {"from": "swarm-director-Beacon", "to": "swarm-lead-Tensor", "kind": "reporting"}
    ],
    "transport_sessions": [
      {"session_ref": "s-exec", "owner_kind": "management", "instance": "swarm-executive-Atlas", "role": "swarm-executive", "transport_parent_session_ref": null, "spawn_reason": "initial_appointment", "reused_logical_appointment": false, "launched_at": "2026-01-01T00:00:00+00:00", "completed_at": "2026-01-01T00:01:00+00:00", "completion_evidence": "task_complete", "execution_state": "success"},
      {"session_ref": "s-dir", "owner_kind": "management", "instance": "swarm-director-Beacon", "role": "swarm-director", "transport_parent_session_ref": "s-exec", "spawn_reason": "initial_appointment", "reused_logical_appointment": false, "launched_at": "2026-01-01T00:01:00+00:00", "completed_at": "2026-01-01T00:02:00+00:00", "completion_evidence": "task_complete", "execution_state": "success"},
      {"session_ref": "s-lead-photon", "owner_kind": "management", "instance": "swarm-lead-Photon", "role": "swarm-lead", "transport_parent_session_ref": "s-dir", "spawn_reason": "initial_appointment", "reused_logical_appointment": false, "launched_at": "2026-01-01T00:02:00+00:00", "completed_at": "2026-01-01T00:03:00+00:00", "completion_evidence": "task_complete", "execution_state": "success"},
      {"session_ref": "s-lead-tensor", "owner_kind": "management", "instance": "swarm-lead-Tensor", "role": "swarm-lead", "transport_parent_session_ref": "s-dir", "spawn_reason": "initial_appointment", "reused_logical_appointment": false, "launched_at": "2026-01-01T00:03:00+00:00", "completed_at": "2026-01-01T00:04:00+00:00", "completion_evidence": "task_complete", "execution_state": "success"},
      {"session_ref": "s-writer1", "owner_kind": "off_chain", "service_id": "user-writer#1", "role": "user-writer", "transport_parent_session_ref": "s-exec", "spawn_reason": "not_applicable", "reused_logical_appointment": false, "launched_at": "2026-01-01T00:04:00+00:00", "completed_at": "2026-01-01T00:04:30+00:00", "completion_evidence": "task_complete", "execution_state": "success"}
    ],
    "transport_parentage": [
      {"from_session_ref": "s-exec", "to_session_ref": "s-dir", "kind": "transport"},
      {"from_session_ref": "s-dir", "to_session_ref": "s-lead-photon", "kind": "transport"},
      {"from_session_ref": "s-dir", "to_session_ref": "s-lead-tensor", "kind": "transport"},
      {"from_session_ref": "s-exec", "to_session_ref": "s-writer1", "kind": "transport"}
    ]
  },
  "service_lane": [
    {
      "service_id": "user-writer#1",
      "service_role": "user-writer",
      "summoned_by": "swarm-executive-Atlas",
      "session_ref": "s-writer1",
      "assigned_work": "final report wording",
      "execution_state": "success",
      "launched_at": "2026-01-01T00:04:00+00:00",
      "completed_at": "2026-01-01T00:04:30+00:00",
      "completion_evidence": "task_complete"
    }
  ],
  "agent_launch_order": [
    {"sequence": 1, "session_ref": "s-exec", "owner_kind": "management", "instance": "swarm-executive-Atlas", "role": "swarm-executive", "execution_state": "success", "launched_at": "2026-01-01T00:00:00+00:00", "completed_at": "2026-01-01T00:01:00+00:00", "completion_evidence": "task_complete", "spawn_reason": "initial_appointment", "reused_logical_appointment": false},
    {"sequence": 2, "session_ref": "s-dir", "owner_kind": "management", "instance": "swarm-director-Beacon", "role": "swarm-director", "execution_state": "success", "launched_at": "2026-01-01T00:01:00+00:00", "completed_at": "2026-01-01T00:02:00+00:00", "completion_evidence": "task_complete", "spawn_reason": "initial_appointment", "reused_logical_appointment": false},
    {"sequence": 3, "session_ref": "s-lead-photon", "owner_kind": "management", "instance": "swarm-lead-Photon", "role": "swarm-lead", "execution_state": "success", "launched_at": "2026-01-01T00:02:00+00:00", "completed_at": "2026-01-01T00:03:00+00:00", "completion_evidence": "task_complete", "spawn_reason": "initial_appointment", "reused_logical_appointment": false},
    {"sequence": 4, "session_ref": "s-lead-tensor", "owner_kind": "management", "instance": "swarm-lead-Tensor", "role": "swarm-lead", "execution_state": "success", "launched_at": "2026-01-01T00:03:00+00:00", "completed_at": "2026-01-01T00:04:00+00:00", "completion_evidence": "task_complete", "spawn_reason": "initial_appointment", "reused_logical_appointment": false},
    {"sequence": 5, "session_ref": "s-writer1", "owner_kind": "off_chain", "service_id": "user-writer#1", "role": "user-writer", "execution_state": "success", "launched_at": "2026-01-01T00:04:00+00:00", "completed_at": "2026-01-01T00:04:30+00:00", "completion_evidence": "task_complete", "spawn_reason": "not_applicable", "reused_logical_appointment": false}
  ],
  "telemetry": {
    "availability": "measured",
    "reason": "input_tokens is zero; cache shares are N/A",
    "missing_fields": [],
    "source_limitations": [],
    "source_audit": {
      "token_records_encountered": 0, "missing_token_response_id_records": 0,
      "distinct_token_response_ids": 0, "token_response_ids_attributed": 0,
      "unresolved_token_response_ids": 0, "token_records_attributed": 0,
      "unresolved_token_records": 0, "duplicate_token_records": 0,
      "tool_call_records_encountered": 0, "distinct_tool_call_ids": 0,
      "tool_calls_attributed": 0, "unresolved_tool_call_ids": 0,
      "missing_tool_call_id_records": 0, "unresolved_tool_call_records": 0,
      "duplicate_tool_call_records": 0, "completion_unknown_sessions": 0,
      "peak_concurrency_availability": "measured"
    },
    "window": {"started_at": "2026-01-01T00:00:00+00:00", "ended_at": "2026-01-01T00:05:00+00:00", "timezone": "UTC"},
    "totals": {
      "model_requests": 0, "logical_requests": 0, "failed_requests": 0,
      "input_tokens": 0, "output_tokens": 0, "reasoning_tokens": 0,
      "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0,
      "uncached_input_tokens": 0, "computed_total_tokens": 0,
      "cache_share": null, "tool_calls": 0, "failed_tool_calls": 0,
      "tool_duration_ms": 0, "elapsed_seconds": 300
    },
    "per_role": [
      {"role": "swarm-executive", "instances": 1, "model_requests": 0, "input_tokens": 0, "output_tokens": 0, "reasoning_tokens": 0, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0, "uncached_input_tokens": 0, "computed_total_tokens": 0, "tool_calls": 0},
      {"role": "swarm-director", "instances": 1, "model_requests": 0, "input_tokens": 0, "output_tokens": 0, "reasoning_tokens": 0, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0, "uncached_input_tokens": 0, "computed_total_tokens": 0, "tool_calls": 0},
      {"role": "swarm-lead", "instances": 2, "model_requests": 0, "input_tokens": 0, "output_tokens": 0, "reasoning_tokens": 0, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0, "uncached_input_tokens": 0, "computed_total_tokens": 0, "tool_calls": 0},
      {"role": "user-writer", "instances": 1, "model_requests": 0, "input_tokens": 0, "output_tokens": 0, "reasoning_tokens": 0, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0, "uncached_input_tokens": 0, "computed_total_tokens": 0, "tool_calls": 0}
    ],
    "per_instance": [
      {"instance": "swarm-executive-Atlas", "assigned_work": "closed-loop management", "status": "success", "requests": 0, "tokens": 0, "tool_calls": 0},
      {"instance": "swarm-director-Beacon", "assigned_work": "domain coordination", "status": "success", "requests": 0, "tokens": 0, "tool_calls": 0},
      {"instance": "swarm-lead-Photon", "assigned_work": "signal direction", "status": "success", "requests": 0, "tokens": 0, "tool_calls": 0},
      {"instance": "swarm-lead-Tensor", "assigned_work": "storage direction", "status": "success", "requests": 0, "tokens": 0, "tool_calls": 0},
      {"instance": "user-writer#1", "assigned_work": "final report wording", "status": "success", "requests": 0, "tokens": 0, "tool_calls": 0}
    ],
    "management_share": {
      "token_numerator": 0, "token_denominator": 0, "token_share": null,
      "request_numerator": 0, "request_denominator": 0, "request_share": null,
      "reason": "management share denominator is zero"
    }
  }
}
```

## Canonical typed contract v2

When a report publishes final facts, the following additive vocabulary is
binding and is validated by `skills/swarm/tools/report_validate.py`. Final
facts require `validated_output=true`, `validation_issues=[]` and
`diagnostic_non_final=false`; diagnostic output sets the inverse pair and can
never be accepted as final.

- `agent_graph` is management-only. `nodes[]` contains one row per unique
  logical management appointment and never contains `main`, `user-writer`,
  `arbiter` or a raw transport session. `edges[]` has `kind="reporting"` only.
- Each management node records three independent axes:
  `execution_state=success|failed|blocked|aborted|incomplete`,
  `review_state=not_applicable|not_run|pending|conditions_open|passed|rework`
  and `product_test_state=not_applicable|not_run|passed|red`. An open review
  condition or red product test never rewrites the execution result.
- Every `swarm-lead` node has exactly one `direction_ids[]` value. A
  coordinating `swarm-director` has at least two distinct child-lead direction
  ids; two leads cannot own one direction id.
- `agent_graph.handle_policy` records `input_language`, `nickname_script` and
  `exempt_roles`. In a Chinese request, every management nickname must be Han
  characters with no Latin letters (`swarm-lead-令狐冲` passes,
  `swarm-lead-linghuchong` fails). `user-writer#N` and `arbiter#N` are off-chain
  service identities and are exempt.
- `service_lane[]` holds `user-writer#N` and `arbiter#N` with
  `summoned_by`, `session_ref`, work and execution state. Services never
  contribute to logical-appointment, direct-report or span counts.
- `agent_graph.transport_sessions[]` and `agent_launch_order[]` are measured
  host sessions. A follow-up row reuses a logical handle and never increments
  the logical-agent count. `transport_parentage[]` is diagnostic and may not
  substitute for reporting ownership. A non-null transport/service
  `completed_at` requires `completion_evidence=task_complete`; null completion
  is `completion_evidence=unknown` and renders `N/A`. Ledger execution state is
  retained separately as `ledger_execution_state`.

Telemetry uses `availability=measured|partial|unavailable`, `totals`,
`per_role`, `per_instance`, `management_share`, `missing_fields` and
`source_limitations`, `source_audit`, and the caller-declared inclusive
statistics window. `source_audit` distinguishes raw token records from distinct
response ids (`missing_token_response_id_records`,
`distinct_token_response_ids`, `token_response_ids_attributed`,
`unresolved_token_response_ids`, `token_records_attributed`,
`unresolved_token_records`, `duplicate_token_records`) and tool records from
call ids (`distinct_tool_call_ids`, `tool_calls_attributed`,
`unresolved_tool_call_ids`, `missing_tool_call_id_records`,
`unresolved_tool_call_records`, `duplicate_tool_call_records`). Validator
equations require attributed plus unresolved response/call ids to equal the
distinct ids and attributed plus unresolved raw token records to equal raw
encounters. Its exact telemetry formulas are:

- `cache_share = cache_read_input_tokens / nullif(input_tokens, 0)`
- `uncached_input = input_tokens - cache_read_input_tokens - cache_creation_input_tokens`
- `total_tokens = computed_total_tokens = input_tokens + output_tokens`
- `management_share = (executive + director) / total`

`reasoning_tokens` is a subset of output and is not added again. A zero
denominator requires a null share and a reason. `measured` cannot contain null
mandatory totals; `partial` names each null path in `missing_fields` and states
why; `unavailable` uses null aggregates with a reason. A measured final may not
silently turn missing telemetry into zero. Unresolved token/tool records,
conflicting response or call identities, or missing completion endpoints make
affected totals, shares, dependent rows and numeric peak null/`N/A`; a smaller
subtotal is never relabelled as measured.

The final HTML uses `data-agent-node`/`data-agent-edge` only in
`#agent-topology`, `data-agent-service` in `#agent-service-lane`,
`data-agent-transport-session`, `data-transport-node`, and
`data-transport-edge` in `#agent-transport-diagnostic`, and
`data-agent-launch` in `#agent-launch-order`. These markers support audit and
do not prescribe SVG, geometry, or styling. No-JavaScript tables remain
authoritative fallbacks.
The exact report facts JSON is embedded once in HTML under
`<script id="swarm-report-facts">` and once in Markdown between
`SWARM_REPORT_FACTS_JSON_BEGIN/END`; validator equality is required.

## Data Sources

### ZCode SQLite

Use the recursive session tree and timestamps described in `SKILL.md` §10. Join
the ledger's instance registry for logical reporting ownership and the
telemetry tables for lifecycle facts. Keep transport edges and reporting edges
distinct.

### Ledger

The dispatch ledger must preserve, for every instance, the fields needed by the
visualization: instance, role, parent, transport parent, wave, launched time,
completed time, status, assigned work, and span. Missing fields stay `N/A`.

## Host Adapter

Use a host-specific read-only adapter to normalize measured telemetry into the
typed activity payload. The adapter must read only orchestration metadata,
preserve the measurement window, keep logical reporting ownership separate from
transport parentage, and never copy prompts, messages, command output,
credentials, or tool payloads into report data. Unmapped or conflicting
sessions make the topology incomplete and block final validation; roles and
timing are never used to infer ownership.

Use the normalized activity slots to fill `{{AGENT_TOPOLOGY}}`,
`{{AGENT_SERVICE_LANE}}`, `{{AGENT_TRANSPORT_DIAGNOSTIC}}`, and
`{{AGENT_LAUNCH_ORDER}}` in the report template. Validate the generated report
before signing it.

The real-output replay obligation must consume an externally owned,
privacy-safe corpus projection. Producer-created synthetic fixtures prove
validator behavior only and cannot satisfy that obligation.

## Report Validation

A final report is incomplete when any of these are absent:

- section `#agent-topology`;
- section `#agent-launch-order`;
- at least one `data-agent-node`, `data-agent-edge`, and
  `data-agent-launch` marker;
- a separate relational transport view with `data-transport-node` and
  `data-transport-edge` markers when transport sessions exist;
- node and launch counts consistent with the brief's structured data;
- launch rows in nondecreasing timestamp order.

When a renderer exposes `data-depth`, collapsing a multi-depth management graph
to one depth is a semantic failure. Renderers without that attribute remain
valid when another visual or structural channel communicates depth and
parentage. Prefer an actual rendered inspection for visual defects that marker
checks cannot infer; the validator guards semantics, not taste.

Use `tools/report_validate.py`, `tools/selftest.py`, and the swarm governance
checks after updating the template or generator.

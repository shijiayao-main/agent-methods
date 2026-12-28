# Agent Activity Visualization Contract

This reference is mandatory for every final `swarm` and `xqc-swarm` report.
The final report must make the run inspectable as a working system, not only as
aggregate token tables.

## Required Views

### 1. Logical management graph (primary)

The primary graph shows **logical appointments** and management/reporting
ownership:

- one node per persistent instance handle;
- registered role, lifecycle status, assigned work, span, current
  transport-session reference, and spawn reason;
- a solid reporting edge from the manager that authored the appointment or
  order to the subordinate that must report back;
- off-chain services marked separately rather than invented into a management
  tree.

The ledger is authoritative for logical edges. Never infer a manager from role
names, timing, or filenames. If the ledger does not contain reporting edges,
the final report must show `logical_topology_status: incomplete` and disclose
the missing ownership instead of presenting a transport star as the design.

### 2. Transport-session graph (diagnostic)

Show host transport sessions in a separate view or with dashed edges:

- `transport_parent` from the measured host session tree;
- child-manager dispatch attempts, failures, successes, and follow-up calls;
- main-conversation relay activity;
- duplicate returned handles and missing transport sessions.

A host launch primitive creates a transport session. It does not by itself
create a new logical agent. A star from the main conversation is evidence that
the host capability gate failed: managers lacked callable dispatch tools and
should have returned `BLOCKED (category: manager_dispatch_unavailable)` before
production. It is never a valid flattened substitute for the management
design.

### 3. Session launch order and parallel timeline

Rows are transport sessions, ordered by measured launch time. Each row shows:

- sequence number;
- logical handle and return handle when they differ;
- role, assigned work, launch/completion time, active interval, and lifecycle
  status;
- `spawn_reason`: initial appointment, transport continuation, rotation, or
  genuinely new capacity;
- whether the row reused an existing logical appointment.

Group or annotate repeated rows for the same logical handle. Reusing one
appointment through a same-session follow-up must not create another
logical-agent row or increment the agent count. Show both unique logical
appointments and transport sessions. Maximum observed concurrency comes from
session intervals.

### 4. Human-readable fallback

The HTML must remain complete with JavaScript disabled. Include a legend and a
text/table representation of node and launch data. The `.md` mirror must retain
the same counts, identities, order, time window, and relationships.

## Data Model

Use this structured shape in the factual report brief and, when report
validation is enabled, in `report-data.json`:

```json
{
  "report_kind": "final",
  "agent_graph": {
    "source": "ledger_and_host_telemetry",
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
        "reporting_parent": "swarm-lead-atlas",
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
        "transport_parent_session_ref": "s-root",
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

## Data Sources

### Ledger

The dispatch ledger is authoritative for logical appointments and reporting
ownership. Preserve, for every instance, the logical handle, registered role,
reporting parent, transport parent, spawn reason, current and historical
session references, wave, launch/completion time, status, assigned work, and
span. Missing fields stay `N/A`.

### Host telemetry

Derive transport parentage and timestamps from the host's measured session
tree. For ZCode, use the recursive session tree and timestamps described in
`SKILL.md` §10. For another host, use an equivalent read-only session or
telemetry source. Do not infer measured facts from prompts, filenames, or role
names.

All visualization data is orchestration metadata. Never copy prompts, message
bodies, command output, credentials, or tool payloads into report data.

## Report Validation

A final report is incomplete when any of these are absent:

- section `#agent-topology`;
- section `#agent-launch-order`;
- at least one `data-agent-node`, `data-agent-edge`, and
  `data-agent-launch` marker;
- node and launch counts consistent with the brief's structured data;
- launch rows in nondecreasing timestamp order.

Use `skills/swarm/tools/report_validate.py` after updating the template or
report data.

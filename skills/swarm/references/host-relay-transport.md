# Host Transport Relay (single-level hosts)

Use this adapter only when `/swarm` runs on a host whose child subagent
sessions cannot receive spawn/follow-up/message tools while the root
conversation can (observed on ZCode: child tool schemas expose file tools and
`RespondToCoordinator` only; `Agent`/`SendMessage` remain root-only). The host
capability manifest marks such hosts `child_manager_dispatch: unsupported`.

Management ownership does not change. `swarm-executive`, `swarm-director`, and
`swarm-lead` still own chartering, topology, task orders, worker selection,
acceptance, rework, and reports. The root conversation is a **mechanical carrier**
only: it executes the owning manager's persisted relay directive and
returns the subordinate's report path + `SUMMARY:` line verbatim. It never
designs, chooses topology or roles, edits orders or reports, accepts or rejects
deliverables, or makes technical rulings.

## Activation

- The root conversation sets `transport_mode: host_relay` in the initial
  dispatch to `swarm-executive` only after reading the host capability manifest
  and confirming the host is single-level.
- The executive records `transport_mode: host_relay` in `.swarm/charter.md` and
  `.swarm/state.md`, and every task order sent to a manager or worker says
  `transport_mode: host_relay` in its header.
- If `transport_mode: host_relay` is absent, normal manager-owned dispatch
  applies; missing callable manager dispatch still returns
  `BLOCKED (category: manager_dispatch_unavailable)`.

## Directive protocol

A manager that needs a direct subordinate writes the task order to an artifact
path first, then ends its turn with one or more directive lines on their own
lines:

```text
RELAY_DISPATCH <registered-role> <instance-handle> <order-path>
RELAY_FOLLOWUP <instance-handle> <order-path>
RELAY_DONE
```

- `RELAY_DISPATCH`: create one transport session for a new logical appointment.
  `<registered-role>` must be one of the registered role names in the manifest
  (for example `swarm-lead`, `swarm-director`, `researcher`, `coder`,
  `reviewer`, `verifier`, `user-writer`). `<order-path>` must exist.
- `RELAY_FOLLOWUP`: send the next order/rework/follow-up to the existing
  logical appointment's current host agent id (same handle, no new spawn).
- Multiple directives in one turn are dispatched in parallel. If a later
  order depends on an earlier result, the manager waits for the result before
  issuing the next directive.
- `RELAY_DONE`: the manager returned a signed milestone/final report or a
  `BLOCKED` result; the root conversation handles it under `SKILL.md` §4.
- A single instance's directive never addresses another manager's subordinate:
  the root conversation relays only between the issuing manager and the
  direct subordinate named in that manager's directive.

## Root conversation mechanics

For each directive, the root conversation:

1. Validates the registered role, handle, and order-path existence without
   reading or changing the order's design. On failure, returns
   `RELAY_ERROR <handle> <reason>` to the owning manager verbatim.
2. For `RELAY_DISPATCH`, calls `Agent` with `subagent_type=<registered-role>`
   and a prompt containing only: `transport_mode: host_relay`, the handle, the
   order path, and "read the order and role contract; return INSTANCE,
   SUMMARY, artifact path, and any RELAY directives". It does not rewrite or
   summarize the order.
3. For `RELAY_FOLLOWUP`, calls `SendMessage` on the host agent id mapped to the
   handle with the new order path and the same role/transport header. If the
   mapping is missing or the send fails, returns `RELAY_ERROR` to the owning
   manager; the manager decides retry, same-handle continuation, rotation, or
   `BLOCKED`.
4. Sends the result back to the owning manager via `SendMessage`:
   `RELAY_RESULT <role> <handle> <report-path> <SUMMARY: ...> <host-agent-id>`.
   After a subordinate finishes, read only its artifact path and first
   `SUMMARY:` line; never paste or judge the report body. If the report path is
   missing, return `RELAY_ERROR` to the manager.
5. Persists only transport metadata in `<task root>/.swarm/relay/transport.json`
   (handle, role, host agent id, owner handle, order paths, status) so a
   context-compacted root can still route follow-ups. No prompts, report
   bodies, credentials, or decisions are stored there. On `RELAY_DONE` mark
   the run closed in that transport file.

The root conversation never spawns without a directive, never selects a role or
handle itself, never modifies order or report artifacts (except the transport
JSON above), and never treats a subordinate report as accepted until the owning
manager accepts it. If a manager returns neither a valid directive nor a signed
milestone/final report, the root returns a transport protocol error to that
manager and waits; it does not improvise a decision.

## Roles

Every manager (`swarm-executive`, `swarm-director`, `swarm-lead`) in relay mode:

- writes normal task orders and acceptance/rework records into its own allowed
  `.swarm/` artifact paths;
- emits only `RELAY_DISPATCH` / `RELAY_FOLLOWUP` / `RELAY_DONE`;
- keeps the same logical handle across follow-ups (reuse-first);
- still applies all independent gates, evidence classes, span adjacency, and
  reporting rules in `SKILL.md` and its role contract.

Workers and `user-writer` receive `transport_mode: host_relay` in their order
header and return to the root with `INSTANCE: <handle>`, first-paragraph
`SUMMARY:`, and the persisted artifact path; they do not emit management
directives unless they are a manager role.

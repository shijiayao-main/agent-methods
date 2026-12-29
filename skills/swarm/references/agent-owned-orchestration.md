# Agent-Owned Swarm Orchestration

This contract is binding for the swarm and xqc-swarm families. It defines the
division between agent-owned management and host-provided execution primitives.

## Machine-readable companion

The typed `semantic_contracts` section in `governance.model.yaml` mirrors the canonical report vocabulary and is parity-checked against the report validator at runtime. Generated governance blocks and host agent profiles must be derived from that source, not hand-maintained copies. A malformed direction order is rejected with `topology_order_defect`; off-chain services never enter the primary management graph or span.

## Non-negotiable ownership

The swarm exists to let an agent manage a task to completion. The executive role
owns the closed loop: interpret the user's goal, write the charter, choose the
smallest useful organization, schedule waves, accept or reject work, order
rework, decide when to escalate, and deliver the final report.

The harness executes that loop. Spawn, messaging, waiting, isolation, resume,
structured output, and workflow scripts are transport and enforcement
primitives. They do not choose the organization or accept deliverables.

Workflow templates are reusable starting points. The executive may select,
combine, or replace them when task evidence calls for it. A fixed workflow must
not take over routing, acceptance, rework, or escalation authority.

## Manager-owned dispatch is mandatory

There is no main-conversation relay fallback. A manager that cannot call its
own spawn/follow-up/message tools is not a manager for this run, except under
the explicit single-level host transport relay protocol in
`host-relay-transport.md`, where the root conversation is a mechanical carrier
for manager-authored `RELAY_DISPATCH` / `RELAY_FOLLOWUP` directives and holds
no management authority. Without an explicit `transport_mode: host_relay`
declaration for a single-level host, the run must return
`BLOCKED (category: manager_dispatch_unavailable)` before the first production
wave; the main conversation may dispatch only the initial executive, never
directors, leads, workers, or their reports.

Before delegating, the executive and each appointed manager prove the current
session's callable tool schemas and complete a nonce round trip. Prompt text
that says "you can spawn sub-agents", a portable capability claim, or a call
that returns `unsupported call` is not capability evidence. A missing schema is
an unsupported host configuration, not permission to flatten the organization.
The `host_relay` transport adapter is a narrow, declared exception: decisions,
order authorship, acceptance, and rework remain with the manager; the root
conversation only transports paths and `SUMMARY:` lines verbatim.

Same-appointment transport continuation remains valid only when the owning
manager performs it through its own native dispatch tools after a nonce or
follow-up failure. The continuation keeps the same logical handle and records
the ledger handover. It never moves dispatch authority or acceptance into the
main conversation.

## Stable appointments and reuse-first dispatch

A host launch primitive creates a transport session. It does not, by itself,
create a new logical agent. A logical appointment is identified by one instance
handle and keeps its management parent, responsibility boundary, and work
history across transport sessions.

The default way to send the next order, rework, review follow-up, or resume to
an existing appointment is the host's callable follow-up/message facility on its
current transport session. Finishing a turn is not retirement. A manager group
is not expanded merely because a wave ended, a new artifact appeared, the
context grew, a report needs small corrections, or another acceptance pass is
required.

A new transport session may be created only for one of these recorded causes:

1. `initial_appointment`: the logical handle does not exist yet;
2. `transport_continuation`: the required nonce/follow-up probe proved the
   current session unreachable; the same logical handle and ownership continue;
3. `rotation`: the quality-replacement rule explicitly dismisses the old
   instance; a fresh handle receives the handover;
4. `new_capacity`: a genuinely new ownership boundary, independent judge
   context, or parallel capacity cannot be served by an existing appointment.

If managers cannot dispatch at all, the run stays blocked and produces no
production worker sessions. A physical star centred on the main conversation
is a failed capability preflight, not a valid management topology.

Every ledger registry row records: logical handle, registered role,
`reporting_parent`, current transport-session reference, all transport-session
references, spawn reason, follow-up/order count, and status. Final reports
separate unique logical appointments from transport sessions and show the
reuse/continuation counts.

## Separate five concepts

| Concept | Purpose | Owner |
|---|---|---|
| Agent profile | Stable capability, context, output contract, and preferred model class | governance model |
| Appointment | Temporary authority and independence granted for one run | charter and executive |
| Workflow | Ordered steps, dependencies, fan-out/reduce, or producer-critic loop | executive selects, host executes |
| Run policy | Scale, review intensity, concurrency, budget guidance, and stop signals | executive records in charter |
| Host adapter | Maps portable intents to real spawn, messaging, isolation, and permission primitives | deployment layer |

Policy, workflow shape, a review lens, and a conflict between reviewers are not
new standing agent types. Express them through run policy, workflow, rubric, or
an appointment on an existing profile.

## Minimum sufficient organization

1. The executive is the management subject for every swarm run.
2. A producing workstream has a lead. The lead owns technical design, worker
   selection, execution control, and technical acceptance.
3. One producing direction equals one producing workstream and one `swarm-lead`.
   A director is appointed when one domain contains at least two genuinely
   separable directions. Separability includes different deliverables or file
   ownership, and independently owned evidence lanes with different questions,
   methods, or acceptance criteria. A shared final report is not a coupling
   boundary; a renamed coupled file set remains one workstream. When two or
   more directions exist, the director layer is mandatory and each direction is
   dispatched through its own lead.
4. With one workstream, the executive dispatches the lead directly. A director
   returns a compression receipt before any lead dispatch if intake collapses
   to one workstream.
5. An acceptance line is appointed only when the charter requires structural
   judge-player separation. It never produces or patches the deliverable.
6. `arbiter` and `user-writer` are one-shot off-chain services. They do not
   become management levels.

Adding coordination is justified by ownership boundaries, context-load
reduction, or independent acceptance. It is not justified by headcount or a
desire to reproduce a company hierarchy.

## Topology selection

| Topology | Select when | Shape |
|---|---|---|
| `lead-direct` | One direction/workstream with one technical design owner | executive -> lead -> workers |
| `director-fanout` | One domain has two or more genuinely separable directions/workstreams | executive -> director -> leads -> workers |
| `mixed-portfolio` | Some domains need a director and others compress to lead-direct | executive selects per domain |
| `probe-then-build` | Feasibility or ownership is unknown before decomposition | executive -> smallest probe -> evidence -> revised topology |
| `independent-acceptance` | Production and acceptance must be structurally separated | production line plus non-producing acceptance line |

The standard multi-level chain is therefore one valid topology, not the default
for every swarm request.

## Responsibility boundaries

| Registered role | Owns | Must not absorb |
|---|---|---|
| `swarm-executive` | Charter, topology, policy, schedule, cross-domain acceptance, escalation, final report | Domain or worker production |
| `swarm-director` | Domain decomposition, direction/workstream boundaries and interfaces, lead gates, domain acceptance | Lead technical design or worker implementation |
| `swarm-lead` | One direction's technical design, worker orders, workstream acceptance, rework ruling | Worker production or cross-direction management |
| Worker profiles | Their assigned artifact and required evidence | Organization, scheduling, or acceptance of other workers |
| Acceptance appointments | Independent verification and verdicts | Production, patching, or direct rework ownership |
| `user-writer` | Fact-invariant presentation | Facts, verdicts, scope, or decisions |

## Capability-aware execution

Before choosing a topology or dispatch mode, the executive checks the current
host capability manifest. It distinguishes:

- enforced runtime permission;
- enforced tool or path policy;
- inherited parent permission;
- prompt-level behavioral instruction only;
- unsupported capability with an explicit degraded path.

A role instruction to remain read-only is not a sandbox when the host inherits
the parent's write permission. If a task requires enforced isolation that the
host cannot provide, the executive must use an isolated parent session,
worktree, or approval boundary, reduce the topology, or return BLOCKED with the
missing capability. It must not present prompt-level compliance as structural
enforcement.

Capability gaps may choose a smaller topology before production or return
BLOCKED. They never transfer closed-loop decisions from the executive to the
main conversation, a relay layer, a script, or an external workflow engine.

The portable capability manifest declares which properties require a runtime
probe; it does not store one machine's probe result. Record nonce, payload-loss,
and continuation outcomes in the run ledger or validation artifact under the
ignored task root. Promote a behavior into the portable manifest only after it
is a general adapter contract, not an observation from one session.

## Distribution rule for new agent types

Create a new standing profile only when repeated real tasks show a stable
capability difference that an appointment, lens, workflow, policy, skill, or
tool policy cannot express: a distinct tool surface, permission boundary,
model modality, evidence contract, or output schema.

Red-team, release manager, integrator, judge, and self-optimizer are not new
profiles by name alone. They are lens, workflow, appointment, or offline
governance functions until a capability difference is demonstrated.

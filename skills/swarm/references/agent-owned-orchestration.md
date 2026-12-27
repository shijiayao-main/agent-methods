# Agent-Owned Swarm Orchestration

This contract is binding for the swarm and xqc-swarm families. It defines the
division between agent-owned management and host-provided execution primitives.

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

Mode-two relay changes only how dispatches are transported. Executive judgment,
lead ownership, independent acceptance, and final accountability remain with
the same agent roles.

## Reliable relay and transport continuation

Mode two is runnable only when dispatch and return both work. Before the first
production wave, the relay transport proves a round trip with an unpredictable
nonce: the spawned logical instance must acknowledge the nonce, and when
same-instance follow-up is the chosen transport, one follow-up round must echo a
second nonce while preserving the logical instance's state.

A dropped, empty, or ambiguous payload is a transport failure, not a work
quality failure. Retry the transport probe once, then stop addressing that
session. Do not keep sending blind follow-ups and do not let the main
conversation accept or re-route the work itself.

If a fresh continuation is needed, the dispatcher records a `transport
continuation` handover in the ledger and instantiates the same registered role
with the same logical appointment handle. The continuation order carries only:

1. the ledger and artifact paths;
2. the exact pending decision or task order;
3. the previous transport-session outcome and the reason the prior session is
   unreachable.

The logical handle stays stable because responsibility, authorship boundary,
and appointment have not changed. The ledger records a new transport session
under that handle. A replacement caused by execution failure keeps the normal
replacement rule: fresh handle plus a work handover record.

This continuation path is a fallback for transport failure only. It does not
authorize skip-level acceptance, merge producer and judge identities, or move
the management decision into the main conversation.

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
3. A director is appointed only when one domain contains at least two genuinely
   separable workstreams. Separability requires different deliverables or file
   ownership. A renamed coupled file set remains one workstream.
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
| `lead-direct` | One workstream with one technical design owner | executive -> lead -> workers |
| `director-fanout` | One domain has two or more genuinely separable workstreams | executive -> director -> leads -> workers |
| `mixed-portfolio` | Some domains need a director and others compress to lead-direct | executive selects per domain |
| `probe-then-build` | Feasibility or ownership is unknown before decomposition | executive -> smallest probe -> evidence -> revised topology |
| `independent-acceptance` | Production and acceptance must be structurally separated | production line plus non-producing acceptance line |

The standard multi-level chain is therefore one valid topology, not the default
for every swarm request.

## Responsibility boundaries

| Registered role | Owns | Must not absorb |
|---|---|---|
| `swarm-executive` | Charter, topology, policy, schedule, cross-domain acceptance, escalation, final report | Domain or worker production |
| `swarm-director` | Domain decomposition, workstream boundaries and interfaces, lead gates, domain acceptance | Lead technical design or worker implementation |
| `swarm-lead` | Technical design, worker orders, workstream acceptance, rework ruling | Worker production or cross-workstream management |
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

Capability gaps may change topology or transport. They never transfer the
closed-loop decisions from the executive to the main conversation, a script, or
an external workflow engine.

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

# Kalaxy3 SAGE Self-Directing Recovery Process

## Purpose

SAGE recovery is a deterministic continuation contract, not an instruction for
the operator or LLM to inspect source and invent the next step. Every
fail-closed outcome must end with one machine-readable next-boundary decision
or an explicit terminal/no-action decision.

The shared contract is governed by `sage-recovery-policy.json`, implemented
by `scripts/sage/workflow/recovery.py`, and used with the existing
`failure.diagnose`, request-execution, post-retrieval,
intent-to-outcome, and improvement-action lifecycle controls. It introduces no
new low-level primitive.

## Stable recovery identity

A recovery identity preserves separate facts for:

- the SHA-256 of the literal request;
- the owning component identifier;
- a normalized failure signature that removes attempt-local Git object IDs,
  local-state paths, and timestamps; and
- measured repository authority evidence.

The stable identity digest is derived from request, component, and failure
signature. Repository authority is preserved beside that identity and hashed
separately so a recurrence is not misclassified as new merely because an
authorized repair advanced HEAD.

## Governing-condition fingerprint

After the required first failure retrieval, SAGE measures the six existing
post-retrieval governing conditions: authority, scope, required capability,
safety requirements, repository-owned composition, and approval/mutation
boundaries. Those booleans are backed by deterministic evidence digests and
combined into one governing-condition fingerprint.

A fingerprint is new only when current governing evidence differs from the
prior matching failure. A new governance change may re-enter the earliest
required governance boundary exactly once. An unchanged fingerprint cannot
cause repeated discovery, retrieval, semantic confirmation, or planning.

## Re-entry consumption

Intent-to-outcome records an immutable
`sage-recovery-governing-change-consumption` receipt when it actually starts the
governance re-entry emitted by recovery. The receipt binds the recovery identity,
governing fingerprint, required boundary, actual consumed boundary, and durable
consumer state.

If the same failure recurs before the emitted boundary is consumed, SAGE blocks
another governance loop and reports `await-existing-reentry`. If it recurs
after the fingerprint is consumed, SAGE stays at implementation-local
repair/regression/revalidation unless the recurrence proves that the accepted
owning control itself failed.

Recovery re-entry applicability is also scoped to the **current recovery composition**.
A governance decision records the repository-owned composition digest that supported
its boundary. Intent-to-outcome compares that digest with the current digest of the
policy-declared governing composition before applying duplicate-consumption blocking.
A **historical consumed recovery decision** from an older composition remains durable
evidence but cannot block a later candidate after that governing composition changes.
A consumed decision whose composition digest still matches current authority continues
to block duplicate re-entry. This freshness check does not invent a new boundary; the
caller must still enter the earliest boundary justified by current governing evidence.

## Owner-aware implementation-local continuation

An implementation-local repair returns to the repository workflow that owns the
failed component. The shared recovery decision therefore binds the continuation
command by `owning_component` rather than routing every repair through the
improvement-action lifecycle.

Current registered owners are:

- `sage.request-execution` → `sage-request-execute.py --recovery-decision`;
- `sage.improvement-action-transition` →
  `sage-improvement-action-transition.py --recovery-decision`; and
- `sage.objective-execution` →
  `sage-objective-execution.py recover --recovery-decision`.

For objective execution, an implementation-local repair remains inside the exact
material objective-path approval already recorded for that execution. Recovery
records the existing approval digest and `architect_approval_reused=true`; the
repair attempt is not a new approval atom and does not require an Architect
round trip. Architect attention is required only when recovery selects a material
governance re-entry or an **evidenced accepted-control successor boundary**.
Recurrence and non-convergence are evidence, not by themselves a material
decision-surface change. A consumed planning, semantic, or other governance
re-entry does not by itself constitute a failed local repair. Non-convergence is
evaluated only after an implementation-local repair decision has itself become
the latest matching recovery step and the same failure recurs without material
progress.

Implementation-local recovery must record whether it is converging. SAGE compares
value-producing progress evidence independently from the governing-condition
fingerprint. Changed bytes, a different error, command execution without
verification, incidental local-state changes, or equivalent-path cycling do not
constitute progress. If a consumed local repair recurs without verified progress,
SAGE records non-convergence and must not simply claim success, bind or emit the
identical implementation-local retry, or manufacture a new Architect successor
boundary. The correction remains owned by the failed component and the operator
boundary stays fail-closed until checksum-bound implementation-local contribution
provenance demonstrates a materially different candidate under the existing
authority. Only separate evidence that the accepted owning control violated its
promised behavior may enter the successor-action path described below.

Each owner validates its own repair regression and, on first consumption,
records the immutable recovery consumption receipt without performing repository
mutation. If the same implementation-local fingerprint is already consumed, the
owner treats the consumer as idempotent: it revalidates the repair control, writes
no second consumption receipt, performs no repository mutation, and returns
`already-consumed`. The owner must carry a behavioral regression proving the
first-consumption/second-consumption sequence, including receipt immutability and
revalidation on recurrence. This does not authorize semantic or governance replay
and does not freeze candidate bytes; the literal request wording remains unchanged
while the bounded implementation-local candidate correction may be revised before
the owning lifecycle is retried. Unknown implementation-local owners fail closed
until a repository-owned consumer is explicitly registered. Successor-action
escalation is different: it always returns to the improvement-action lifecycle
because the next authority boundary belongs to the Architect, not to the failed
component.

## Accountability finding dispatch

A recovered audit is not retrospective approval or an independent audit
signature. Revalidate the original archive, invocation/result digests,
artifact bytes, citations and any known historical receipt identities.
Keep missing historical authority and evidence obligations open; do not
replay verified engineering or invent assignments.

For a current pre-mutation candidate, the existing intent front door
`recover-accountability` accepts an optional caller-selected `--state`.
The hash-bound audit invocation context must bind `source` to the exact
proposal HEAD and `accountability_dispatch` to the request-execution owner,
proposal SHA-256 and engineering contribution SHA-256. The invocation
objective must equal the active parent; the review role is
`fresh-accountability-review-unsigned`. A source correction is eligible
only for a finding with `status: contradicted`, `repair_kind:
source-correction`, a bounded rationale and remaining obligation, and
at least one exact citation to verified current contribution source bytes.
An evidence gap alone is not a source contradiction.

Request execution independently validates the inherited Architect
objective-path approval, exact proposal/contribution provenance and live
clean feature authority before selecting its normal recovery decision.
The observation grants no new execution authority. Store the verified
trigger alongside the owner decision. A private, exclusive claim bound
to objective, request, proposal and contribution suppresses repeated role
dispatch; a claim with unknown outcome remains unresolved rather than
replaying inference. Only an implementation-local repair with no material
Architect boundary or non-convergence dispatches the existing fresh
Responsible/Reviewer loop. Reviewer acceptance is not historical audit
acceptance; the ordinary owner validation and candidate continuation
remain mandatory. No signing, publication, or direct Git mutation is
authorized by a finding.

## Accepted-control escalation

Accepted lifecycle status (`accepted`, `implemented`, or `validated`),
recurrence of the controlled workload, and consumption of a governing-condition
fingerprint are context only; none of them proves that the accepted control
itself failed. Successor escalation requires a distinct machine-readable
**accepted-control failure assertion** naming the owning action, the specific
violated control obligation, and concrete evidence references.

Without that assertion, an unchanged recurrence stays on
implementation-local repair/regression/revalidation even when an earlier
governance re-entry was consumed. This preserves the Action-20260821 recovery
invariant: new governing change re-enters once, unchanged recurrence repairs
locally, and only an evidenced accepted-control failure enters successor
governance.

When the assertion demonstrates failure of an owning control in accepted
lifecycle lineage, the current action is not silently amended. Recovery emits
one exact repository-owned action-lifecycle command bound to the recovery
decision. The action lifecycle validates the recurrence and the assertion
before materializing the explicit Architect decision boundary for a
successor capability-gap/improvement action. The boundary carries the
stable recovery identity, owning component/control, violated obligation,
evidence references,
reason, required evidence, and mutation authority without requiring source
inspection or route invention by the operator or LLM.

Improvement-action lifecycle failures, including discovery/preflight failures,
must invoke this recovery contract before returning fail-closed so the closeout
contains one machine-readable next boundary rather than only an exception.

## Remote-main authority

Current `origin/main` is observed and frozen as repository authority evidence.
Request execution does not require current remote main to be an ancestor of an
otherwise synchronized governed feature HEAD unless an applicable repository
authority explicitly declares that constraint.

## Observability

Every recovery decision records:

- new versus recurrence classification;
- previous failure references;
- governing fingerprint and consumption state;
- selected next-boundary disposition;
- owning component and control;
- prevented duplicate re-entry;
- successor escalation;
- whether Architect attention is required;
- avoided Architect recovery round trips for implementation-local repair; and
- required evidence and operator/Architect boundary.

Objective execution additionally records whether the existing material-path
approval was reused and the approval digest that governed the correction. These
fields make recurrence precision, prevented loops, consumed governance changes,
operator steps, Architect-attention economy, and avoidable rework measurable.

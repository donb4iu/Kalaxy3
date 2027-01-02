# SAGE inference lifecycle observation

This source increment reuses the existing Ollama role invocation adapter
and passwordless OpenWebUI Reviewer. It does not change role authority,
model identity, endpoint authorization or credentials. Both adapters
use the same lifecycle transport and local execution journal.

## Evidence semantics

The controller assigns an attempt identifier and exact wire-request
digest. Its heartbeat is an observation, not a provider heartbeat:
received stream frames and changes in content/thinking character counts
are request-specific progress. Silence does not demonstrate failure.
The canonical Ollama adapter observes the existing running-model API.
The Reviewer additionally uses the existing AMD workload's read-only
`ollama ps` and the existing Grafana Prometheus GPU utilization metric,
including the dashboard's sample freshness predicate. Worker health,
model residency and GPU utilization are supporting evidence only; none
establishes a particular request's progress or completion.

The existing dashboard's Prometheus service route is qualified by live
readback; unavailable or unauthorized telemetry stays unavailable.
No new monitoring service, credentials, RBAC or metrics exporter is
introduced. The local journal contains only observation metadata, not
prompts, generated text, thinking content or authorization headers.

The configurable `SAGE_INFERENCE_DEADLINE_SECONDS` resource ceiling
(default 3600 for routine roles, existing explicitly supplied role
ceilings otherwise) is distinct from observations every 30 seconds.
A bounded health observation can delay the next supervision check.
The ceiling does not prove that the provider was cancelled. An explicit
normal-stop final NDJSON frame establishes provider completion, with
exact streamed-response digest and provider token/timing measurements
when reported. A final frame with a non-normal stop reason records provider-ended-unaccepted;
it is not treated as a successful role result or an unknown execution.
Role JSON and existing semantic validation remain separate.

## Recovery

Transport interruption, missing final frame, an exceeded resource
ceiling or unexpected provider state leaves an execution-unknown
journal and an exact-request pending marker under
`~/.local/state/kalaxy3/sage-inference-lifecycle`. The transport cannot
automatically re-submit that exact endpoint/wire request until its
pending marker is reconciled. There is no claim that the local attempt
identifier is an Ollama execution identifier, or that Ollama supports
retrieving the result of a disconnected request. Changed requests
and external callers are not deduplicated by this local mechanism.

Existing RACI recovery authority must reconcile the provider outcome
and record disposition before manually releasing an unresolved marker.
No automatic cancellation, replay or semantic acceptance is granted.
The marker names the journal to preserve for recovery. A future
repository-owned recovery integration can record the binding to
existing episode evidence; this increment does not implement that
operator reconciliation workflow.

The independent runtime evaluation of the prior private-access
candidate remains open. Source fixture qualification is not proof of
live streaming, Prometheus accessibility, or independent audit acceptance.

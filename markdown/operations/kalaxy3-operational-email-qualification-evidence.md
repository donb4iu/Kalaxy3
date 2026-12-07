---
evidence_id: SAGE-K3-OBS-20261207-001
schema_version: "1.2"
title: Kalaxy3 operational email qualification evidence
nav_title: Operational email qualification
nav_section: operations
nav_order: 678
summary: Records verified synthetic incident and recovery email delivery from Alertmanager and Prometheus, credential custody and scoped projection, admitted implementation, and outstanding rebuild and monitoring boundaries.
primary_subject: Operational email qualification
project: Kalaxy3
record_type: operations
status: draft
classification: internal
work_session: Operational email delivery
work_started_at: not-captured
work_completed_at: 2026-12-07T00:06:00-06:00
evidence_collected_at: 2026-12-07T00:09:49-06:00
created_at: 2026-12-07T00:17:46-06:00
updated_at: 2026-12-07T00:20:29-06:00
valid_as_of: 2026-12-07
review_due: event-based
local_timezone: America/Chicago
system_timestamp_timezones:
  - America/Chicago
  - UTC
owner: Kalaxy3 architecture
author: OpenAI GPT-6.2
operator: Kalaxy3 Architect
reviewer: pending
environment: homelab
system: Kalaxy3
cluster: kalaxy3-home
execution_host: MacBook Pro
controller_host: MacBook Pro
nodes:
  - arm64-01
node_addresses:
  - arm64-01=192.168.2.51
namespaces:
  - observability
  - sage-trust
  - openwebui
endpoints:
  - smtp=smtp.mail.me.com:587
components:
  - kube-prometheus-stack=87.19.0
  - alertmanager=v0.33.1
  - openbao=2.7.3
  - application-kv-version=1
repository: donb4iu/Kalaxy3
branch: docs/operational-email-evidence-20261207
implementation_commit: 3918dc7e71d5100991a8b3b05dea0a3bc67e0dd5
record_path: markdown/operations/kalaxy3-operational-email-qualification-evidence.md
artifact_root: markdown/evidence-artifacts/SAGE-K3-OBS-20261207-001
confidence: high
tags:
  - observability
  - prometheus
  - alertmanager
  - openbao
  - notifications
relationships:
  verifies:
    - synthetic incident and recovery notification delivery
  depends_on:
    - PR-73
  supersedes:
    - none
  superseded_by:
    - none
  related_to:
    - Radar operational visibility
  conflicts_with:
    - none
  generated_by:
    - working-session evidence synthesis
  implemented_by:
    - 3918dc7e71d5100991a8b3b05dea0a3bc67e0dd5
  revalidated_by:
    - none
---

# Kalaxy3 operational email qualification evidence

## Executive summary

Records verified synthetic incident and recovery email delivery from Alertmanager and Prometheus, credential custody and scoped projection, admitted implementation, and outstanding rebuild and monitoring boundaries. This is a draft evidence record, not independent audit acceptance.

[TOC]

## Record metadata

| Field | Value |
|---|---|
| **Evidence ID** | SAGE-K3-OBS-20261207-001 |
| **Schema version** | 1.2 |
| **Project** | Kalaxy3 |
| **Title** | Kalaxy3 operational email qualification evidence |
| **Navigation title** | Operational email qualification |
| **Navigation section** | operations |
| **Navigation order** | 678 |
| **Summary** | Records verified synthetic incident and recovery email delivery from Alertmanager and Prometheus, credential custody and scoped projection, admitted implementation, and outstanding rebuild and monitoring boundaries. |
| **Primary subject** | Operational email qualification |
| **Record type** | operations |
| **Status** | draft |
| **Classification** | internal |
| **Work session** | Operational email delivery |
| **Started** | not-captured |
| **Completed** | 2026-12-07T00:06:00-06:00 |
| **Evidence collected** | 2026-12-07T00:09:49-06:00 |
| **Record created** | 2026-12-07T00:17:46-06:00 |
| **Record updated** | 2026-12-07T00:20:29-06:00 |
| **Local timezone** | America/Chicago |
| **System timestamp timezone(s)** | America/Chicago; UTC |
| **Valid as of** | 2026-12-07 |
| **Review due** | event-based |
| **Target record path** | markdown/operations/kalaxy3-operational-email-qualification-evidence.md |
| **Artifact root** | markdown/evidence-artifacts/SAGE-K3-OBS-20261207-001 |
| **Repository** | donb4iu/Kalaxy3 |
| **Branch** | docs/operational-email-evidence-20261207 |
| **Implementation commit** | 3918dc7e71d5100991a8b3b05dea0a3bc67e0dd5 |
| **Environment** | homelab |
| **System** | Kalaxy3 |
| **Cluster** | kalaxy3-home |
| **Execution host** | MacBook Pro |
| **Controller host** | MacBook Pro |
| **Nodes** | arm64-01 |
| **Node addresses** | arm64-01=192.168.2.51 |
| **Namespaces** | observability; sage-trust; openwebui |
| **Endpoints** | smtp=smtp.mail.me.com:587 |
| **Components and versions** | kube-prometheus-stack=87.19.0; alertmanager=v0.33.1; openbao=2.7.3; application-kv-version=1 |
| **Owner** | Kalaxy3 architecture |
| **Author** | OpenAI GPT-6.2 |
| **Operator** | Kalaxy3 Architect |
| **Reviewer** | pending |
| **Confidence** | high |

## Navigation contract

Publish through the existing evidence catalog and publisher; this record describes bounded operational qualification, not the complete current architecture.

## Five Ws and How

| Requirement | Answer |
|---|---|
| **Who** | Author OpenAI GPT-6.2; operator Kalaxy3 Architect; owner Kalaxy3 architecture; reviewer pending. |
| **What** | Records verified synthetic incident and recovery email delivery from Alertmanager and Prometheus, credential custody and scoped projection, admitted implementation, and outstanding rebuild and monitoring boundaries. |
| **When** | Completed 2026-12-07T00:06:00-06:00 (mailbox minute precision); collected 2026-12-07T00:09:49-06:00 (screenshot filename time); America/Chicago and UTC; valid as of 2026-12-07; event-based review. |
| **Where** | homelab; kalaxy3-home; MacBook Pro; markdown/operations/kalaxy3-operational-email-qualification-evidence.md; arm64-01; arm64-01=192.168.2.51; observability; sage-trust; openwebui; smtp=smtp.mail.me.com:587. |
| **Why** | Radar exposed a prolonged OpenWebUI outage without proactive notification. |
| **How** | Scoped credential projection, admitted Ansible playbook, direct Alertmanager and bounded Prometheus synthetic tests with human mailbox readback. |

### Five-W completeness gate

- [x] Five Ws and How recorded with observation limits.

## Scope and boundaries

Initial selective email route, synthetic tests and production rule evaluation only. No actual production outage was induced. No proof of iPhone push, external heartbeat, complete alert coverage, independent review or full rebuild.

## Final accepted state

Functional synthetic delivery verified for firing and resolved events; real OpenWebUI rule healthy and inactive. Source admitted by Architect; independent review and complete operational acceptance remain outstanding.

## Claims and evidence matrix

| Claim ID | Claim | Criticality | Evidence IDs | Result | Confidence |
|---|---|---|---|---|---|
| `CLM-001` | Application KV storage and scoped credential projection succeeded. | critical | `EV-001` | observed | high |
| `CLM-002` | PR 73 admitted, playbook executed, and iCloud receiver loaded. | critical | `EV-002` | observed | high |
| `CLM-003` | Direct synthetic firing and recovery emails received. | critical | `EV-003` | observed | high |
| `CLM-004` | Prometheus synthetic firing, routing, expiry and cleanup succeeded; both emails received. | critical | `EV-004` | observed | high |
| `CLM-005` | Real OpenWebUI rule healthy and metric available. | material | `EV-004` | observed | high |

## Problem and decision rationale

Use the existing stack and an existing mailbox instead of new notification infrastructure. Initial routing is deliberately selective; three questionable K3s component alerts and Watchdog are not delivered by this route. Earlier outage duration was reported as 47 days, not independently reconstructed here.

## Architecture or change description

OpenBao applications KV v2 stores the SMTP credential; a dedicated Kubernetes-auth role allows read of one path with a five-minute maximum lease. The qualified administrative controller projects it into a Kubernetes Secret. Alertmanager consumes the native Secret reference and sends TLS-required SMTP to iCloud. Prometheus detects conditions; Alertmanager groups and routes them. No new ingress policy or secret-delivery controller was added. The real OpenWebUI rule detects zero or absent available replicas for five minutes.

## Source of truth and implementation lineage

[PR #73](https://github.com/donb4iu/Kalaxy3/pull/73), source `4364e823fb4bbf2017887f55f1c64369301d6191`, admitted merge `3918dc7e71d5100991a8b3b05dea0a3bc67e0dd5`. This covers notification routing and rule source, not the separately executed OpenBao bootstrap or projection. Known routine lifecycle state-field closeout defect was recovered by candidate-persistence verification without replay.

## Prerequisites and assumptions

Existing OpenBao, Kubernetes authentication, projected SMTP Secret, Prometheus Operator and reachable SMTP provider. Credential and bootstrap material is not in Git. The controller execution path is privileged even though OpenBao retrieval is scoped.

## Implementation procedure

Activate the admitted standalone `infrastructure/k3s-homelab/playbooks/alertmanager-notifications.yml` on a qualified controller. Do not rerun initialization merely to validate evidence. Test with bounded synthetic conditions; retain actual receipt confirmation.

## Evidence items

### `EV-001` — Credential custody and projection

Operator transcripts reported KV v2 version 1, exact read-only policy, dedicated service account, five-minute lease, successful projection and denied unauthorized path. Initial null identity-policy validator error was corrected without root-token recovery.

### `EV-002` — Source admission and runtime activation

Operator output reported qualification, commit and push verification, merged source, Ansible recap of 13 successful tasks, two changed and zero failures, installed availability rule and effective iCloud receiver. No independent review recorded.

### `EV-003` — Direct synthetic delivery

First submission failed HTTP UnsupportedMediaType; corrected localhost port-forward JSON POST returned HTTP 200 and exact alert readback. Operator supplied mailbox screenshots of firing at 23:37 and resolved at 23:42 CST on December 6.

### `EV-004` — Prometheus synthetic delivery

Operator transcript reports healthy inactive production rule, available replica metric at least one, firing synthetic rule routed by Alertmanager, automatic expiry, alert absence and deletion of temporary rule. Mailbox screenshot shows firing at 00:01 and resolved at 00:06 CST on December 7.

Sanitized [observation summary](../evidence-artifacts/SAGE-K3-OBS-20261207-001/qualification-observations.json) preserves selected transcript statements and screenshot-derived times. It is a secondary synthesis, not a copy of original runtime logs or screenshots.

## Verification and acceptance criteria

Direct and Prometheus synthetic firing and recovery receipt passed. Actual OpenWebUI failure detection under fault, phone push receipt, alert coverage and independent heartbeat remain unverified.

## Idempotency and repeatability

Do not reinitialize OpenBao or rotate the SMTP credential to reproduce this record. Use existing source and bounded diagnostics. Reconcile canonical bootstrap and rotation before claiming rebuild readiness.

## Security, privacy, and evidence handling

No SMTP address, credential value, raw mailbox screenshot or private local path is included in this package. The private original captures remain with the operator. No independent signing or auditor attestation is claimed.

## Reliability, recovery, rollback, and rebuild

Temporary diagnostic removed. Existing OpenBao Transit was preserved; no full rebuild was tested. Canonicalize credential bootstrap and projection, and OpenWebUI storage-compatible placement. External heartbeat is required to detect monitoring-stack loss.

## Operational considerations and observability

Initial selective route covers OpenWebUI, Fluent Bit coverage, Loki availability, Longhorn utilization and synthetic tests. Investigate K3s component alert validity rather than silently suppressing them. Notification body intentionally limits exposed details; private dashboard provides context.

## Known limitations, evidence gaps, and risks

Work start not-captured; exact receipt seconds not-captured (mailbox minute precision). Original local captures not independently inspected by record author. No independently signed review, real outage test, phone push test, external heartbeat or fresh-cluster credential rebuild. The actual root-token bootstrap and projection source remains unreconciled. Alert routing scope is not comprehensive.

## Troubleshooting

Preserve successful configuration and resume the failed boundary only. Handle null identity policies as absence while rejecting unexpected grants; use JSON content type for API POST. Do not replay successful Git mutations or reenter credentials unnecessarily.

## Freshness, revalidation, and supersession

Valid as of December 7, 2026. Revalidate on credential rotation, routing/rule change, monitoring upgrade or rebuild. Keep observation dates distinct from publication dates.

## Final completion checklist and reviewer acceptance

- [x] Admitted source and runtime activation observed.
- [x] Direct and automatic synthetic firing and recovery receipt observed.
- [x] Temporary diagnostic removal reported.
- [ ] Governed evidence admission and independent review.
- [ ] Complete credential rebuild, external heartbeat, coverage reconciliation and phone push proof.

## Git review and publication

Evidence-only candidate, using existing canonical publisher. Do not equate human source admission with independent audit acceptance. No runtime mutation required.

## Appendices and raw artifacts

Sanitized observation summary: `markdown/evidence-artifacts/SAGE-K3-OBS-20261207-001/qualification-observations.json`. Original operator transcripts and screenshots remain outside this package.

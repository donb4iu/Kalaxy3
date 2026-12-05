---
evidence_id: SAGE-K3-SIGNING-20261205-001
schema_version: "1.2"
title: SAGE Architect remote signing qualification evidence
nav_title: SAGE Architect remote signing qualification
nav_section: operations
nav_order: 676
summary: Records the successful synthetic Architect remote signature, trusted key verification, negative tests, operational corrections and remaining independent Auditor and durable configuration boundaries.
primary_subject: SAGE Architect remote signing qualification
project: Kalaxy3
record_type: operations
status: draft
classification: internal
work_session: SAGE RACI restoration - Architect signing qualification
work_started_at: not-captured
work_completed_at: 2026-12-05T05:49:18-06:00
evidence_collected_at: 2026-12-05T05:49:18-06:00
created_at: 2026-12-05T06:03:17-06:00
updated_at: 2026-12-05T06:05:17-06:00
valid_as_of: 2026-12-05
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
  - amd64-01
node_addresses:
  - amd64-01=192.168.2.61
namespaces:
  - sage-signing-architect
  - sage-trust
endpoints:
  - architect=https://sage-architect.donb4iu.com/
components:
  - signer-image=docker.io/donb4iu/sage-audit-signing@sha256:a474393a0bf4e58832cca0da7b5028c1406450ff0fdd507382007753de032495
  - cloudflared=2026.12.0
  - transit-key-version=1
repository: donb4iu/Kalaxy3
branch: docs/sage-architect-signing-proof-20261205
implementation_commit: 7d6e3f155703e1ca998e6aaaa2a3c09425f3fe02
record_path: markdown/operations/kalaxy3-sage-architect-signing-qualification-evidence.md
artifact_root: markdown/evidence-artifacts/SAGE-K3-SIGNING-20261205-001
confidence: high
tags:
  - sage
  - architect
  - signing
  - openbao
  - cloudflare
  - qualification
  - raci
relationships:
  verifies:
    - synthetic Architect remote signing
  depends_on:
    - PR-69
  supersedes:
    - none
  superseded_by:
    - none
  related_to:
    - PR-61
    - PR-64
  conflicts_with:
    - none
  generated_by:
    - working-session evidence synthesis
  implemented_by:
    - 7d6e3f155703e1ca998e6aaaa2a3c09425f3fe02
  revalidated_by:
    - none
---

# SAGE Architect remote signing qualification evidence

## Executive summary

Records the successful synthetic Architect remote signature, trusted key verification, negative tests, operational corrections and remaining independent Auditor and durable configuration boundaries. The live synthetic signing capability is qualified; this draft is not an independent audit disposition.

[TOC]

## Record metadata

| Field | Value |
|---|---|
| **Evidence ID** | SAGE-K3-SIGNING-20261205-001 |
| **Schema version** | 1.2 |
| **Project** | Kalaxy3 |
| **Title** | SAGE Architect remote signing qualification evidence |
| **Navigation title** | SAGE Architect remote signing qualification |
| **Navigation section** | operations |
| **Navigation order** | 676 |
| **Summary** | Records the successful synthetic Architect remote signature, trusted key verification, negative tests, operational corrections and remaining independent Auditor and durable configuration boundaries. |
| **Primary subject** | SAGE Architect remote signing qualification |
| **Record type** | operations |
| **Status** | draft |
| **Classification** | internal |
| **Work session** | SAGE RACI restoration - Architect signing qualification |
| **Started** | not-captured |
| **Completed** | 2026-12-05T05:49:18-06:00 |
| **Evidence collected** | 2026-12-05T05:49:18-06:00 |
| **Record created** | 2026-12-05T06:03:17-06:00 |
| **Record updated** | 2026-12-05T06:05:17-06:00 |
| **Local timezone** | America/Chicago |
| **System timestamp timezone(s)** | America/Chicago; UTC |
| **Valid as of** | 2026-12-05 |
| **Review due** | event-based |
| **Target record path** | markdown/operations/kalaxy3-sage-architect-signing-qualification-evidence.md |
| **Artifact root** | markdown/evidence-artifacts/SAGE-K3-SIGNING-20261205-001 |
| **Repository** | donb4iu/Kalaxy3 |
| **Branch** | docs/sage-architect-signing-proof-20261205 |
| **Implementation commit** | 7d6e3f155703e1ca998e6aaaa2a3c09425f3fe02 |
| **Environment** | homelab |
| **System** | Kalaxy3 |
| **Cluster** | kalaxy3-home |
| **Execution host** | MacBook Pro |
| **Controller host** | MacBook Pro |
| **Nodes** | amd64-01 |
| **Node addresses** | amd64-01=192.168.2.61 |
| **Namespaces** | sage-signing-architect; sage-trust |
| **Endpoints** | architect=https://sage-architect.donb4iu.com/ |
| **Components and versions** | signer-image=docker.io/donb4iu/sage-audit-signing@sha256:a474393a0bf4e58832cca0da7b5028c1406450ff0fdd507382007753de032495; cloudflared=2026.12.0; transit-key-version=1 |
| **Owner** | Kalaxy3 architecture |
| **Author** | OpenAI GPT-6.2 |
| **Operator** | Kalaxy3 Architect |
| **Reviewer** | pending |
| **Confidence** | high |

## Navigation contract

Use the existing SAGE evidence catalog and publisher. This record describes a bounded capability qualification.

## Five Ws and How

| Requirement | Answer |
|---|---|
| **Who** | Author OpenAI GPT-6.2; operator Kalaxy3 Architect; owner Kalaxy3 architecture; reviewer pending. |
| **What** | Records the successful synthetic Architect remote signature, trusted key verification, negative tests, operational corrections and remaining independent Auditor and durable configuration boundaries. |
| **When** | Completed and captured 2026-12-05T05:49:18-06:00; America/Chicago and UTC; valid as of 2026-12-05; review due event-based. Capture time is the archive entry timestamp, not the exact signing time. |
| **Where** | homelab; kalaxy3-home; MacBook Pro; markdown/operations/kalaxy3-sage-architect-signing-qualification-evidence.md; amd64-01; amd64-01=192.168.2.61; sage-signing-architect; sage-trust; architect=https://sage-architect.donb4iu.com/ |
| **Why** | Restore Architect signing authority as a prerequisite for the existing SAGE RACI. |
| **How** | Capture the actual synthetic signed bytes, verify admitted public key and negative cases, then publish evidence only through the governed publisher. |

### Five-W completeness gate

- [x] Five Ws and How recorded with scope limitations.

## Scope and boundaries

Synthetic null-revision test only. No real contribution approval, audit disposition, Auditor activation or deployment configuration admission.

## Final accepted state

Observed qualification PASS: actual OpenBao Transit version 1 signature verifies against Architect trust anchor; altered payload and Auditor key fail. Independent review and durable configuration acceptance remain pending.

## Claims and evidence matrix

| Claim ID | Claim | Criticality | Evidence IDs | Result | Confidence |
|---|---|---|---|---|---|
| `CLM-001` | Exact synthetic payload has a valid Architect signature. | critical | `EV-001` | verified | high |
| `CLM-002` | Modified content and wrong-role key fail verification. | critical | `EV-001` | verified | high |
| `CLM-003` | Runtime capture reports one ready Architect replica on amd64-01 and preserved ledger. | material | `EV-002` | observed in capture | high |
| `CLM-004` | No independent Auditor custody or real audit receipt is demonstrated. | critical | `EV-002` | outstanding | high |

## Problem and decision rationale

Restore the existing role-signing mechanism, not a parallel workflow. Preserve the original authorization boundary and fail closed. Storage placement, client dependency, edge filtering, import collision, identity typo, missing login recovery and opaque diagnostics were encountered during operator execution; preserve these as implementation lessons, not claims that source fixes have already been merged.

## Architecture or change description

Cloudflare Access protects the published signer endpoint. The signer verifies identity independently and stages exact receipt bytes for explicit digest approval; OpenBao Transit signs with its role key. Runtime capture reports the immutable signer image and storage-aware placement. The Browser Integrity Check exception is hostname-specific; no relaxation of signer authorization is intended. Live deployment and controller configuration still require governed reconciliation.

## Source of truth and implementation lineage

Admitted signer source: [PR #69](https://github.com/donb4iu/Kalaxy3/pull/69), `7d6e3f155703e1ca998e6aaaa2a3c09425f3fe02`. The implementation SHA links the source qualification, not the uncommitted runtime configuration. Archive SHA-256 `7e5a3bc5eba3558406f77b001275ddbe0ea48f8ba8612f962561817bc4aa5cf3`. The captured proof does not establish separate Auditor custody.

## Prerequisites and assumptions

Existing trusted role public keys, working Cloudflare Access, signer runtime, OpenBao and the repository publisher. The archive public-key fingerprints match the captured anchors; current repository readback is required at admission.

## Implementation procedure

Use an isolated branch and existing evidence-only publication mode. Run publisher check, publish, index check and stage/MkDocs validation before pushing the feature branch for review. No new signature or runtime mutation.

## Evidence items

### `EV-001` — Synthetic cryptographic proof

Exact signed bytes and detached signature, both public keys, signature metadata and internal SHA-256 manifest in [proof archive](../evidence-artifacts/SAGE-K3-SIGNING-20261205-001/sage-architect-proof-capture.QGP8odU0.zip). Archive and all six internal hashes verified; RSA SHA-256 verification succeeds with Architect key and fails with Auditor key and modified content. The test payload references null Git revisions and is not a real contribution approval.

### `EV-002` — Runtime capture and limitations

`capture.json` in the same archive reports the immutable image, amd64-01 placement, persistent volume, one ready replica, Auditor inventory, cloudflared version and explicit limitations. Runtime state is captured operator evidence, not a fresh cluster inspection by the record author.

## Verification and acceptance criteria

Synthetic signing and cryptographic negative cases passed. Independent review, durable runtime configuration, real PR audit receipt enforcement and Auditor custody remain open.

## Idempotency and repeatability

Use the permanent evidence ID and preserve the exact proof archive. Do not re-sign merely to reproduce the evidence.

## Security, privacy, and evidence handling

Archive contains public keys, synthetic signed bytes, signature and bounded runtime metadata. No private keys, email addresses, login URLs, JWTs or credentials are included. Treat internal runtime details as reviewable before publication; the hosted site may be public.

## Reliability, recovery, rollback, and rebuild

Keep runtime unchanged for evidence admission. Reconcile deployment and prerequisites in a later governed contribution; do not rotate keys or delete the ledger for this evidence task.

## Operational considerations and observability

Bounded login renewal, useful sanitized failure classification, storage-aware placement and exact identity configuration should be captured in repository-managed implementation. No proof of fresh MFA per signature is asserted.

## Known limitations, evidence gaps, and risks

Work start not-captured. Exact signing timestamp not recorded in this package; capture time is taken from the ZIP entry. No real audit receipt, no fresh per-signature MFA proof, no independent Auditor custody, no durable deployment admission, and no independent role-based review. The author is not the independent Auditor.

## Troubleshooting

Inspect actual failed boundary before retrying. Preserve authentication, explicit digest confirmation and custody. Do not relax identity matching, bypass Access or automatically retry signing.

## Freshness, revalidation, and supersession

Valid as of December 5, 2026. Revalidate on key, identity, image, storage or policy change. New publication does not change observation date.

## Final completion checklist and reviewer acceptance

- [x] Exact archive and cryptographic proof verified.
- [x] Scope and limitations preserved.
- [ ] Governed Git admission and independent review.
- [ ] Durable deployment reconciliation and Auditor activation.

## Git review and publication

Evidence-only candidate; submit via normal PR. Do not equate this record or its test signature with an independently signed audit receipt.

## Appendices and raw artifacts

Exact uploaded proof archive: `markdown/evidence-artifacts/SAGE-K3-SIGNING-20261205-001/sage-architect-proof-capture.QGP8odU0.zip`. SHA-256 `7e5a3bc5eba3558406f77b001275ddbe0ea48f8ba8612f962561817bc4aa5cf3`.

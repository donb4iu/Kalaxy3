---
evidence_id: SAGE-K3-DOCS-20261204-001
schema_version: "1.2"
title: Kalaxy3 documentation access architecture reconciliation evidence
nav_title: Documentation access architecture and historical nginx endpoint
nav_section: operations
nav_order: 675
summary: Records why Kalaxy2 used a local MetalLB nginx documentation endpoint, its observed absence in the Kalaxy3 rebuild, and current GitHub Pages and protected SAGE delivery, with runtime provenance and unresolved historical details.
primary_subject: Kalaxy3 documentation access architecture
project: Kalaxy3
record_type: operations
status: draft
classification: internal
work_session: Documentation delivery remediation and historical reconciliation
work_started_at: not-captured
work_completed_at: 2026-12-04T23:06:29-06:00
evidence_collected_at: 2026-12-04T23:06:29-06:00
created_at: 2026-12-04T23:06:29-06:00
updated_at: 2026-12-04T23:43:07-06:00
valid_as_of: 2026-12-04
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
  - amd64-03
node_addresses:
  - amd64-01=192.168.2.61
  - amd64-03=192.168.2.63
namespaces:
  - documentation
  - external-access
endpoints:
  - sage=https://sage.donb4iu.com/
  - github-pages=https://donb4iu.github.io/docs/Kalaxy3/
components:
  - nginx-documentation-image=sha256:cf3350e178ecae962c4a57bdcaa07ff4572d026da6ad573a458f92c2dfbaba50
  - cloudflared=2026.8.2
  - traefik=3.7.4
repository: donb4iu/Kalaxy3
branch: docs/documentation-access-lineage-20261204
implementation_commit: baebd294048fe0f74325b148785ec84d76da8014
record_path: markdown/operations/kalaxy3-documentation-access-architecture-reconciliation-evidence.md
artifact_root: markdown/evidence-artifacts/SAGE-K3-DOCS-20261204-001
confidence: medium
tags:
  - documentation
  - nginx
  - metallb
  - kalaxy2
  - kalaxy3.io
  - cloudflare
  - traefik
  - architecture
  - publication
  - historical-context
relationships:
  verifies:
    - current documentation access configuration
  depends_on:
    - PR-66
    - PR-67
  supersedes:
    - none
  superseded_by:
    - none
  related_to:
    - SAGE-K3-DOCS-20260729-001
  conflicts_with:
    - none
  generated_by:
    - working-session evidence synthesis
  implemented_by:
    - baebd294048fe0f74325b148785ec84d76da8014
  revalidated_by:
    - none
---

# Kalaxy3 documentation access architecture reconciliation evidence

## Executive summary

Records why Kalaxy2 used a local MetalLB nginx documentation endpoint, its observed absence in the Kalaxy3 rebuild, and current GitHub Pages and protected SAGE delivery, with runtime provenance and unresolved historical details. The historical inference is explicitly not a verified migration decision. This is a draft record pending independent review and publication acceptance.

[TOC]

## Record metadata

| Field | Value |
|---|---|
| **Evidence ID** | SAGE-K3-DOCS-20261204-001 |
| **Schema version** | 1.2 |
| **Project** | Kalaxy3 |
| **Title** | Kalaxy3 documentation access architecture reconciliation evidence |
| **Navigation title** | Documentation access architecture and historical nginx endpoint |
| **Navigation section** | operations |
| **Navigation order** | 675 |
| **Summary** | Records why Kalaxy2 used a local MetalLB nginx documentation endpoint, its observed absence in the Kalaxy3 rebuild, and current GitHub Pages and protected SAGE delivery, with runtime provenance and unresolved historical details. |
| **Primary subject** | Kalaxy3 documentation access architecture |
| **Record type** | operations |
| **Status** | draft |
| **Classification** | internal |
| **Work session** | Documentation delivery remediation and historical reconciliation |
| **Started** | not-captured |
| **Completed** | 2026-12-04T23:06:29-06:00 |
| **Evidence collected** | 2026-12-04T23:06:29-06:00 |
| **Record created** | 2026-12-04T23:06:29-06:00 |
| **Record updated** | 2026-12-04T23:43:07-06:00 |
| **Local timezone** | America/Chicago |
| **System timestamp timezone(s)** | America/Chicago; UTC |
| **Valid as of** | 2026-12-04 |
| **Review due** | event-based |
| **Target record path** | markdown/operations/kalaxy3-documentation-access-architecture-reconciliation-evidence.md |
| **Artifact root** | markdown/evidence-artifacts/SAGE-K3-DOCS-20261204-001 |
| **Repository** | donb4iu/Kalaxy3 |
| **Branch** | docs/documentation-access-lineage-20261204 |
| **Implementation commit** | baebd294048fe0f74325b148785ec84d76da8014 |
| **Environment** | homelab |
| **System** | Kalaxy3 |
| **Cluster** | kalaxy3-home |
| **Execution host** | MacBook Pro |
| **Controller host** | MacBook Pro |
| **Nodes** | amd64-01; amd64-03 |
| **Node addresses** | amd64-01=192.168.2.61; amd64-03=192.168.2.63 |
| **Namespaces** | documentation; external-access |
| **Endpoints** | sage=https://sage.donb4iu.com/; github-pages=https://donb4iu.github.io/docs/Kalaxy3/ |
| **Components and versions** | nginx-documentation-image=sha256:cf3350e178ecae962c4a57bdcaa07ff4572d026da6ad573a458f92c2dfbaba50; cloudflared=2026.8.2; traefik=3.7.4 |
| **Owner** | Kalaxy3 architecture |
| **Author** | OpenAI GPT-6.2 |
| **Operator** | Kalaxy3 Architect |
| **Reviewer** | pending |
| **Confidence** | medium |

## Navigation contract

The navigation title and primary subject identify historical nginx access and current delivery. The evidence catalog is generated by the existing SAGE publisher.

## Five Ws and How

| Requirement | Answer |
|---|---|
| **Who** | Author OpenAI GPT-6.2; operator Kalaxy3 Architect; owner Kalaxy3 architecture; reviewer pending. |
| **What** | Records why Kalaxy2 used a local MetalLB nginx documentation endpoint, its observed absence in the Kalaxy3 rebuild, and current GitHub Pages and protected SAGE delivery, with runtime provenance and unresolved historical details. |
| **When** | Completed 2026-12-04T23:06:29-06:00; evidence collected 2026-12-04T23:06:29-06:00; local timezone America/Chicago; system timestamps America/Chicago and UTC; valid as of 2026-12-04; review due event-based. Metadata times describe evidence synthesis, not a new deployment. |
| **Where** | homelab; kalaxy3-home; MacBook Pro; MacBook Pro; markdown/operations/kalaxy3-documentation-access-architecture-reconciliation-evidence.md; amd64-01; amd64-03; amd64-01=192.168.2.61; amd64-03=192.168.2.63; documentation; external-access; sage=https://sage.donb4iu.com/; github-pages=https://donb4iu.github.io/docs/Kalaxy3/ |
| **Why** | Preserve the original access rationale and current verified architecture so future sessions do not repeat discovery; no additional endpoint is required by this record. |
| **How** | Reconcile operator clarification with historical workflow capture, GitHub promotion lineage, controller inventory and runtime validation; update existing architecture page and use standard SAGE publisher and catalog. |

### Five-W completeness gate

- [x] Who, What, When, Where, Why and How are recorded; historical gaps are explicit.

## Scope and boundaries

This record covers the documentation access architecture and bounded December 4 remediation evidence, not a full architecture reconciliation, a new deployment, or a change to DNS or Cloudflare.

## Final accepted state

Observed runtime state: two ready nginx replicas with the exact promoted image, both retained projection sources and successful automated runtime validation. Operator confirmed a protected documentation page. Independent record acceptance and public content freshness remain pending; this draft does not assert final objective acceptance.

## Claims and evidence matrix

| Claim ID | Claim | Criticality | Evidence IDs | Result | Confidence |
|---|---|---|---|---|---|
| `CLM-001` | Kalaxy2 used dedicated MetalLB nginx for local documentation access before Cloudflare. | material | `EV-001` | operator-confirmed historical recollection | medium |
| `CLM-002` | Kalaxy3 was rebuilt without a live Kalaxy2 baseline; the legacy service is absent from the observed current service inventory. | critical | `EV-001`, `EV-002` | observed absence; historical disposition unverified | medium |
| `CLM-003` | Corrected SAGE nginx deployment converged on two ready replicas of the promoted image with both projections. | critical | `EV-002`, `EV-003` | supported | high |
| `CLM-004` | The protected standards page is accessible; kalaxy3.io did not resolve on the controller; GitHub Pages root responded. | material | `EV-004` | supported within observation scope | high |

## Problem and decision rationale

Legacy local nginx access was recalled during troubleshooting. The original component is absent from the current inventory. Preserve the historical rationale without fabricating a retirement decision; avoid a redundant service unless a new requirement is authorized.

## Architecture or change description

**Evidence as of December 4, 2026.** Kalaxy3 was a rebuild, not an in-place migration of a running Kalaxy2 cluster. The Architect confirmed that Kalaxy2's dedicated MetalLB-backed nginx service provided local documentation access before Cloudflare was available. The service is absent from the observed Kalaxy3 inventory; it was probably not rebuilt, but no explicit retirement decision or contemporaneous migration baseline has been recovered. Older references to that local access mechanism are historical, not current deployment instructions. The old `kalaxy3.io` name did not resolve from the MacBook Pro on December 4; the original address and mapping remain unverified. No requirement to recreate that endpoint has been established.

Current documentation delivery uses two paths from canonical Markdown and MkDocs:

- Public static publication: [GitHub Pages](https://donb4iu.github.io/docs/Kalaxy3/).
- Protected SAGE experience: [sage.donb4iu.com](https://sage.donb4iu.com/) through Cloudflare Access and Tunnel, shared Traefik ingress (`192.168.2.20`), and `documentation/sage-experience` (ClusterIP `10.43.3.126:80`). Two nginx replicas were Ready on `amd64-01` and `amd64-03`; no dedicated documentation LoadBalancer or `kalaxy3.io` standard Ingress was observed.

PR #66 corrected the protected-main publication workflow; PR #67 resolved the existing overlapping ConfigMap mount failure. The deployed image remains the immutable artifact promoted by workflow #380 from stage #377, not a rebuild of PR #67. The operator verified access to a protected standards page. Current GitHub Pages content freshness and independent editorial review remain outstanding.

## Source of truth and implementation lineage

The canonical overview is [K3s architecture](../Infrastructure/K3s_Homelab/01_Architecture.md). This record is linked to its editorial implementation commit by the publisher. Runtime source lineage is distinct: [PR #66](https://github.com/donb4iu/Kalaxy3/pull/66) merged `7e11f8692740d9fb1c680c5126ce29fc5cf278ae`; [stage #377](https://github.com/donb4iu/Kalaxy3/actions/runs/47266258903), image source `263e98c0dd51ac50a228649344f0edebbacb25a4`; [promotion #380](https://github.com/donb4iu/Kalaxy3/actions/runs/47284039812); [PR #67](https://github.com/donb4iu/Kalaxy3/pull/67) configuration main `08684c938f80e93c9cef8110661a296b06cd84ba`. Configuration paths: `infrastructure/k3s-homelab/cloudflare/deploy-sage-e2e.yml`, `sage-experience.yaml.j2`, `validate-sage-e2e.yml`. Current evidence digest: `sha256:cf3350e178ecae962c4a57bdcaa07ff4572d026da6ad573a458f92c2dfbaba50`.

## Prerequisites and assumptions

Available historical source capture and operator evidence; no live Kalaxy2 baseline. The exact historical IP and old DNS configuration are not assumed.

## Implementation procedure

Update the existing architecture overview, publish this record with `scripts/sage/sage-publish.py`, reconcile the existing catalog, run source and MkDocs publication validation, and submit the isolated feature branch for normal review. No deployment configuration changes are part of this contribution.

## Evidence items

### `EV-001` — Architect clarification and historical workflow

Classification: operator historical recollection and historical source capture. On December 4 the Architect clarified the local nginx purpose and lack of a running Kalaxy2 baseline during rebuild. A captured July 14 Kalaxy2 publication workflow shows GitHub Pages and `donb4iu/mynginx_docs` image publication plus Helm version updates. The former Service manifest, exact IP, and explicit migration or retirement decision were not recovered. See the source-observations artifact for the exact clarification and source label.

### `EV-002` — Observed Kubernetes inventory

Classification: direct operator-provided command output, December 4. `kubectl get svc -A -o wide`, `kubectl get deployments -A -o wide`, `kubectl get ingress -A -o wide` show the current documentation service, two replicas and sole standard ingress for `sage.donb4iu.com`. No dedicated documentation LoadBalancer is listed. The complete supplied transcript is identified by SHA-256 in the source-observations artifact; a relevant excerpt is preserved there.

### `EV-003` — Governed deployment and runtime acceptance

Classification: operator-provided Ansible and Kubernetes transcript, December 4. Configuration main `08684c938f80e93c9cef8110661a296b06cd84ba`; image source `263e98c0dd51ac50a228649344f0edebbacb25a4`; `deployment_digest=PASS`, `replicas_and_projected_volume=PASS`, `projection_files_on_both_replicas=PASS`, `runtime_validation=PASS`. The old image also experienced the overlapping mount error. The correction reused the promoted image, not a fresh build. Individual retained projection-content digests and independent review were not established. The source-observations artifact preserves the relevant output and source digest.

### `EV-004` — Access and DNS observations

Classification: operator browser observation and controller `dig`/HTTP response. Operator confirmed that the protected evidence retrieval standards page works. `kalaxy3.io` did not resolve on the MacBook Pro; unauthenticated SAGE request returned a Cloudflare Access redirect; GitHub Pages root returned HTTP 200. No authentication headers, cookies or redirect tokens are retained. The public Kalaxy3 content beneath the root was not independently verified.

## Verification and acceptance criteria

| Criterion ID | Requirement | Test or evidence | Expected | Observed | Result |
|---|---|---|---|---|---|
| `AC-001` | Current runtime configuration | `EV-002`, `EV-003` | 2 ready replicas, exact image, both projections | reported PASS | pass |
| `AC-002` | Historical rationale retrievable | `EV-001` and catalog | clear source and limitations | contribution prepared | pending |
| `AC-003` | Protected and public content | `EV-004` | current content on both delivery paths | protected page accessible; public freshness unverified | partial |
| `AC-004` | Independent review | Existing RACI | required verification | not performed | pending |

## Idempotency and repeatability

Use unique permanent evidence ID, exact branch lineage and repository publisher. Future changes supersede or revalidate the record rather than rewriting historical source evidence.

## Security, privacy, and evidence handling

Only bounded non-secret observations are retained. No credentials, session cookies, token-bearing redirect URLs, Vault material or kubeconfig are included. No security-boundary change is authorized.

## Reliability, recovery, rollback, and rebuild

PR #67 fixed the rollout without rebuilding the image. This editorial contribution can be reverted through a reviewed Git change if inaccurate; do not roll back the working runtime for an editorial issue.

## Operational considerations and observability

Revalidate DNS, service and ingress inventory, running digest, two ready replicas, projection health and access boundary when delivery changes. Distinguish host routing from artifact and narrative freshness.

## Known limitations, evidence gaps, and risks

Work start not-captured; metadata synthesis timestamps are not the historical event time. Historical Service manifest, exact IP, old DNS mapping and any explicit omission decision are not recovered. No complete architecture-wide reconciliation, independent review, retained projection-content digest verification or current public content check is claimed.

## Troubleshooting

If the historical endpoint is mentioned again, consult this record and the current architecture subsection; compare observed service and ingress state before proposing a new endpoint.

## Freshness, revalidation, and supersession

Evidence cutoff December 4, 2026. Revalidate when publication destinations, ingress, DNS, artifact or runtime change. A new site build does not update the observation date.

## Final completion checklist and reviewer acceptance

- [x] Historical clarification, observed state and uncertainty distinguished.
- [x] Source references and bounded observations supplied.
- [ ] Canonical Git admission and hosted publication verified.
- [ ] Independent editorial and semantic-interface acceptance performed.

## Git review and publication

Use the repository-owned evidence publisher and existing PR checks. Independent acceptance remains pending; do not equate the draft evidence record with signed audit attestation.

## Appendices and raw artifacts

Bounded source excerpts and full supplied-transcript SHA-256 references: `markdown/evidence-artifacts/SAGE-K3-DOCS-20261204-001/source-observations.txt`. Full transcripts are not republished.

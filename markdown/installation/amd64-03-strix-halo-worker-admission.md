---
evidence_id: "SAGE-K3-INFERENCE-20261203-001"
schema_version: "1.2"
title: "Kalaxy3 Strix Halo worker admission and AMD inference qualification"
nav_title: "AMD Strix Halo worker and 70B inference"
nav_section: "installation"
nav_order: 300
summary: "Eight-node worker admission, three-GPU telemetry parity, and isolated 70B ROCm inference with 65,536-token context allocation. Arithmetic, cost reconciliation and cold rebuild remain open."
primary_subject: "amd64-03 Strix Halo inference worker"
project: "Kalaxy3"
record_type: "installation"
status: "implemented"
classification: "internal"
work_session: "amd64-03-strix-halo-admission-20261203"
work_started_at: "not-captured"
work_completed_at: "2026-12-03T20:09:00-06:00"
evidence_collected_at: "2026-12-03T20:09:00-06:00"
created_at: "2026-12-03T20:16:15-06:00"
updated_at: "2026-12-03T20:18:33-06:00"
valid_as_of: "2026-12-03"
review_due: "event-based"
local_timezone: "America/Chicago"
system_timestamp_timezones:
  - "UTC"
  - "America/Chicago"
owner: "Kalaxy3 architecture"
author: "ChatGPT evidence synthesis"
operator: "Kalaxy3 operator (dbuddenbaum)"
reviewer: "pending"
environment: "homelab"
system: "Kalaxy3"
cluster: "Kalaxy3"
execution_host: "Mac mini and amd64-03 (remote execution)"
controller_host: "Mac mini"
nodes:
  - "amd64-01"
  - "amd64-02"
  - "amd64-03"
  - "arm64-01"
  - "arm64-02"
  - "arm64-03"
  - "arm64-04"
  - "arm64-05"
node_addresses:
  - "amd64-01=192.168.2.61"
  - "amd64-02=192.168.2.62"
  - "amd64-03=192.168.2.63"
namespaces:
  - "kube-system"
  - "ollama-amd"
  - "ollama"
  - "observability"
  - "kubecost"
  - "metallb-system"
endpoints:
  - "AMD Ollama=http://ollama-amd.ollama-amd.svc:11434"
  - "existing NVIDIA Ollama=http://192.168.2.27:11434"
  - "Grafana=http://192.168.2.25"
  - "Kubecost=http://192.168.2.26:9090"
components:
  - "K3s=v1.36.2+k3s1"
  - "Ubuntu Server=24.04.4"
  - "Linux=7.0.0-44-generic"
  - "ROCm qualification=7.2.1"
  - "Ollama=0.34.0-rocm"
  - "AMD device plugin source tag=1.31.0.12"
  - "Kubecost chart=3.2.1"
  - "FinOps agent=v1.0.20"
  - "uv=0.11.32"
  - "Python=3.12.4"
  - "ansible-core=2.18.7"
  - "ansible.posix=1.6.2"
  - "community.general=10.3.0"
  - "kubernetes.core=5.1.0"
  - "kubernetes Python=36.0.3"
  - "jsonpatch=1.33"
repository: "donb4iu/Kalaxy3"
branch: "feature/amd64-03-strix-halo-admission"
implementation_commit: "36b6444c04a3dd166333693ed755d9977e4a9aaa"
record_path: "markdown/installation/amd64-03-strix-halo-worker-admission.md"
artifact_root: "markdown/evidence-artifacts/SAGE-K3-INFERENCE-20261203-001"
confidence: "high"
tags:
  - "sage"
  - "k3s"
  - "amd64-03"
  - "strix-halo"
  - "rocm"
  - "ollama"
  - "gpu"
  - "observability"
  - "kubecost"
relationships:
  verifies:
    - "CLM-001"
    - "CLM-002"
    - "CLM-003"
    - "CLM-004"
    - "CLM-005"
    - "CLM-006"
    - "CLM-007"
  depends_on:
    - "none"
  supersedes:
    - "none"
  superseded_by:
    - "none"
  related_to:
    - "SAGE-K3-INFERENCE-20260919-001"
  conflicts_with:
    - "none"
  generated_by:
    - "sage-evidence-orchestrator.py capture"
    - "ChatGPT evidence synthesis"
  implemented_by:
    - "36b6444c04a3dd166333693ed755d9977e4a9aaa"
  revalidated_by:
    - "none"
---

# Kalaxy3 Strix Halo worker admission and AMD inference qualification

## Executive summary

The GMKtec EVO-X2 worker amd64-03 joined the existing Kalaxy3 cluster and was released from qualification scheduling hold. Eight nodes and the shared DaemonSets converged. The official ROCm Ollama image ran Llama 3.1 70B Q4_K_M entirely on the GPU, with a 65,536-token context allocation, 59.70 GiB peak observed hardware memory use, 1,536 generated tokens over 305.62 generation seconds, 5.03 tokens/s and 62°C sampled maximum. Both cached model digests survived pod recreation. GPU telemetry and Grafana configuration were expanded without altering the existing NVIDIA Ollama workloads. The implementation is committed at 36b6444c04a3dd166333693ed755d9977e4a9aaa. This record is **implemented**, not accepted: the arithmetic, cost, visual, cold-rebuild, documentation and independent retrieval gaps remain.

[TOC]

## Record metadata

| Field | Value |
|---|---|
| **Evidence ID** | SAGE-K3-INFERENCE-20261203-001 |
| **Schema version** | 1.2 |
| **Project** | Kalaxy3 |
| **Title** | Kalaxy3 Strix Halo worker admission and AMD inference qualification |
| **Navigation title** | AMD Strix Halo worker and 70B inference |
| **Navigation section** | installation |
| **Navigation order** | 300 |
| **Summary** | Eight-node worker admission, three-GPU telemetry parity, and isolated 70B ROCm inference with 65,536-token context allocation. Arithmetic, cost reconciliation and cold rebuild remain open. |
| **Primary subject** | amd64-03 Strix Halo inference worker |
| **Record type** | installation |
| **Status** | implemented |
| **Classification** | internal |
| **Work session** | amd64-03-strix-halo-admission-20261203 |
| **Started** | not-captured |
| **Completed** | 2026-12-03T20:09:00-06:00 |
| **Evidence collected** | 2026-12-03T20:09:00-06:00 |
| **Record created** | 2026-12-03T20:16:15-06:00 |
| **Record updated** | 2026-12-03T20:18:33-06:00 |
| **Local timezone** | America/Chicago |
| **System timestamp timezone(s)** | UTC; America/Chicago |
| **Valid as of** | 2026-12-03 |
| **Review due** | event-based |
| **Target record path** | markdown/installation/amd64-03-strix-halo-worker-admission.md |
| **Artifact root** | markdown/evidence-artifacts/SAGE-K3-INFERENCE-20261203-001 |
| **Repository** | donb4iu/Kalaxy3 |
| **Branch** | feature/amd64-03-strix-halo-admission |
| **Implementation commit** | 36b6444c04a3dd166333693ed755d9977e4a9aaa |
| **Environment** | homelab |
| **System** | Kalaxy3 |
| **Cluster** | Kalaxy3 |
| **Execution host** | Mac mini and amd64-03 (remote execution) |
| **Controller host** | Mac mini |
| **Nodes** | amd64-01; amd64-02; amd64-03; arm64-01; arm64-02; arm64-03; arm64-04; arm64-05 |
| **Node addresses** | amd64-01=192.168.2.61; amd64-02=192.168.2.62; amd64-03=192.168.2.63 |
| **Namespaces** | kube-system; ollama-amd; ollama; observability; kubecost; metallb-system |
| **Endpoints** | AMD Ollama=http://ollama-amd.ollama-amd.svc:11434; existing NVIDIA Ollama=http://192.168.2.27:11434; Grafana=http://192.168.2.25; Kubecost=http://192.168.2.26:9090 |
| **Components and versions** | K3s=v1.36.2+k3s1; Ubuntu Server=24.04.4; Linux=7.0.0-44-generic; ROCm qualification=7.2.1; Ollama=0.34.0-rocm; AMD device plugin source tag=1.31.0.12; Kubecost chart=3.2.1; FinOps agent=v1.0.20; uv=0.11.32; Python=3.12.4; ansible-core=2.18.7; ansible.posix=1.6.2; community.general=10.3.0; kubernetes.core=5.1.0; kubernetes Python=36.0.3; jsonpatch=1.33 |
| **Owner** | Kalaxy3 architecture |
| **Author** | ChatGPT evidence synthesis |
| **Operator** | Kalaxy3 operator (dbuddenbaum) |
| **Reviewer** | pending |
| **Confidence** | high |

## Navigation contract

The front matter provides the formal title, plain-language navigation title, installation section, deterministic order, summary and primary subject. Generated catalogs and navigation remain publisher-owned. Historical evidence is preserved; this record does not rewrite the legacy registry.

## Five Ws and How

| Requirement | Answer |
|---|---|
| **Who** | author: ChatGPT evidence synthesis; operator: Kalaxy3 operator (dbuddenbaum); owner: Kalaxy3 architecture; reviewer: pending; affected users: Kalaxy3 operators and SAGE inference consumers. |
| **What** | Admit amd64-03; qualify native GPU scheduling, inference, persistence and shared services; reconcile observed NVIDIA memory and monitoring. |
| **When** | work_completed_at: 2026-12-03T20:09:00-06:00; evidence_collected_at: 2026-12-03T20:09:00-06:00; local_timezone: America/Chicago; system_timestamp_timezones: UTC; America/Chicago; valid_as_of: 2026-12-03; review_due: event-based; runtime logs use UTC; capture and commit minute is local Chicago time (seconds not observed, normalized to 00). |
| **Where** | environment: homelab; cluster: Kalaxy3; execution_host: Mac mini and amd64-03 (remote execution); controller_host: Mac mini; nodes: amd64-01; amd64-02; amd64-03; arm64-01; arm64-02; arm64-03; arm64-04; arm64-05; node_addresses: amd64-01=192.168.2.61; amd64-02=192.168.2.62; amd64-03=192.168.2.63; namespaces: kube-system; ollama-amd; ollama; observability; kubecost; metallb-system; endpoints: AMD Ollama=http://ollama-amd.ollama-amd.svc:11434; existing NVIDIA Ollama=http://192.168.2.27:11434; Grafana=http://192.168.2.25; Kubecost=http://192.168.2.26:9090; record_path: markdown/installation/amd64-03-strix-halo-worker-admission.md. |
| **Why** | Increase per-device memory beyond 24 GiB while preserving existing workloads, using bounded additive deployment and evidence-based qualification. |
| **How** | Repository-owned Ansible stages, pinned OCI images, Kubernetes device resource, local PVC, Prometheus metrics, live and static checks, explicit release and canonical evidence capture. Cold reconstruction remains unverified. |

### Five-W completeness gate
- [x] Who is identified; reviewer pending.
- [x] What is bounded.
- [x] When is anchored to captured local and UTC observations.
- [x] Where matches the metadata.
- [x] Why identifies tradeoffs.
- [ ] How: clean-controller reconstruction remains unverified.

## Scope and boundaries

### In scope
- New worker hardware, SSH, HWE kernel, dedicated K3s data mount, K3s agent, AMD resource and isolated Ollama.
- Existing cluster inventory and monitoring parity; measured inference, local cache persistence and shared service coverage.
- Kubecost input reconciliation and evidence of the downstream pricing defect.

### Out of scope
- Existing NVIDIA workload replacement, Longhorn/MinIO enrollment, LAN exposure of AMD Ollama, model routing changes, new accounting methodology.

### Nonclaims
- No pooled GPU memory, full 96 GiB allocation test, populated 65,536-token prompt, general model accuracy, thermal equilibrium, cold rebuild, final cost calibration, promotion or independent SAGE retrieval is claimed.

## Final accepted state

The following are observed operational results, not formal reviewer acceptance.

| Item | Observed result |
|---|---|
| Worker | amd64-03, 192.168.2.63, Ready; qualification taint removed |
| Hardware | Ryzen AI Max+ 395, Radeon 8060S gfx1151, 128 GiB physical memory with 96 GiB GPU reservation; approximately 31 GiB OS-visible |
| CPU | 32 logical CPUs on AMD; 76 across the eight nodes |
| GPU capacity | amd64-01 24 GiB; amd64-02 12 GiB; amd64-03 96 GiB; 132 GiB aggregate across distinct devices |
| Storage | dedicated 1536 GiB ext4 logical volume mounted at /var/lib/rancher/k3s; 1 TiB local-path model PVC, not a quota guarantee |
| Runtime | AMD Ollama 0.34.0, native ROCm gfx1151, ClusterIP only; existing NVIDIA controllers/services unchanged during deployment |
| Sustained workload | 70B Q4_K_M, 65,536 context allocated, 100% GPU, 59.70 GiB peak sampled usage, 62°C peak, 5.03 tok/s |
| Shared services | 8/8 MetalLB speakers, FRR, network-costs, node exporter; eight Ready nodes |
| Monitoring | three devices, six sensor metrics plus freshness timestamp; 32 dashboard panels; visual acceptance pending |
| Cost | $3,499.99 purchase; blended inventory and configuration updated; effective rates inconsistent |
| Git | implementation committed; evidence package candidate, no remote promotion proven |

## Claims and evidence matrix

| Claim ID | Claim | Criticality | Evidence IDs | Result | Confidence |
|---|---|---|---|---|---|
| `CLM-001` | Eight nodes Ready and qualification scheduling hold removed | critical | EV-001; EV-002 | supported | high |
| `CLM-002` | Native ROCm GPU inference and hardware residency on amd64-03 | critical | EV-001; EV-002; EV-003 | supported | high |
| `CLM-003` | Two cached model digests persisted across pod recreation | high | EV-001; EV-003 | supported | high |
| `CLM-004` | 70B inference used 59.70 GiB peak with 65,536 context allocated | high | EV-003 | supported | high |
| `CLM-005` | GPU telemetry covers 24, 12 and 96 GiB devices and dashboard config matches | high | EV-001; EV-004 | supported | high |
| `CLM-006` | Both arithmetic checks met expected result | normal | EV-003 | contradicted | high |
| `CLM-007` | Effective cost rates match calibrated input | high | EV-005 | contradicted | high |
| `CLM-008` | Implementation exists in committed clean feature branch | critical | EV-002 | supported | high |
| `CLM-009` | A full cold rebuild is repeatable | high | EV-002; EV-006 | unverified | medium |

## Problem and decision rationale

### Problem or opportunity
The existing NVIDIA workers provide 24 and 12 GiB on separate devices. Larger quantized models and long context allocations cannot fit entirely on either single GPU.

### Decision
Add the purchased EVO-X2 as an isolated worker with a reserved 96 GiB UMA GPU aperture, local model cache and a native AMD resource plugin. Retain the existing NVIDIA workloads and blended accounting policy.

### Decision drivers
- Per-device capacity, correctness evidence, operational isolation, repository-owned controls, monitoring parity and measured thermals.

### Alternatives considered
| Alternative | Advantages | Disadvantages or risks | Decision |
|---|---|---|---|
| Existing NVIDIA only | Mature existing runtime | 24 GiB maximum single GPU | Rejected for larger-model goal |
| CPU/partial offload | Avoid new GPU dependence | No full-GPU 70B capacity proof | Deferred |
| Native AMD ROCm and device plugin | 96 GiB accessible reservation, Kubernetes scheduling | Runtime compatibility and UMA tradeoffs | Accepted operationally |
| Shared replicated model storage | Redundancy | Additional storage traffic and design scope | Deferred; local models are replaceable |

### Tradeoffs and consequences
Capacity increased, but 96 GiB is unavailable as ordinary OS RAM. Local-path models are not replicated. The AMD runtime is additive, not a replacement; speed depends on model architecture, context and workload.

## Architecture or change description

### Before
Seven nodes: three ARM control-plane/etcd, two ARM agents and two Intel workers. Two separate NVIDIA resources, existing monitoring and cost services.

### After
```text
Mac mini -> Ansible -> K3s API (existing HA control plane)
                         |-- amd64-01 RTX 3090 24 GiB (existing)
                         |-- amd64-02 RTX 3060 12 GiB (existing)
                         |-- amd64-03 Radeon 8060S 96 GiB
                             |-- amd.com/gpu: 1
                             |-- /var/lib/rancher/k3s (dedicated LV)
                             |-- ollama-amd (ClusterIP:11434, local PVC)
                         +-- existing Prometheus / Grafana / Kubecost
```
Cluster logical CPU count is 76. Memory visible to Kubernetes and dedicated GPU reservation are different resources; they must not be double counted. Existing HA control plane and LAN service assignments were retained. The AMD endpoint is intentionally not LAN-published.

## Source of truth and implementation lineage

### Repository files
28 implementation paths under `infrastructure/k3s-homelab/` (commit terminal report: 1,716 insertions, 33 deletions):
```text
amd-platforms.json
inventory/group_vars/all/kubecost-calibration.yml
inventory/host_vars/amd64-01.yml
inventory/host_vars/amd64-02.yml
inventory/host_vars/amd64-03.yml
inventory/hosts.yml
inventory/ssh_known_hosts
manifests/amd-device-plugin.yml.j2
manifests/ollama-amd.yml.j2
ollama-amd-platforms.json
playbooks/amd-gpu.yml
playbooks/amd-hardware-enablement.yml
playbooks/amd-local-storage.yml
playbooks/amd-worker-release.yml
playbooks/files/gpu-telemetry.py
playbooks/files/gpu-telemetry.service
playbooks/files/gpu-telemetry.timer
playbooks/files/grafana-operations-alerts-prometheusrule.yml
playbooks/files/grafana-operations-dashboard-configmap.yml
playbooks/files/grafana-operations-dashboard-contract.json
playbooks/gpu-telemetry.yml
playbooks/k3s-worker-admission.yml
playbooks/ollama-amd.yml
playbooks/prerequisites.yml
playbooks/tasks/observability.yml
requirements.txt
scripts/validate-grafana-operations-alerts.py
scripts/validate-grafana-operations-dashboard.py
```
### Implementation commit
```text
36b6444c04a3dd166333693ed755d9977e4a9aaa
feat(k3s): admit qualified Strix Halo inference worker
```
Capture HEAD: `36b6444c04a3dd166333693ed755d9977e4a9aaa`. Base: `dd6e3b72f59621e5194c0a3184e89d563ff5ecf5`. Git status clean at capture. The evidence-only package intentionally references the already committed implementation.

### Versioned dependencies
| Component/tool | Version | Source |
|---|---|---|
| K3s | v1.36.2+k3s1 | session observations and locks |
| Ubuntu Server | 24.04.4 | session observations and locks |
| Linux | 7.0.0-44-generic | session observations and locks |
| ROCm qualification | 7.2.1 | session observations and locks |
| Ollama | 0.34.0-rocm | session observations and locks |
| AMD device plugin source tag | 1.31.0.12 | session observations and locks |
| Kubecost chart | 3.2.1 | session observations and locks |
| FinOps agent | v1.0.20 | session observations and locks |
| uv | 0.11.32 | session observations and locks |
| Python | 3.12.4 | session observations and locks |
| ansible-core | 2.18.7 | session observations and locks |
| ansible.posix | 1.6.2 | session observations and locks |
| community.general | 10.3.0 | session observations and locks |
| kubernetes.core | 5.1.0 | session observations and locks |
| kubernetes Python | 36.0.3 | session observations and locks |
| jsonpatch | 1.33 | session observations and locks |

### Controller portability and repository authority
| Item | Evidence |
|---|---|
| Repository dependencies | requirements.txt; controller preflight and image locks |
| Controller bootstrap | existing repository controller toolchain |
| Controller preflight | make controller-core-preflight passed; eight SSH trusts |
| Controller host | Mac mini |
| Execution host | Mac mini and amd64-03 (remote execution) |
| Machine-local state | credential material and kubeconfig remain local; original logs retained locally; no claim of fully reconstructed controller |

- [ ] Clean-controller rebuild verified.
- [x] Deployment configuration committed for the new worker.
- [ ] All manual changes reconciled end-to-end: Helm live/config convergence and BIOS provisioning still require verification.
- [x] Captured tool versions recorded.

### Configuration excerpt
```yaml
node: amd64-03
resource: amd.com/gpu
replicas: 1
namespace: ollama-amd
storageClass: local-path
storageRequest: 1Ti
port: 11434
serviceType: ClusterIP
```
The pinned image digests and exact model digests appear in `runtime-evidence.json`. Source tag and runtime-reported device-plugin build identifier differ; verify provenance before treating those versions as equivalent.

## Prerequisites and assumptions

### Proven prerequisites
- Controller preflight, strict SSH known-host configuration, eight-node K3s inventory, dedicated data filesystem and native GPU device availability (EV-001, EV-002, EV-004).
- Device allocation, pinned ROCm image and local model cache proven by runtime tests (EV-003).

### Assumptions
| Assumption ID | Assumption | Risk if false | Validation plan |
|---|---|---|---|
| ASM-001 | 65 W average whole-system power, 60-month useful life, $1,750 residual | Cost estimate inaccurate | Measure wall power and review depreciation |
| ASM-002 | Local-path capacity is sufficient for intended cache | Disk pressure; PVC size not enforced quota | Verify mount free space and cache growth |
| ASM-003 | Firmware and BIOS state reproducible on replacement | GPU reservation or binding differs | Capture physical console settings and clean rebuild |
| ASM-004 | Short arithmetic errors are not attributable yet | Backend correctness issue could affect workloads | Same model/digest and prompt on CPU and compatible GPU, compare outputs |

## Implementation procedure

### Preparation
Use repository-managed controller environment and inventory. Confirm target host, SSH fingerprint, BIOS UMA reservation, root and data disk layout before modifying only amd64-03. Preserve the established control plane.

### Execution
Historical stage order (not a blind rerun script):
```text
access-baseline.yml -> amd-hardware-enablement.yml -> prerequisites.yml
-> amd-local-storage.yml -> k3s-worker-admission.yml
-> native HIP qualification -> amd-gpu.yml -> Kubernetes HIP job
-> gpu-telemetry.yml -> Grafana and alert contract updates
-> kubecost-calibration-only.yml -> locked Helm values application
-> ollama-amd.yml -> model and persistence tests -> amd-worker-release.yml
```
Host-changing playbooks were limited to amd64-03 when applicable; monitoring parity deliberately covered all GPU nodes. The release requires explicit evidence authorization; do not invoke it merely because a node is Ready.

### Expected change
New worker and GPU scheduled only after staged qualification; old endpoints preserved; shared services converge after release.

### Observed change
Eight Ready nodes; four shared DaemonSets 8/8; native ROCm model inference, persistence and GPU telemetry verified (EV-001, EV-003, EV-004).

### Failed or superseded paths
- Initial kernel 6.8 GPU initialization failed; HWE 7.0.0-44 enabled devices. ROCm 7.1.1 HIP dispatch segfaulted (rc 139), then initial 7.2.1 scalar output was incorrect. Reboot plus changed vector test passed; simultaneous changes prohibit a root-cause claim.
- Earlier inventory anchor and readiness probes failed closed; corrections scoped to new node. Local Ansible adapter initially lacked Python Kubernetes dependency; pinned dependencies installed and preflight passed.
- Fixed-size fluent-bit coverage rule and validator required reconciliation. Corrected node count and dashboard query deduplication, with live result checks.
- Kubecost shell interpolation failed after successful rendering; resumed application succeeded, numerical pricing remains wrong. Two arithmetic checks failed; retained as negative evidence, not treated as backend failure or silently waived.
- Capture ZIP location caused handoff friction; retry without required request failed. Commit helper initially invoked nonexistent root cluster-guardrails target; resumed with known preflight/syntax/dashboard/alert checks. Final implementation commit and capture succeeded. Broader discovered guardrails remain unproven.

## Evidence items

### `EV-001` — Operational worker and shared-service convergence

| Field | Value |
|---|---|
| Classification | `generated-artifact` |
| Supports or contradicts | CLM-001; CLM-002; CLM-005 |
| Collected by | Kalaxy3 operator and repository qualification commands |
| Collected at | 2026-12-03T20:09:00-06:00 (capture boundary; original runtime timestamps retained where supplied) |
| Execution source | Mac mini / Kubernetes / amd64-03 |
| Target | K3s and AMD worker |
| Tool and version | K3s v1.36.2+k3s1; Ollama 0.34.0; see metadata for controller versions |
| Expected result | eight Ready nodes, four shared DaemonSets 8/8, taint removed |
| Actual result | pass |
| Confidence | high for recorded observations, medium for unverified interpretation |
| Sensitive data | internal topology and local account labels; no credential values intended |
| Artifact | candidate.live in runtime-evidence.json under markdown/evidence-artifacts/SAGE-K3-INFERENCE-20261203-001 |

**Command, query, source, or observation**

Captured session output and artifact named above; original source hashes retained in runtime evidence.

**Observed result**

Eight nodes Ready, all four DaemonSets ready=8, qualification_taint_removed=true, dashboard_config_matches=true.

**Interpretation**

Point-in-time state, not cold rebuild or continuous availability.

### `EV-002` — Committed repository and static validation

| Field | Value |
|---|---|
| Classification | `repository-evidence` |
| Supports or contradicts | CLM-001; CLM-002; CLM-008; CLM-009 |
| Collected by | Kalaxy3 operator and repository qualification commands |
| Collected at | 2026-12-03T20:09:00-06:00 (capture boundary; original runtime timestamps retained where supplied) |
| Execution source | Mac mini / Kubernetes / amd64-03 |
| Target | Mac mini checkout |
| Tool and version | K3s v1.36.2+k3s1; Ollama 0.34.0; see metadata for controller versions |
| Expected result | committed implementation and clean capture |
| Actual result | pass |
| Confidence | high for recorded observations, medium for unverified interpretation |
| Sensitive data | internal topology and local account labels; no credential values intended |
| Artifact | repository-evidence.md; supplemental-terminal-excerpts.md; implementation commit under markdown/evidence-artifacts/SAGE-K3-INFERENCE-20261203-001 |

**Command, query, source, or observation**

Captured session output and artifact named above; original source hashes retained in runtime evidence.

**Observed result**

HEAD 36b6444c04a3dd166333693ed755d9977e4a9aaa; clean capture; core preflight and nine syntax checks plus dashboard and alerts passed.

**Interpretation**

Repository lineage exists; complete CI and clean rebuild not established.

### `EV-003` — Model tests and sustained hardware qualification

| Field | Value |
|---|---|
| Classification | `generated-artifact` |
| Supports or contradicts | CLM-002; CLM-003; CLM-004; CLM-006 |
| Collected by | Kalaxy3 operator and repository qualification commands |
| Collected at | 2026-12-03T20:09:00-06:00 (capture boundary; original runtime timestamps retained where supplied) |
| Execution source | Mac mini / Kubernetes / amd64-03 |
| Target | ollama-amd and amd64-03 |
| Tool and version | K3s v1.36.2+k3s1; Ollama 0.34.0; see metadata for controller versions |
| Expected result | literal and lookup correct, full GPU residency and persistence; arithmetic expected 396/2 |
| Actual result | partial |
| Confidence | high for recorded observations, medium for unverified interpretation |
| Sensitive data | internal topology and local account labels; no credential values intended |
| Artifact | runtime-evidence.json; supplemental-terminal-excerpts.md under markdown/evidence-artifacts/SAGE-K3-INFERENCE-20261203-001 |

**Command, query, source, or observation**

Captured session output and artifact named above; original source hashes retained in runtime evidence.

**Observed result**

Qwen 49/49 layers offloaded, both literal/lookup passed. Arithmetic actual totals 416 and 17, expected 396; both remainder 2. 70B 100% GPU at 65,536 allocated context; 1,536 tokens, 305.62 generation seconds, 346.27 wall seconds, 59.70 GiB peak, 62°C, 98.142 W sampled peak. Persistence passed.

**Interpretation**

Capacity and bounded stability supported; arithmetic and populated context not qualified.

### `EV-004` — GPU telemetry and dashboard parity

| Field | Value |
|---|---|
| Classification | `direct-observation` |
| Supports or contradicts | CLM-005 |
| Collected by | Kalaxy3 operator and repository qualification commands |
| Collected at | 2026-12-03T20:09:00-06:00 (capture boundary; original runtime timestamps retained where supplied) |
| Execution source | Mac mini / Kubernetes / amd64-03 |
| Target | Prometheus and Grafana ConfigMap |
| Tool and version | K3s v1.36.2+k3s1; Ollama 0.34.0; see metadata for controller versions |
| Expected result | six GPU sensor series on three devices, eight textfile collectors and 32 dashboard queries |
| Actual result | pass |
| Confidence | high for recorded observations, medium for unverified interpretation |
| Sensitive data | internal topology and local account labels; no credential values intended |
| Artifact | supplemental-terminal-excerpts.md; runtime-evidence.json under markdown/evidence-artifacts/SAGE-K3-INFERENCE-20261203-001 |

**Command, query, source, or observation**

Captured session output and artifact named above; original source hashes retained in runtime evidence.

**Observed result**

GPU capacities 24/12/96 GiB; dashboard contract and live ConfigMap match; eight healthy collectors.

**Interpretation**

GPU memory not pooled; visual rendering and power scope are separate.

### `EV-005` — Cost configuration and negative numerical evidence

| Field | Value |
|---|---|
| Classification | `negative-evidence` |
| Supports or contradicts | CLM-007 |
| Collected by | Kalaxy3 operator and repository qualification commands |
| Collected at | 2026-12-03T20:09:00-06:00 (capture boundary; original runtime timestamps retained where supplied) |
| Execution source | Mac mini / Kubernetes / amd64-03 |
| Target | Kubecost FinOps agent |
| Tool and version | K3s v1.36.2+k3s1; Ollama 0.34.0; see metadata for controller versions |
| Expected result | expected CPU 0.00115492249 USD/core-hour and RAM 0.00022165179 USD/GiB-hour |
| Actual result | fail |
| Confidence | high for recorded observations, medium for unverified interpretation |
| Sensitive data | internal topology and local account labels; no credential values intended |
| Artifact | runtime-evidence.json; terminal-evidence.txt under markdown/evidence-artifacts/SAGE-K3-INFERENCE-20261203-001 |

**Command, query, source, or observation**

Captured session output and artifact named above; original source hashes retained in runtime evidence.

**Observed result**

Configured monthly CPU 0.84309342, RAM 0.16180581, GPU 0, storage 0.00076190; customPricesEnabled true. AMD live CPU 0.031611, RAM 0.004237, total 1.142818622 USD/h.

**Interpretation**

Effective pricing or precedence defect, cause unresolved. No claim of calibrated costs.

### `EV-006` — Failed HIP dispatch and unverified rebuild

| Field | Value |
|---|---|
| Classification | `negative-evidence` |
| Supports or contradicts | CLM-009 |
| Collected by | Kalaxy3 operator and repository qualification commands |
| Collected at | 2026-12-03T20:09:00-06:00 (capture boundary; original runtime timestamps retained where supplied) |
| Execution source | Mac mini / Kubernetes / amd64-03 |
| Target | amd64-03 ROCm and controller |
| Tool and version | K3s v1.36.2+k3s1; Ollama 0.34.0; see metadata for controller versions |
| Expected result | correct compute and independently reproducible deployment |
| Actual result | partial |
| Confidence | high for recorded observations, medium for unverified interpretation |
| Sensitive data | internal topology and local account labels; no credential values intended |
| Artifact | terminal-evidence.txt; supplemental-terminal-excerpts.md under markdown/evidence-artifacts/SAGE-K3-INFERENCE-20261203-001 |

**Command, query, source, or observation**

Captured session output and artifact named above; original source hashes retained in runtime evidence.

**Observed result**

7.1.1 dispatch segfault; first 7.2.1 scalar result wrong; later native vector and Kubernetes job passed. No cold reconstruction performed.

**Interpretation**

Later success does not explain the failed path or certify repeatability.

## Verification and acceptance criteria

| Criterion ID | Requirement | Test or evidence | Expected | Observed | Result |
|---|---|---|---|---|---|
| AC-001 | Ready worker and shared services | EV-001 | 8/8 | 8/8 | pass |
| AC-002 | Native GPU computation | EV-003; EV-006 | correct vector result | later native and Kubernetes vector passed | pass |
| AC-003 | Basic inference outputs | EV-003 | literal and lookup match | both models match | pass |
| AC-004 | Arithmetic | EV-003 | total 396, remainder 2 | 416/2 and 17/2 | fail |
| AC-005 | Full 70B GPU residency | EV-003 | greater than 24 GiB | 40.94 GiB at 4096 context | pass |
| AC-006 | Sustained extended allocation | EV-003 | at least 5 min, sample below 80°C | 346.27 s, 62°C, 65,536 allocated | pass |
| AC-007 | Cache survives replacement | EV-003 | same PVC and model digests | preserved | pass |
| AC-008 | Grafana configuration parity | EV-004 | 32 panels, live config matches | matched | pass |
| AC-009 | Numerical pricing | EV-005 | configured and emitted rates agree | mismatch | fail |
| AC-010 | Cold rebuild | EV-006 | clean controller and reproducible worker | not executed | not-run |
| AC-011 | Populated extended context and visual acceptance | EV-003; EV-004 | test full prompt and view dashboard | allocation/config only | partial |

### Functional verification
```bash
kubectl get nodes
kubectl -n ollama-amd get pod,pvc,svc -o wide
kubectl -n ollama-amd exec deploy/ollama-amd -- ollama list
kubectl -n ollama-amd exec deploy/ollama-amd -- ollama ps
```
Observed: Ready, bound cache, two exact model digests, 100% GPU during loaded inference (EV-001, EV-003).

### Negative verification
Expected: no changes to original NVIDIA workloads during isolated deployment; reported unchanged. Arithmetic and effective pricing failed their checks. No pod restart during sustained qualification; later deliberate pod recreation demonstrated persistence.

## Idempotency and repeatability

### First accepted run
Observed worker admission and subsequent release; successful static checks and clean implementation commit (EV-001, EV-002). The AMD model cache survived deliberate pod recreation (EV-003).

### Steady-state rerun
Not demonstrated for the whole deployment. Repeated inference and repeated validation succeeded within the bounded test. Release and destructive storage preparation are explicitly gated transitions, not unconditional reruns.

### Interpretation
Repository ownership is necessary but not sufficient to claim idempotent cold reprovisioning. Validate controller dependencies, hardware state, mount ordering, Helm effective state and admission/release sequencing before claiming repeatability.

## Security, privacy, and evidence handling

### Security controls
- Repository SSH host checking, explicit host selection, qualification taint and bounded device plugin; workload consumes the extended resource rather than manual host device passthrough.
- AMD Ollama remains ClusterIP; no direct LAN or Internet ingress introduced. Existing API authorization model unchanged. Model endpoint requires separate review before broader exposure.
- OCI images pinned by SHA-256. Local kubeconfig and signing material are not included.

### Sensitive material excluded
No private keys, tokens, passwords, Kubernetes Secret contents or kubeconfig are intentionally packaged. Internal hostnames, LAN addresses and account label remain useful for operational evidence; repository visibility must be reviewed by the owner.

### Redactions and omissions
Curated capture preserved verbatim, selected earlier terminal excerpts only; full original logs remain with operator and their supplied hashes. Do not infer that original raw logs were all scanned.

### Residual security risk
Initial SSH fingerprint not independently checked at physical console; validate out of band. Privileged device-plugin access and unauthenticated internal model API require existing cluster trust boundary. Do not expose without reviewed controls.

## Reliability, recovery, rollback, and rebuild

### Failure modes
| Failure mode | Detection | Impact | Recovery |
|---|---|---|---|
| GPU driver/runtime fault | kernel log, HIP mismatch, runner error | inference unavailable or incorrect | isolate node; compare locked kernel and images; rerun native and pod tests |
| Dedicated mount absent | mountpoint check / systemd assertion | agent startup blocked | restore expected UUID mount; do not write to root fallback |
| Cache deleted | PVC/PV or digest mismatch | model redownload | recover only from verified model source and recheck digest |
| Thermal guard breach | sampled temperature >=80°C | qualification stops additional requests | unload model, inspect cooling, verify idle recovery |
| Cost mismatch | expected vs emitted unit rates | inaccurate reports | keep separate defect; inspect effective agent pricing, no speculative restart |

### Rollback
Proposed operator-controlled rollback, not previously exercised: stop routing new AMD work and scale the isolated AMD deployment to zero, preserving PVC. Cordon amd64-03 and review active pods before any drain. Reapply the specific qualification taint only if required by approved recovery plan. Restore changed shared monitoring via reviewed repository rollback; do not revert unrelated work, delete PVC or remove the data LV automatically. Preserve existing NVIDIA endpoints and HA control plane. Verify eight-node state or explicitly record planned degraded capacity.

### Rebuild procedure
1. Reconcile clean controller checkout and dependency preflight; verify BIOS, SSH host key and disk identities physically.
2. Follow repository stages listed above, starting with the worker-only preparation and dedicated filesystem. Use pinned images, native HIP and Kubernetes allocation checks before releasing taint.
3. Restore only reproducible model cache, check exact model digests, run inference, monitor thermals, validate shared-service convergence and evidence gates.

### Data durability and backup impact
Local-path has Delete reclaim policy and no replication; a 1 TiB request is not a hard quota. Pod recreation preserves PVC but node or disk loss does not. Cached models are replaceable by digest; no authoritative SAGE data should be placed there. Recovery time and point objectives not measured.

## Operational considerations and observability

### Health signals
- Ready nodes, AMD allocatable resource, DaemonSet readiness, local data mount and PVC state.
- `kalaxy3_gpu_memory_total_bytes`, `kalaxy3_gpu_memory_used_bytes`, `kalaxy3_gpu_utilization_ratio`, `kalaxy3_gpu_temperature_celsius`, `kalaxy3_gpu_power_watts`, `kalaxy3_gpu_clock_hertz`, `kalaxy3_gpu_sample_timestamp_seconds`.
- Grafana operations dashboard UID `kalaxy3-operations`; dynamic Fluent Bit coverage ratio. Kubecost numerical rate mismatch is a separate alert-worthy finding.

### Routine verification
Use existing Grafana dashboard and Prometheus with sample freshness filters; compare device/node labels and capacity. Check model digest, pod restarts, kernel faults and local mount free space.

### Capacity, performance, cost, and sustainability
- **Capacity:** 132 GiB aggregate non-pooled across GPUs, 96 GiB single AMD reservation; proven workload peak 59.70 GiB. 65,536 context allocated, not filled.
- **Performance:** Qwen short API samples 75–78 tok/s, 70B sustained 5.03 tok/s; different architectures and short sample methodology prevent apples-to-apples comparison.
- **Cost:** purchase $3,499.99; provisional $1,750 residual, 60 months and 65 W at $0.16/kWh, 730 h/month imply about $36.76/month host ownership estimate. Integrated GPU and NVMe already in host price; no separate GPU depreciation charged. Blended policy retained; AMD emitted $1.142818622/h is not calibrated.
- **Sustainability/power:** idle GPU samples about 5–6 W, load mostly about 85 W, peak 98.142 W driver-reported; not wall power. Peak temperature 62°C within five-minute-plus bounded run, not equilibrium.

## Known limitations, evidence gaps, and risks

| ID | Type | Description | Impact | Owner | Due or trigger |
|---|---|---|---|---|---|
| GAP-001 | evidence-gap | work_started_at not-captured; commit/capture minute only; original complete source logs not packaged | exact chronology and independent replay limited | operator | before audit acceptance |
| GAP-002 | risk | both models fail arithmetic; cause unresolved | model/backend confidence bounded | inference owner | before correctness-sensitive workloads |
| GAP-003 | limitation | allocated 65,536 context, not populated; full 96 GiB not exercised | upper capacity/quality unproven | inference owner | before larger context workloads |
| GAP-004 | technical-debt | Kubecost ConfigMap vs effective rates mismatch | financial reporting unreliable | FinOps owner | separate remediation |
| GAP-005 | evidence-gap | visual Grafana acceptance pending | presentation unverified | operator | dashboard review |
| GAP-006 | evidence-gap | cold reprovisioning, clean-controller dependency reproduction and full discovered guardrails unverified | repeatability not proven | infrastructure owner | before rebuild/acceptance |
| GAP-007 | risk | whole-system power estimate provisional; NVMe secondary sensor constant | cost and thermal evidence incomplete | operator | wall power and sensor verification |
| GAP-008 | evidence-gap | AMD device-plugin source tag versus internal build discrepancy; original fingerprint not console-verified | provenance and trust caveats | infrastructure owner | before next upgrade |
| GAP-009 | technical-debt | architecture, IP plan, deployment order and other current documentation not in captured bundle; no direct edits to those sources | existing docs may still describe seven nodes or old GPU capacity | documentation owner | reconcile before declaring corpus convergence |
| GAP-010 | evidence-gap | evidence publisher, remote feature branch, PR, merge, documentation and independent retrieval on Mac Pro not yet verified | knowledge convergence incomplete | architecture | after canonical publication |
| GAP-011 | risk | node-exporter live textfile patch versus next Helm render, staged dashboard contract discrepancy, transitive controller locks | potential drift after reapply | infrastructure owner | next reconciliation |
| GAP-012 | evidence-gap | original capture request reconstructed, not literal historical request; reviewer pending | formal review not complete | architecture | reviewer acceptance |
| GAP-013 | limitation | local-path cache not replicated or quota enforced | model availability during disk failure | inference owner | before durable data use |

## Troubleshooting

### GPU visible but inference fails
**Meaning:** device discovery alone is insufficient. **Checks:** verify kernel logs, locked ROCm versions, HIP dispatch, device plugin resource and actual model residency. **Recovery:** isolate and compare against known-good 7.2.1 vector test; do not assume a workaround or change drivers without evidence.

### Pricing values installed but wrong in metrics
**Meaning:** configured versus effective pricing discrepancy. **Checks:** compare pricing-configs, agent identity, emitted rates, expected monthly-to-hourly conversion. **Recovery:** separate bounded investigation; no speculative global restart.

### Publication branch absent
The captured publisher fetches the declared remote branch before committing evidence. If the feature branch has not been initialized remotely, establish it via an explicitly authorized non-force branch push before using the canonical publisher. No merge is implied.

## Freshness, revalidation, and supersession

### Revalidate when
Kernel, firmware, ROCm, Ollama, device plugin, model digest, context defaults, GPU reservation, hardware swap, controller lock, mount, storage class, topology, telemetry rules, accounting rates or shared service configuration change; also when a regression or contradictory evidence appears.

### Scheduled review
Event-based: PR review, upgrade, rebuild, pricing remediation, and independent SAGE retrieval. No periodic job claimed.

### Supersession rule
Preserve this ID and record; set superseded and populate superseded_by only after replacement evidence is reviewed. Preserve failed paths and claims still supported.

## Final completion checklist and reviewer acceptance

### Governance
- [x] Schema 1.2 metadata and record lineage prepared.
- [x] Claims scoped and source hashes preserved.
- [ ] Evidence ID uniqueness and complete repository-side validation confirmed.
- [ ] Reviewer approval, publication and independent discovery confirmed.

### Evidence
- [x] Observed and expected results separated, failed paths preserved.
- [x] Model digests, capacity and sustained performance recorded.
- [ ] Cold rebuild, arithmetic and populated context qualified.

### Safety and operations
- [x] Rollback and recovery implications documented as proposed.
- [ ] Physical SSH trust, full controller portability, effective pricing, dashboard rendering and corpus reconciliation verified.

### Review acceptance
| Role | Name | Decision | Date | Notes |
|---|---|---|---|---|
| Owner | Kalaxy3 architecture | pending | pending | Operational release observed; formal package approval not inferred |
| Reviewer | pending | pending | pending | No independent review claimed |

## Git review and publication

Use the canonical repository publisher from the declared feature branch:
```bash
cd ~/dvlp/Kalaxy3
python3 scripts/sage/sage-publish.py check ~/Downloads/kalaxy3-amd-evidence-package.zip
python3 scripts/sage/sage-publish.py publish ~/Downloads/kalaxy3-amd-evidence-package.zip --push
```
Implementation already committed; evidence-only package. The publisher requires an existing remote feature branch. No main merge, independent review or promotion is implied.

## Appendices and raw artifacts

### Artifact inventory
| Artifact | Path | SHA-256 | Contains sensitive data | Retention |
|---|---|---|---|---|
| terminal-evidence.txt | `markdown/evidence-artifacts/SAGE-K3-INFERENCE-20261203-001/terminal-evidence.txt` | `f7022244afa2f2158b716f6f5c91ba4ccb75b8e429b6928fff0813f5f0664d18` | internal topology/metadata; no credential values intended | preserve with evidence |
| repository-evidence.md | `markdown/evidence-artifacts/SAGE-K3-INFERENCE-20261203-001/repository-evidence.md` | `c1ec07776966b208c6dfa6923459601a01d8f868e323bb5ffddfde10438342d9` | internal topology/metadata; no credential values intended | preserve with evidence |
| generation-brief.md | `markdown/evidence-artifacts/SAGE-K3-INFERENCE-20261203-001/generation-brief.md` | `c4dd6c96d95105d1f14d06450c5167e5fe88a4b795be8b7e10dbce670a83052e` | internal topology/metadata; no credential values intended | preserve with evidence |
| input-bundle-manifest.json | `markdown/evidence-artifacts/SAGE-K3-INFERENCE-20261203-001/input-bundle-manifest.json` | `1b04d232230822bc96c99f77d30e0687ea5a3c84bca29031845125b34116db61` | internal topology/metadata; no credential values intended | preserve with evidence |
| source-input-bundle.sha256.txt | `markdown/evidence-artifacts/SAGE-K3-INFERENCE-20261203-001/source-input-bundle.sha256.txt` | `5e56a0e6b1305188c85f22984c86ffa8b351be0ece06100586abcc57958c92e5` | internal topology/metadata; no credential values intended | preserve with evidence |
| supplemental-terminal-excerpts.md | `markdown/evidence-artifacts/SAGE-K3-INFERENCE-20261203-001/supplemental-terminal-excerpts.md` | `18510f6c30046038ba22a42eda429c10c2ab26ec1847f61efb707ce160da3694` | internal topology/metadata; no credential values intended | preserve with evidence |
| runtime-evidence.json | `markdown/evidence-artifacts/SAGE-K3-INFERENCE-20261203-001/runtime-evidence.json` | `413de82513e9dab17f88940a94e7aee2150079e09be64ddece4227a2ea1e1a45` | internal topology/metadata; no credential values intended | preserve with evidence |

### Additional notes
The captured objective is preserved verbatim in generation-brief.md; it is explicitly a reconstructed objective. Input bundle hashes identify the captured authority files; they do not establish that all original local logs were included. Runtime evidence JSON is parsed from the curated terminal artifact, not a new test. Supplemental excerpts derive from earlier supplied session output. Canonical source docs are not present; the new record supplies discoverable facts but does not silently rewrite prior documentation. Independent Mac Pro retrieval remains an acceptance checkpoint.

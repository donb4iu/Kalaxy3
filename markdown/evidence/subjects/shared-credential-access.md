# Shared credential access — first consumer MinIO

Objective: use existing Kubernetes controller identity, OpenBao KV v2 and
Kubernetes authentication, without password prompts for routine MinIO deployment.
SAGE records observations; RACI retains disposition.

## Observed baseline, 2026-12-31

- PR #100 native MinIO TLS merged; PR #101 version lock correction merged,
  baseline a77a3d93. Runtime migration not performed at that baseline.
- Live Secret and all five MinIO container credentials matched. Inventory
  credential mismatch stopped deployment before outage.
- OpenBao applications KV v2: MinIO root version 1, no rotation. Encrypted
  off-host snapshot 1f393036291ba92404d1bdd50cd6315b041443df69ea1467fcbd08bb37f7a8d4.
- Scoped credential access qualified: read exact record, unrelated read and
  administrative read denied, write authority absent, token revoked.
  Encrypted snapshot 04fb9304c620220324238c286a15d1d0d23ed9bc18f7cf0c8c585307c66a2344.
- OpenBao image digest ba4b133eb9586630024e71a617e66f37f29cc3534cdd46a6233e098ceded8dc9,
  observed amd64-01; ClusterIP service sage-openbao in sage-trust. DNS
  service selector k8s-app=kube-dns.
- No reader adapter runtime claim until verify succeeds.

## Recovery

Restore Kubernetes, OpenBao and its verified transport CA, and the encrypted
Raft snapshot. Reconcile the policy and Kubernetes auth role from
infrastructure/k3s-homelab/playbooks/files/minio-credential-access.json
using the established administrative custody ceremony if missing. Refuse
conflicting roles or credential records, never rotate on mismatch.

Run playbooks/phases/phase-minio-credential-access.yml to restore the
namespace, service account, public TLS pin and narrow network policies.
Then run the existing MinIO phase. On an existing cluster, verify the
OpenBao value exactly matches the existing Secret before deployment.
No plaintext credential or private key belongs in Git, evidence, command
arguments, Pod spec or logs. The reader Pod is bounded and removed.

The controller remains a trusted Kubernetes operator. Namespace permissions
to create Pods using the service account must remain appropriately restricted;
the OpenBao role does not make a cluster administrator unprivileged.
No permanent workload, new ingress, CA, provider or server-side scheduler.
The Pod requests 10m CPU/32 MiB memory during retrieval only; runtime cost
and recovery/renewal tests are not claimed.

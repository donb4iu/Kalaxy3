# SAGE reviewer credential custody

The Dec 31 MinIO passwordless reader qualified against live OpenBao and
Kubernetes. Reuse its bounded Pod and verified transport CA for the SAGE
reviewer, with a separate namespace and identity. OpenBao KV v2 record
`applications/sage/openwebui-review` holds the existing authorized
OpenWebUI API key. The role `kalaxy3-sage-review-credential-reader` has
read authority on this one record, no default policy and a 300s maximum
token lifetime. OpenWebUI model access itself remains governed by the
existing API key owner's permissions; a dedicated least-privileged key
is preferred. No key rotation or OpenWebUI settings change is performed.

The routine adapter uses the existing Kubernetes controller identity,
an ephemeral Pod, and the existing verified HTTPS endpoint
`https://openwebui.kalaxy3.home.arpa/ollama/api/chat/2` (amd64-03,
Radeon 8060S, qwen3.5:122b). No controller tunnel, standing process,
new ingress, new CA or secret appears in Git. The bootstrap uses existing
encrypted administrative custody and off-host Raft snapshots. Restore
the OpenBao snapshot and reconcile the Ansible phase before invoking
the reviewer. A separate role prevents MinIO access from implying
reviewer access. The cluster operator remains trusted to create Pods.

Record non-secret custody receipt and live qualification after execution.
The SAGE review is evidence, not release approval. The source adapter
does not claim automated key rotation, approval, or restore qualification.

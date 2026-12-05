# Kalaxy3 K3s Architecture

## Documentation access — current architecture and historical context

**Evidence as of December 4, 2026.** Kalaxy3 was a rebuild, not an in-place migration of a running Kalaxy2 cluster. The Architect confirmed that Kalaxy2's dedicated MetalLB-backed nginx service provided local documentation access before Cloudflare was available. The service is absent from the observed Kalaxy3 inventory; it was probably not rebuilt, but no explicit retirement decision or contemporaneous migration baseline has been recovered. Older references to that local access mechanism are historical, not current deployment instructions. The old `kalaxy3.io` name did not resolve from the MacBook Pro on December 4; the original address and mapping remain unverified. No requirement to recreate that endpoint has been established.

Current documentation delivery uses two paths from canonical Markdown and MkDocs:

- Public static publication: [GitHub Pages](https://donb4iu.github.io/docs/Kalaxy3/).
- Protected SAGE experience: [sage.donb4iu.com](https://sage.donb4iu.com/) through Cloudflare Access and Tunnel, shared Traefik ingress (`192.168.2.20`), and `documentation/sage-experience` (ClusterIP `10.43.3.126:80`). Two nginx replicas were Ready on `amd64-01` and `amd64-03`; no dedicated documentation LoadBalancer or `kalaxy3.io` standard Ingress was observed.

PR #66 corrected the protected-main publication workflow; PR #67 resolved the existing overlapping ConfigMap mount failure. The deployed image remains the immutable artifact promoted by workflow #380 from stage #377, not a rebuild of PR #67. The operator verified access to a protected standards page. Current GitHub Pages content freshness and independent editorial review remain outstanding.

See [documentation access architecture reconciliation evidence](../../operations/kalaxy3-documentation-access-architecture-reconciliation-evidence.md) for the historical clarification, runtime evidence, source revisions and limitations. This subsection supersedes older local documentation access instructions for the observed Kalaxy3 cluster; it does not establish the freshness of the rest of this architecture page.

## Initial topology

```text
Mac Mini (.8)                 NFS server (.7)
Ansible controller            /export/nfs-hdd
                              /export/nfs-ssd
        |                            |
        +------------ LAN 192.168.2.0/24 ------------+
                                                      |
       +---------------- K3s cluster -----------------+
       |                                               |
       | .51 server + etcd       .54 agent             |
       | .52 server + etcd       .55 agent             |
       | .53 server + etcd                             |
       +-----------------------------------------------+

MetalLB pool: 192.168.2.20-192.168.2.49
Traefik:      192.168.2.20
Headlamp:     192.168.2.22
MinIO API:    192.168.2.23
MinIO UI:     192.168.2.24
```

## Design principles

1. Three server nodes provide an odd embedded-etcd quorum.
2. Two Pi agents host ordinary workloads without expanding etcd unnecessarily.
3. K3s ServiceLB is disabled; MetalLB owns LAN-facing service addresses.
4. Traefik is the only ingress controller initially.
5. Shared persistent volumes use the two NFS storage classes.
6. MinIO uses the five local HDD mounts and does not use NFS.
7. Management applications remain LAN-only until Cloudflare Tunnel and Access are configured.
8. Intel nodes can join later without rebuilding the cluster.

## Workload placement

### Raspberry Pi phase

Suitable workloads include DNS, ingress, metrics, dashboards, lightweight services,
MinIO, and infrastructure controllers.

### Intel phase

Prefer Intel nodes for PostgreSQL, OpenSearch, vector databases, build workloads,
GPU operators, LLM inference, and high-cardinality observability workloads.

## Storage policy

| Storage class | Intended use |
|---|---|
| `nfs-ssd` | Prometheus, Grafana, databases requiring shared persistent storage |
| `nfs-hdd` | backups, archives, logs, large shared datasets |
| `minio-local` | MinIO only |
| `local-path` | disposable data and temporary experiments |

## Failure domains

Embedded etcd tolerates the loss of one of the three server nodes. MinIO tolerance
depends on the final server/drive layout and must be tested before important data is
stored. NFS remains a separate single-server dependency and therefore needs its own
backup and recovery plan.

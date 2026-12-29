# Kalaxy3 K3s Homelab

Phased Ansible deployment for five Raspberry Pi 4 nodes with future Intel expansion.

## Topology

- K3s servers: `192.168.2.51-53`
- K3s agents: `192.168.2.54-55`
- Future Intel agents: `192.168.2.61-63`
- NFS server: `192.168.2.7`
- MetalLB pool: `192.168.2.20-49`

## Safe starting point

```bash
make install
make syntax
make phase-0
```

Phase 0 performs a non-modifying site survey and writes local reports under
`artifacts/site-survey/`. Review `markdown/Infrastructure/K3s_Homelab/Runbooks/Phase_00_Site_Survey.md` before running
Phase 1.

## Phases

```bash
make phase-1
make validate-1
make phase-2
make validate-2
make phase-3
make validate-3
make phase-4
make validate-4
make phase-5
make validate-5
make phase-6
make validate-6
```

Phase 7 is an explicit security, DNS, TLS, backup, and Cloudflare design gate. Phase 8
adds future Intel nodes.

## Documentation

- `markdown/Infrastructure/K3s_Homelab/01_Architecture.md`
- `markdown/Infrastructure/K3s_Homelab/02_IP_Address_Plan.md`
- `markdown/Infrastructure/K3s_Homelab/03_Deployment_Order.md`
- `markdown/Infrastructure/K3s_Homelab/Architecture_Decisions/`
- `markdown/Infrastructure/K3s_Homelab/Runbooks/`
- `markdown/Infrastructure/K3s_Homelab/04_Phased_Deployment.md`
- `markdown/Infrastructure/K3s_Homelab/Phase_Notes.md`

Never expose management services using router port forwarding. Do not commit
kubeconfigs, plaintext secrets, Vault passwords, Cloudflare credentials, or generated
site-survey reports.

## Shared TLS certificate lifecycle foundation

The certificate-management phase is an explicit, independent deployment
boundary; it is not called by the existing all-phases playbook. It installs
cert-manager and its certificate APIs without configuring any service
certificate, CA, issuer, private key, or ingress change. The webhook's own
internal serving certificates are controller infrastructure, not a Kalaxy3
service trust anchor.

The locked chart is an upstream signed OCI artifact. Qualification verifies
its provenance, records the exact archive SHA-256 in the existing chart lock,
and renders the monitored configuration for Kubernetes 1.36. The Ansible
phase downloads the exact archived chart and verifies its SHA-256 before
installing. This digest authenticates chart bytes, not separate image digests.
The values assign one replica per controller component and resource requests
for incremental observability and cost assessment. Production availability
and capacity are not claimed.

After separately authorized runtime acceptance, recovery order is:

1. Restore the K3s cluster and the existing observability platform with their
   repository phases. Recover OpenBao using its existing protected recovery
   materials, not a new trust identity.
2. Run `make shared-tls-deploy` from this directory, at the admitted source.
   The deployment waits for the cert-manager workloads and certificate APIs.
   Prometheus ServiceMonitor and alert rules are reconciled declaratively.
3. Once the separately governed PKI contribution exists, restore its
   protected CA identity and constrained namespace-specific issuer roles
   before restoring CA bundles or Certificate resources. Never substitute a
   newly generated root for the original root during routine recovery.
4. Restore the admitted service-specific TLS consumers in dependency order.
   Verify chain, hostname, expiration, renewal, trust propagation, and
   Prometheus scrape and rule evaluation before accepting them.
5. Keep protected recovery material, secrets and private evidence outside
   public Git. Only the nonsecret desired state and approved public trust
   material may be versioned.

OpenBao service transport is already observed as HTTPS; no PKI mount or CA
custody has been qualified. The cert-manager installation must not replace
OpenBao's existing service trust or SAGE signing identities. A later
separate, narrowly authorized PKI contribution must establish the issuing CA,
certificate policy, short-lived Kubernetes authentication, per-namespace
issuers, trust distribution, encrypted recovery materials and restoration
order. MinIO is the first intended service consumer; its existing endpoints
are unchanged.

Do not delete certificate CRDs or signing state as a recovery action.
Chart reconciliation and restoration are governed independently from
certificate reissuance. Certificate alerts are dormant until applicable
Certificate resources exist; their configuration is not proof of live
metric ingestion. No timed disaster-recovery drill or RTO/RPO claim is
required for this nonproduction environment.

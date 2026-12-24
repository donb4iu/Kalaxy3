# Longhorn NFS Backup and Recovery

## Operational context

Date: 2026-12-24

Classification: Break-glass operational hygiene.

Status: Implementation candidate; activation pending.

NVIDIA telemetry failed on amd64-01 and amd64-02
following a driver update requiring rolling reboots.

Maintenance preflight identified eleven healthy Longhorn
volumes with two replicas each, but no configured
independent Longhorn backup target.

The operator authorized implementation of routine backup
protection using existing infrastructure.

## Architecture

- Existing external NFS fileserver: 192.168.2.7.
- Backup directory: /export/nfs-hdd/longhorn-backups.
- Available HDD capacity at qualification: 5.7 TB.
- Nine persistent application volumes protected.
- Two downloadable Ollama model volumes excluded.
- Daily incremental backups.
- Seven retained backups per protected volume.
- Backup concurrency: one.

## Observed qualification evidence

- Eight Kubernetes nodes Ready.
- Eleven Longhorn volumes healthy.
- Twenty-two Longhorn replicas running.
- One replica per volume on each NVIDIA node.
- Longhorn v1beta2 backup APIs available.
- External NFS backup directory created.
- NFS write qualification passed on both storage nodes.

## Implementation

Ansible playbook:

infrastructure/k3s-homelab/playbooks/longhorn-backup.yml

The external NFS directory is a documented prerequisite.

## Outstanding qualification

- Ansible syntax and runtime validation.
- Backup target availability.
- Protected volume membership.
- Initial successful backups.
- Isolated restore qualification.
- OpenBao application-level recovery qualification.
- Rebuild procedure integration.
- SAGE evidence ingestion confirmation.
- Rolling NVIDIA maintenance.

## Known limitations

The existing NFS exports permit unrestricted clients
and no_root_squash. This is a pre-existing security
condition, not remediated by this contribution.

Backups remain on premises and do not provide
off-site disaster recovery.

Independent audit and automated Historian participation
have not been demonstrated for this maintenance activity.

## Runtime qualification — 2026-12-24

Status: PASS — backup and filesystem-level restoration.

- Ansible syntax check and dry run passed.
- Runtime activation: ok=5, changed=3, failed=0.
- External NFS backup target available.
- Nine protected volumes assigned to the recurring backup group.
- Daily backup schedule: 08:00 UTC.
- Retention: seven backups per volume.
- Concurrency: one.
- Initial backup job: kalaxy3-initial-backup-20261224.
- Initial backup duration: 43 minutes.
- Completed backups: 9/9.
- Failed backups: zero.

### Restore qualification

- Source: backup-1fbc5f26802b477f.
- Temporary volume: 1 GiB, one replica.
- Restored filesystem mounted read-only.
- Validation result: RESTORE_READ_VALIDATION_PASS.
- Temporary namespace, StorageClass and volume removed.
- All 11 production volumes remain attached and healthy.

### Infrastructure defect discovered

Kubernetes scheduled the initial restore validator on amd64-03,
where the Longhorn CSI driver is not registered.

The validator was recreated on amd64-01 and passed.
No production scheduling configuration was modified.

Follow-up: qualify CSI topology and workload placement controls
to prevent scheduling Longhorn consumers onto unsupported nodes.

### Remaining qualifications

- First unattended scheduled backup.
- Application-level recovery, particularly OpenBao.
- Recovery procedure integration into platform rebuild.
- SAGE evidence ingestion and indexing.
- NFS export access hardening.

Backup and filesystem-level restore qualification is sufficient
for the immediate rolling NVIDIA maintenance objective.

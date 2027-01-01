# Private evidence technical identities
Source implementation, not a live custody or audit receipt.

The existing PR103 policies are reused as-is. Two distinct MinIO users
and two OpenBao KV v2 records are reconciled by the repository-owned
controller script. No credential is accepted on the command line, echoed,
placed in a Kubernetes Secret, or stored in Git. The administrative SDK
uses the existing MinIO root reader only during authorized provisioning.
The pinned administrative SDK requirements are in
`infrastructure/k3s-homelab/scripts/requirements-private-evidence-admin.txt`.

## Recovery and activation
Recover the existing MinIO volumes, shared TLS trust, and protected
OpenBao state before reconciling identities. The existing encrypted
OpenBao recovery key requires a human-held passphrase; the privileged
one-time step intentionally runs from a terminal, not an unattended
Ansible command that could mishandle the passphrase. Preserve the
previously qualified `kalaxy3-service-pki-foundation-v2` source archive
with encrypted controller-recovery materials: the script verifies its
three administrative helper digests before reuse. That archive remains
a recovery dependency outside the repository; it must not be confused
with the secret recovery bundle itself.

Following separate activation approval, invoke the repository-owned
`private-evidence-identities.py --activate technical-identities` with
the verified service CA, existing approved storage destination candidate
and digest, and a new owner-controlled output outside Git. The helper
takes an encrypted off-host snapshot before mutation and another after
the KV records exist, before creating users. Existing records are
retained; an existing MinIO user without a matching KV record or any
conflicting policy/group requires administrative reconciliation, not
rotation or overwrite. A compatible rerun restores absent users using
their existing custody records. The Ansible phase
`phase-private-evidence-identities.yml` verifies IAM scopes after the
privileged step and on recovery without creating credentials.

## Boundaries
This increment qualifies technical identity creation and versioned
canary reads only. It does not authorize routine retrieval from OpenBao:
separately scoped workload identity and negative access validation,
independent Auditor administration, object data backup, and attestation
remain outstanding. No package upload or live signing is authorized.
The controller can administer both roles; technical separation is not an
independent human custody assertion. No DR drill required.

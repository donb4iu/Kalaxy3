# Passwordless private evidence workload access

Source implementation only. PR104 has established separate MinIO users
and protected KV records; this increment reuses those identities and
never creates or rotates their credentials. The existing Reviewer
Kubernetes reader pattern is adapted to separate dedicated namespaces,
service accounts, OpenBao Kubernetes auth bindings, exact KV read-only
ACLs, projected audience-bound JWTs, public CA pins and restricted network
policies. Routine recovery-key unlock is unnecessary.

## Activation and recovery

After separately authorized activation, run the repository-owned
`private-evidence-access.py configure --output <new-private-receipt>`
in an interactive terminal using the existing controller SDK. Restore
the same verified OpenBao trust and encrypted custody snapshot first
on recovery. The existing pinned PKI recovery helper remains an
external dependency; the privileged process verifies its qualified bytes
and uses the existing encrypted off-host snapshot procedures. It creates
only missing policy/role bindings, refusing conflicting readback.
Run Ansible `phase-private-evidence-access.yml` with
`private_evidence_access_activate=scoped-readers` and the existing
private SDK Python path. The phase reconciles public reader resources only;
no private credentials are created or copied to Kubernetes Secrets.
Both controller phases explicitly disable inventory-level privilege escalation.

Use the same SDK Python and `private-evidence-access.py profiles --output
<new-private-config>` to generate an owner-only credential-free AWS config
outside Git containing both dedicated credential-process profiles. Use
`AWS_CONFIG_FILE` pointing at that config, `AWS_SHARED_CREDENTIALS_FILE`
pointing at `/dev/null`, and `AWS_CA_BUNDLE` pointing at the qualified
MinIO CA. The existing PR93 CLI accepts the profile names
`sage-private-evidence-writer` and `sage-private-evidence-auditor`.
The process returns credentials only through noninteractive captured
SDK stdout; never run or redirect its credential subcommand manually.
The controller with privileges to run pods in both namespaces can obtain
both credentials; technical namespace and policy separation is not proof
of independent human administration. That boundary remains open.

The `qualify` mode requires the exact destination JSON and SHA-256,
exact generated profile file, verified CA and new private output path.
It reuses PR93 positive versioned canary and anonymous denial checks.
Each OpenBao read proves HTTP 403 on the other role, root, Reviewer and
auth-admin paths before reading its authorized record. S3 negative
tests require explicit denial for Auditor package writes and writer
outside-package writes. They attempt conditional writes of non-sensitive
synthetic data to unique keys: if a policy is wrong, a retained synthetic
object may remain and qualification fails. No existing object is
overwritten or deleted. No private package upload, live signing or
publication is included. This is not a positive writer upload test or
a disaster recovery drill. Independent Auditor custody and protected
object-data backups remain distinct responsibilities.

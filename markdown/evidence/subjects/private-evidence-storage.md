# Protected private evidence storage

This is an implementation source increment, not an activation receipt.
The approved destination is the dedicated `sage-private-evidence` bucket
on the existing HTTPS MinIO endpoint. Object Lock is enabled at creation
and default retention is 365 days in Governance mode. The fixed
non-sensitive qualification canary is version-bound. PR93 remains the
canonical evidence-custody contract.

## Provisioning and recovery

Use the controller-only existing PR93 SDK pin
`scripts/sage/requirements-private-evidence.txt` (boto3 1.40.45) in an
operator-managed private SDK environment. The Ansible
`playbooks/phases/phase-private-evidence-storage.yml` invokes the
bounded administration helper and existing scoped OpenBao reader.
No routine role receives root credentials. The prior qualified public
service CA must match live trust; TLS verification is mandatory.
No private package is uploaded. The generated destination JSON is a
candidate, not its separate digest approval.

On recovery, restore the shared TLS trust and existing OpenBao encrypted
off-host recovery material using the documented controller procedures.
Restore MinIO and its existing storage volumes before reconciling the
dedicated bucket. Re-run the Ansible phase only against that verified
endpoint and with a new private output path. A compatible bucket is
read back, never recreated; conflicting policy or retention fails
closed. If initial creation succeeded but retention setup failed,
administratively reconcile that exact bucket under a separate reviewed
operation; do not delete and recreate it. Preserve the original
bucket/object metadata, exact version identifiers, and retention dates.
The original package and receipt must remain independently available
until protected backups are established and recovery sources documented.
Distributed disks do not constitute an off-cluster backup.

## Role policy design

The separate writer and Auditor IAM policy JSON files are intent only until
independent identity administration, credential custody and live access
qualification are completed. No user or access key is generated or attached
by the storage phase. Writer creation is conditional in the PR93 client;
the writer policy alone does not guarantee conditional writes. Auditor
access is version-specific, without write, delete, or administration.
Neither role receives retention bypass or policy mutation authority.

The next separate infrastructure increment must establish independently
controlled OpenBao role-specific credentials, apply and qualify the IAM
policies, verify cross-role and anonymous denial, document protected
data backups and recovery, and reconcile the approved Auditor controller.
Authenticated storage readback is not independent custody or audit
acceptance. No signing, publication, or disaster-recovery drill is
authorized by this source increment.

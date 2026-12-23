---
title: Kalaxy3 SAGE Evidence Generation and Git Publication Process
project: Kalaxy3
record_type: governance-standard
schema_version: "1.2"
status: proposed
created_at: 2026-07-25T17:00:00-05:00
updated_at: 2026-07-26T13:56:37-05:00
valid_as_of: 2026-07-25
owner: Kalaxy3 architecture
standard_path: markdown/standards/kalaxy3-sage-evidence-publication-process.md
record_standard: markdown/standards/kalaxy3-sage-evidence-record-standard.md
metadata_contract: markdown/standards/sage-evidence-metadata-contract-v1.2.json
record_template: markdown/templates/sage-evidence-record-template.md
manifest_template: markdown/templates/sage-evidence-package-manifest-template.json
publisher: scripts/sage/sage-publish.py
indexer: scripts/sage/sage-index.py
legacy_registry: markdown/evidence/legacy-record-registry.json
---

# Kalaxy3 SAGE Evidence Generation and Git Publication Process

## Purpose

This process makes working-session evidence publication deterministic while
preserving all historical evidence. The generator creates one package. The
repository publisher validates, commits, resolves lineage, reconciles current
and legacy evidence, generates navigation, and optionally pushes.

```text
working session
  -> schema 1.2 package
  -> package validation
  -> implementation commit
  -> evidence installation and SHA resolution
  -> current + legacy evidence reconciliation
  -> catalog and migration views
  -> evidence commit
  -> safe synchronization and push
```

## Authoritative repository files

```text
markdown/standards/kalaxy3-sage-evidence-record-standard.md
markdown/standards/sage-evidence-metadata-contract-v1.2.json
markdown/standards/kalaxy3-sage-evidence-publication-process.md
markdown/templates/sage-evidence-record-template.md
markdown/templates/sage-evidence-package-manifest-template.json
markdown/templates/sage-evidence-generation-request.md
markdown/evidence/legacy-record-registry.json
scripts/sage/sage-publish.py
scripts/sage/sage-index.py
```

The JSON contract and publisher constants MUST agree exactly.

## Multi-controller execution contract

The repository, rather than a particular workstation, is the publication and
deployment source of truth.

Before generating or publishing evidence, the controller MUST synchronize the
declared branch, use the repository-created virtual environment, install exact
repository dependencies, pass controller preflight, identify the actual
controller and execution hosts, and preserve implementation lineage through a
full Git commit SHA.

Changing controller hosts MUST NOT change dependency selection, generated
configuration, deployment behavior, evidence structure, or the target
environment. Machine-local persistent configuration must be reconciled into
the repository before evidence can claim repeatability.

## Generator responsibilities

The evidence generator MUST:

1. identify the most recent Kalaxy3 working session and its boundaries;
2. use package and record schema `1.2`;
3. assign a permanent SAGE evidence ID;
4. populate every canonical field in exact order;
5. provide formal title, navigation title, section, order, summary, and primary
   subject;
6. distinguish work, evidence, record, validity, local-time, and system-time
   semantics;
7. create the exact Record metadata table from front matter;
8. include `[TOC]` and all mandatory sections in order;
9. keep Five Ws consistent with canonical metadata;
10. create atomic claims and evidence items;
11. include repository changes, terminal evidence, expected and observed
    results, failed paths, limitations, rollback, rebuild, security, operations,
    and revalidation;
12. use `__SAGE_IMPLEMENTATION_COMMIT__` and `__SAGE_PUBLISHED_AT__` tokens;
13. place artifacts under the evidence ID directory;
14. hash every package payload file;
15. return one ZIP and only the standard check and publish commands.

The generator MUST NOT provide a custom unzip, Git add, commit, pull, or push
workflow.

## Evidence disclosure authority

The current canonical publisher targets the public Kalaxy3 repository. At
planning time the orchestrator MUST bind observed repository identity and
visibility using `github.inspect`. A missing observation is unknown, not
private. Local evidence generation may continue without release authority.

Classification is sensitivity, not an access-control mechanism. Only an
explicitly public-classified candidate with fresh verified destination
visibility may proceed. Public release requires an operator-approved SHA-256
of the exact package; classification alone is insufficient. Internal or
unknown candidates remain outside Git. A public derivative is a separately
reviewed package, not a reclassification of the retained original. Protected
storage requires a separately established authority; this publisher does not
create or configure it.

The publisher MUST check compatibility before staging or copying payloads
into Git, reconcile after synchronization, reject unrelated local commits,
and re-observe actual fetch and push identity and visibility before pushing.
The public publication manifest binds package digest, classification, approval,
and the initial observed destination. Preserve the final re-observation in
the terminal closeout. Structural-only qualification is permitted but never
grants release eligibility. Ordinary engineering persistence must route
canonical evidence records, evidence artifacts and SAGE packages back to this
publisher, rather than exposing them in a public feature branch.

This is a governed SAGE boundary, not a security control over arbitrary manual
Git commands or content intentionally disguised as unrelated source code.

## Publisher responsibilities

`scripts/sage/sage-publish.py` MUST:

- reject unsafe ZIP paths, links, undeclared files, and checksum mismatches;
- require package and record schema `1.2`;
- enforce the metadata and navigation contracts;
- validate table mirroring, Five-W consistency, headings, claims, evidence,
  checklists, and secret patterns;
- synchronize safely with the declared branch and remote;
- stage only manifest-declared implementation paths;
- create a separate implementation commit when required;
- inject the full implementation SHA and publication timestamp;
- create the final evidence checksum and publication manifest;
- call the evidence indexer after the record is installed;
- stage generated catalog additions, changes, and safe stale removals in the
  evidence commit;
- create a separate evidence commit;
- repair the implementation SHA after a safe rebase when necessary;
- push without force;
- report commits, paths, warnings, and working-tree state.

## Evidence reconciliation

`scripts/sage/sage-index.py` MUST:

1. discover all records under configured candidate roots;
2. discover SAGE IDs outside candidate roots;
3. include explicit registry records;
4. classify records as `sage-current`, `sage-legacy`, or `legacy-evidence`;
5. use authoritative schema 1.2 navigation metadata for current records;
6. use curated registry metadata when supplied;
7. use clearly identified inferred metadata only when necessary for discovery;
8. assign deterministic `LEGACY-K3-*` identifiers to pre-SAGE records;
9. preserve source files without rewriting them;
10. reject duplicate IDs and duplicate current navigation titles within a
    section;
11. generate Markdown, JSON, and CSV catalogs plus section, subject, status,
    legacy, and migration views;
12. remove only stale paths declared by the previous generated-files manifest;
13. report legacy and curation warnings without blocking unrelated current
    evidence publication;
14. fail `check` when generated catalog files are stale.

The compatibility model is asymmetric by design:

```text
new schema 1.2 record -> strict publication gate
schema 1.0/1.1 record -> preserve, index, warn, migrate deliberately
pre-SAGE Markdown     -> preserve, assign stable legacy ID, curate or infer
```

Historical records are never automatically rewritten to satisfy the current
schema.

## Legacy registry

The registry is:

```text
markdown/evidence/legacy-record-registry.json
```

It contains:

- `registry_version`;
- candidate evidence roots;
- explicit exclusions;
- optional curated records keyed by `source_path`.

A curated record may define `nav_title`, `nav_section`, `nav_order`, `summary`,
`primary_subject`, dates, status, owner, tags, confidence, and migration status.
Curated values improve navigation but do not change the historical source.

## Package format

A package ZIP contains exactly:

```text
sage-package.json
payload/
  markdown/<category>/<record>.md
  markdown/evidence-artifacts/<evidence-id>/<artifact files>
```

The publisher creates the final checksum and publication manifest after token
replacement. Generated catalogs are repository outputs, not package payload.

## Manifest schema 1.2

| Field | Requirement |
|---|---|
| `schema_version` | Exactly `1.2`. |
| `record_schema_version` | Exactly `1.2`. |
| `metadata_contract_path` | Exact schema 1.2 contract path. |
| `repository` | `donb4iu/Kalaxy3`. |
| `branch` | Target branch. |
| `evidence_id` | Permanent SAGE ID. |
| `record_path` | Canonical record path. |
| `record_checksum_path` | `record_path + .sha256`. |
| `artifact_paths` | Files under the evidence ID artifact root. |
| `implementation_paths` | Exact changed implementation files. |
| `publication_mode` | `split` or `evidence-only`. |
| commit messages | Imperative and specific. |
| `files` | Every payload path and prepublication SHA-256. |

## Publication modes

### Split

Use when implementation changed:

```text
commit 1: declared implementation files
commit 2: evidence, checksum, artifacts, publication manifest, generated catalog
```

### Evidence-only

Use when no implementation changed. The package may name an existing full
implementation SHA; otherwise the current `HEAD` is used.

## Standard commands

### Check a package

```bash
cd ~/dvlp/Kalaxy3
python3 scripts/sage/sage-publish.py check \
  ~/Downloads/<sage-package>.zip
```

### Publish and push

```bash
cd ~/dvlp/Kalaxy3
python3 scripts/sage/sage-publish.py publish \
  ~/Downloads/<sage-package>.zip \
  --push --approve-public-sha256 <approved-package-sha256>
```

### Reconcile or verify navigation independently

```bash
cd ~/dvlp/Kalaxy3
python3 scripts/sage/sage-index.py reconcile
python3 scripts/sage/sage-index.py check
```

### Self-test

```bash
cd ~/dvlp/Kalaxy3
python3 scripts/sage/sage-publish.py self-test
```

The self-test MUST publish a current schema 1.2 record and preserve a pre-SAGE
legacy record in an isolated temporary repository and remote.

## Publication gates

Publication fails for:

- schema or contract drift;
- unsafe package structure;
- missing, extra, reordered, or inconsistent current metadata;
- invalid navigation values or duplicate current navigation titles;
- missing `[TOC]` or mandatory section;
- missing evidence referenced by a claim;
- incomplete validated/accepted checklists;
- high-confidence secret patterns;
- preexisting staged changes;
- wrong branch, remote, or diverged history;
- unexpected staged files;
- checksum failure;
- catalog reconciliation failure;
- duplicate permanent IDs;
- stale generated catalog in `sage-index.py check`;
- unsafe Git or push failure;
- unverified destination identity, incompatible classification, or missing exact public release approval.

Legacy deficiencies produce migration warnings rather than record deletion or
unrelated publication failure, except duplicate IDs or unsafe paths.

## Generated outputs

```text
markdown/evidence/index.md
markdown/evidence/current.md
markdown/evidence/legacy.md
markdown/evidence/migration-report.md
markdown/evidence/catalog.json
markdown/evidence/catalog.csv
markdown/evidence/sections/
markdown/evidence/subjects/
markdown/evidence/status/
markdown/evidence/generated-files.json
```

These files are generated and MUST NOT be edited manually. The registry is
curated and MUST NOT be overwritten by the indexer.

## Process request

The normal user request is:

> Generate the SAGE evidence package for this working session using the Kalaxy3
> SAGE standard, template, and publication process.

The response should contain one ZIP plus the standard `check` and `publish`
commands. No session-specific Git procedure is required.

## Limitations

- Structural validation cannot prove every factual statement.
- Inferred legacy metadata is useful for discovery but is not authoritative.
- Candidate roots may need registry additions for evidence stored elsewhere.
- Secret scanning cannot guarantee absence of every sensitive value.
- Documentation renderers still control visual styling, but the catalog and
  navigation semantics are repository-owned and renderer-neutral.
- Migration remains a reviewed activity; the indexer does not fabricate a
  compliant record from incomplete history.

### Protected internal evidence custody and independent attestation

Private custody is a separate destination, not a mode of public Git
publication. Use the existing MinIO object store and the existing Auditor
OpenBao Transit controller. The canonical package bytes and independent
findings remain private. The private review receipt does not satisfy the
Git PR audit-receipt contract, does not change the evidence package status,
and does not authorize publication, historical replay, or deployment.

At evidence planning, the orchestrator reports private custody readiness
separately from public destination visibility. Without a separately approved
protected destination and role-specific access, retain the package locally.
Readiness observations never grant access or authorize an upload.

The controller-only `scripts/sage/sage-private-evidence.py` supports:

- `qualify`: read-only TLS-protected bucket versioning, object retention,
  identity-only bucket policy (no bucket policy), and a version-bound,
  non-sensitive canary. An unsigned GET must be denied. A separately
  authenticated Auditor may also inspect the controller capability using
  `qualify --auditor-url <approved Access application>`.
- `retain`: after canonical structural validation of the unchanged internal
  package and explicit approval of the exact destination and package SHA-256,
  conditionally create the content-addressed object and verify its exact
  version, bytes, retention, and anonymous denial. An existing exact object
  is recovered without replacing it. If an upload response is uncertain,
  reconcile the same destination and digest; never delete or alter evidence.
- `retrieve`: using the separately administered Auditor read identity,
  retrieve the exact version and revalidate the canonical evidence package.
- `prepare-attestation`: after independent review of the retrieved evidence,
  bind the actual findings digest and Auditor decision to the verified
  custody receipt. This is unsigned and is not acceptance authority.
- `verify`: re-read the exact object version; verify the findings digest and
  canonical private receipt with the signature and Auditor public key from
  an explicitly trusted admitted Git base. A qualified or rejected review
  remains qualified or rejected; signing does not make findings favorable.

The optional controller dependency is
`scripts/sage/requirements-private-evidence.txt`. Use a separately
maintained controller environment and SDK credential profiles; no access
keys belong in command arguments, repository files, or evidence records.
TLS must validate against approved trust; an approved private CA may be
provided through the existing SDK CA bundle environment variable.

**Activation remains separately governed.** Storage administration must
establish an approved dedicated bucket with versioning and default retention,
choose its retention period, create a non-sensitive versioned canary and
qualify role-specific identity policies. The writer may create and verify
objects; it must not administer the independent Auditor identity or bypass
retention. The Auditor receives read access to the exact evidence versions,
not write, delete, or administrative access. Anonymous and cross-role denial
must be verified in the actual environment. Storage readback alone cannot
prove those policies or independent administration. Do not use MinIO root
credentials for either routine role.

The approved destination JSON is kept outside Git and contains exactly:
`schema` (sage-private-evidence-destination-v1), HTTPS `endpoint`, `bucket`,
`canary_version`, `canary_sha256`, and `authority_reference` (a reference to
the separate custody authorization, not a credential). Pin its exact
SHA-256. The fixed canary key is `sage-private/qualification-canary`.
The evidence planner observes using the operator-provisioned environment
`SAGE_PRIVATE_CUSTODY_CONFIG`, `SAGE_PRIVATE_CUSTODY_SHA256`, and
`SAGE_PRIVATE_CUSTODY_PROFILE`. It must not pass credentials into model
context. The CLI uses the same destination and explicit `--profile` for
each role. Private files are written outside Git with owner-only
permissions. Keep private findings, custody receipt, audit receipt
and signature sidecar together; do not submit them to public Git.

Only an independently administered Auditor signing controller may enable
`SAGE_PRIVATE_EVIDENCE_ENABLED=true` with
`SAGE_PRIVATE_EVIDENCE_DESTINATION_SHA256` matching the separately approved
destination configuration. Default is disabled. Use the existing
Auditor Transit key, authenticated Access application, intent staging,
and one-time exact-digest human confirmation. The existing
`tools/operator.py` displays the private receipt and signs its exact bytes
using that workflow. The private receipt is a distinct schema, so it cannot
serve as a PR audit receipt or release approval. The authenticated capability
readback grants neither signing nor custody authority.

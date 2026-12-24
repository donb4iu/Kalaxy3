# SAGE context bootstrap

Purpose: Recover architectural continuity in a fresh or context-limited LLM session. This file is a navigation aid, not an authoritative state record.

## Where to look

- Repository: Kalaxy3. Controller checkout commonly at `~/dvlp/Kalaxy3`. Verify remote, branch, HEAD and working-tree status before use.
- Architect Workbench: https://sage.donb4iu.com — Cloudflare MFA protected; human-facing projection, not the system of record.
- GitHub Project #15 and associated issues, pull requests, decision records and evidence: retrieve current dispositions before choosing work. Verify project identity and repository owner from the Git remote.
- Evidence directories observed in repository: `docs/evidence-artifacts/` and `markdown/evidence-artifacts/`. Discover exact current paths from the admitted source.
- Infrastructure: `infrastructure/k3s-homelab/`; platform playbook `playbooks/platform.yml` relative to that directory; Helm dependency metadata `helm-chart-lock.json`, `helm-platforms.json`, `helm-repositories.json`.
- SAGE implementation: `scripts/sage/`; role prompt templates: `markdown/templates/`.

## Recovery procedure

1. Identify the current objective from repository-backed work dispositions and decisions, not conversational recollection.
2. Reuse established GitHub retrieval or controller-generated evidence packages. Do not require a new connector, API or authentication mechanism without demonstrating necessity.
3. Verify the admitted source commit, current branch and relevant evidence. Prefer read-only Git operations; preserve unrelated dirty worktrees.
4. Recover the applicable RACI, acceptance criteria, dependencies, last completed gate and next authorized action.
5. Report evidence references and distinguish observed, inferred and missing information. Stop only at the affected gate if evidence is missing.
6. Before issuing execution instructions, verify that the referenced artifact actually exists and has been delivered. Prefer a downloadable macOS `.command` package with complete output capture for multi-step controller operations.
7. Do not equate proposed, implemented, merged, deployed and qualified. Do not silently expand scope or activate runtime changes.

## Governance conventions

- Objective first; prior-art presumption; reuse before invention; bounded increments; approval-atomic execution.
- Repository records and qualified evidence outrank conversation memory and this bootstrap file.
- Use delegated SAGE roles and established validation workflows where qualified; do not invent role execution or evidence receipts.
- Keep credentials out of chat and evidence packages; use established secret custody mechanisms.
- Update this file only when stable navigation or recovery procedures change. Dynamic project state belongs in authoritative records.

## Recovery hints from 2026-12-23 (historical, verify before use)

- PR93 discovery source: `d9a67fb26d55b2da7a465ecef0837d8a2362cfce`.
- Previously reported controller checkout: `~/.local/state/kalaxy3/radar-delivery/radar-source.MUgz8z67/repository` (existence and current HEAD unverified).
- `~/dvlp/Kalaxy3` was observed on `fix/sage-lifecycle-break-glass-20260907`, HEAD `bf711fa283183de8619c5e65e0245911a3af5ae0`, with unrelated local modifications. Do not reset, stash, clean or switch this checkout to recover current work.
- Shared TLS discovery reported no certificate-management CRDs. An eight-file enabling contribution was discussed, but its package delivery was not verified. Do not assume implementation or activation.
- Shared TLS, MinIO retention/identity and custody were discussed as related work. Verify actual order and active objective against current work dispositions; do not infer authorization from this list.

## Minimal read-only fallback

If repository access is unavailable, request only the missing evidence using the established controller workflow. To locate a source safely:

```bash
git remote -v
git worktree list
git status --short
git branch --show-current
git rev-parse HEAD
```

Exact repository URL, current work-disposition record paths and canonical retrieval commands remain to be verified from the repository. Do not fabricate them.

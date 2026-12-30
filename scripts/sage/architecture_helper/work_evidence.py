"""Read-only evidence associations for the existing Architect workbench."""
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional
from urllib.request import Request, urlopen

from llm_role_invocation import sha256_json

REPO = "donb4iu/Kalaxy3"
ROOT = f"https://github.com/{REPO}"
API = f"https://api.github.com/repos/{REPO}"
SHA = re.compile(r"[a-f0-9]{40}")


def json_file(path: Path) -> Dict[str, Any]:
    """Read a local JSON object; absence remains observable.

    Args:
        path: Explicit evidence file.
    """
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
        return value if isinstance(value, dict) else {}
    except (OSError, ValueError):
        return {}


def get_json(path: str, token: Optional[str]) -> Any:
    """Get bounded native repository metadata without writing to GitHub.

    Args:
        path: Fixed downstream PR, review or commit-check path.
        token: Optional ordinary repository read credential.
    """
    headers = {"Accept": "application/vnd.github+json",
               "User-Agent": "kalaxy3-workbench-evidence"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    try:
        with urlopen(Request(API + path, headers=headers), timeout=20) as res:
            raw = res.read(2_000_001)
        return json.loads(raw) if len(raw) <= 2_000_000 else None
    except (OSError, ValueError):
        return None


def stated_objective(body: Any) -> str:
    """Recover the PR author's attributed Objective section, not intent approval.

    Args:
        body: Native PR description, used transiently.
    """
    if not isinstance(body, str):
        return "not_retrieved"
    found = re.search(r"(?im)^#{1,6} +Objective *\n+([^#]+)", body)
    if not found:
        return "not_established"
    text = " ".join(found.group(1).split())
    return text[:450] or "not_established"


def native_pr(number: int, token: Optional[str]) -> Dict[str, Any]:
    """Read one PR and the checks for its observed head commit.

    Args:
        number: Explicit pull request number.
        token: Optional repository read credential.
    """
    url = f"{ROOT}/pull/{number}"
    raw = get_json(f"/pulls/{number}", token)
    if not isinstance(raw, dict) or raw.get("html_url") != url:
        return {"number": number, "url": url, "observation": "unavailable"}
    head = raw.get("head") or {}
    revision = head.get("sha", "")
    if not SHA.fullmatch(str(revision)) or raw.get("number") != number:
        return {"number": number, "url": url, "observation": "unavailable"}
    reviews = get_json(f"/pulls/{number}/reviews?per_page=100", token)
    checks = get_json(f"/commits/{revision}/check-runs?per_page=100", token)
    return {
        "number": number, "url": url, "observation": "observed",
        "title": str(raw.get("title", ""))[:256],
        "stated_objective": stated_objective(raw.get("body")),
        "head_sha": revision, "state": raw.get("state"),
        "merged": raw.get("merged") is True,
        "merged_at": raw.get("merged_at"),
        "merge_sha": raw.get("merge_commit_sha"),
        "author": (raw.get("user") or {}).get("login"),
        "merged_by": (raw.get("merged_by") or {}).get("login"),
        "reviews": review_rows(reviews, revision),
        "checks": check_rows(checks, revision),
        "retrieved_at": datetime.now(timezone.utc).isoformat(),
        "originating_issue": "not_established",
    }


def review_rows(raw: Any, revision: str) -> Dict[str, Any]:
    """Record actual native reviews without inferring reviewer authority.

    Args:
        raw: GitHub PR reviews response.
        revision: Exact observed PR head SHA.
    """
    if not isinstance(raw, list):
        return {"observation": "unavailable", "items": []}
    rows = []
    for row in raw:
        if not isinstance(row, dict) or type(row.get("id")) is not int:
            continue
        login = (row.get("user") or {}).get("login")
        if not isinstance(login, str) or not row.get("submitted_at"):
            continue
        rows.append({"id": row["id"], "actor": login,
                     "state": row.get("state"), "commit_id": row.get("commit_id"),
                     "exact_head": row.get("commit_id") == revision,
                     "submitted_at": row["submitted_at"],
                     "authority": "not_verified"})
    return {"observation": "partial" if len(raw) == 100 else "observed",
            "items": rows}


def check_rows(raw: Any, revision: str) -> Dict[str, Any]:
    """Keep individual checks attributable to the observed head, never a gate.

    Args:
        raw: GitHub check-runs response.
        revision: Exact observed PR head SHA.
    """
    if not isinstance(raw, dict) or not isinstance(raw.get("check_runs"), list):
        return {"observation": "unavailable", "items": []}
    rows = []
    for row in raw["check_runs"]:
        if not isinstance(row, dict) or row.get("head_sha") != revision:
            continue
        if type(row.get("id")) is not int:
            continue
        rows.append({"id": row["id"], "name": str(row.get("name", ""))[:160],
                     "status": row.get("status"),
                     "conclusion": row.get("conclusion"),
                     "head_sha": revision})
    total = raw.get("total_count")
    complete = type(total) is int and total == len(rows)
    return {"observation": "observed" if complete else "partial",
            "items": rows}


def review_receipt(directory: Path, revision: str) -> Dict[str, Any]:
    """Verify the native invocation/result hashes; keep review scope explicit.

    Args:
        directory: Private local evidence directory.
        revision: Exact contribution head SHA.
    """
    envelope = json_file(directory / "tls-review-input.json")
    result = json_file(directory / "tls-review.json")
    receipt = json_file(directory / "tls-review-receipt.json")
    if not all((envelope, result, receipt)):
        return {"observation": "unavailable", "candidate_binding": "unknown"}
    valid = (
        envelope.get("record_type") == "sage-llm-role-invocation"
        and envelope.get("role") == "reviewer"
        and receipt.get("invocation_sha256") == sha256_json(envelope)
        and receipt.get("role_result_sha256") == sha256_json(result)
    )
    if not valid:
        return {"observation": "integrity_not_established",
                "candidate_binding": "unknown"}
    # Only an explicit candidate binding in the invocation is recognized.
    # A role name or review result cannot confer independent qualification.
    request = envelope.get("request") or {}
    bound = request.get("candidate_sha") if isinstance(request, dict) else None
    findings = result.get("findings") or {}
    counts = {key: len(findings[key]) for key in (
        "material_blockers", "nonblocking_findings", "unverified_assumptions")
        if isinstance(findings, dict) and isinstance(findings.get(key), list)}
    return {
        "observation": "hash_matched_receipt",
        "candidate_binding": "exact_head_claim" if bound == revision
        and SHA.fullmatch(str(bound)) else "exact_head_not_established",
        "objective_id": str(envelope.get("objective_id", ""))[:160],
        "model": str(receipt.get("model_reported") or
                     receipt.get("model_requested") or "unknown")[:120],
        "invocation_sha256": receipt["invocation_sha256"],
        "result_sha256": receipt["role_result_sha256"],
        "finding_counts": counts,
        "independent_qualification": "not_established",
    }


def project_receipt(path: Path) -> Dict[str, Any]:
    """Reference the dated Project artifact without copying private fields.

    Args:
        path: Local output of the protected Project readback workflow.
    """
    raw = json_file(path)
    expected = {"record_type": "sage-workbench-project-readback-candidate",
                "repository": REPO, "project_number": 15,
                "publication_authority": "none"}
    if any(raw.get(k) != v for k, v in expected.items()):
        return {"observation": "unavailable"}
    run_id = str(raw.get("run_id", ""))
    if not run_id.isdigit() or not SHA.fullmatch(str(raw.get("source_sha", ""))):
        return {"observation": "identity_not_established"}
    return {"observation": "candidate_receipt_referenced",
            "run_url": f"{ROOT}/actions/runs/{run_id}",
            "source_sha": raw["source_sha"],
            "retrieved_at": raw.get("retrieved_at_utc"),
            "receipt_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "project_fields": "not_published"}


def associate(number: int, token: Optional[str], directory: Path,
              project: Path) -> Dict[str, Any]:
    """Join observations while marking unproven associations.

    Args:
        number: PR selected as a reference case, not an invented assignment.
        token: Optional native repository read credential.
        directory: Local role receipt directory.
        project: Existing protected Project artifact path.
    """
    pr = native_pr(number, token)
    review = review_receipt(directory, pr.get("head_sha", ""))
    return {
        "schema_version": "1.0", "reference_case": pr,
        "project_readback": project_receipt(project), "reviewer": review,
        "qualification_artifacts": local_artifacts(directory),
        "responsible": "candidate_author_observed" if pr.get("author")
        else "not_established",
        "referee": "not_established",
        "accountable": "architect_disposition_not_established",
        "acceptance": "not_implied",
        "execution": "not_qualified_by_this_projection",
        "publication_authority": "none",
    }


def local_artifacts(directory: Path) -> Dict[str, Any]:
    """Fingerprint existing local qualification artifacts without upgrading them.

    Args:
        directory: Original qualification directory, read-only.
    """
    names = ("contribution.zip", "engineering-source.zip", "chart-receipt.json",
             "chart-metadata.yml", "rendered.yml")
    artifacts = []
    for name in names:
        path = directory / name
        if path.is_file():
            artifacts.append({"name": name, "sha256": hashlib.sha256(
                path.read_bytes()).hexdigest()})
    return {"items": artifacts, "candidate_binding": "not_established",
            "aggregate_qualification": "not_established"}


def render_association(data: Dict[str, Any]) -> str:
    """Render source-attributed evidence in the existing workbench page.

    Args:
        data: Workbench projection, including optional association.
    """
    from html import escape

    row = data.get("work_evidence")
    if not isinstance(row, dict):
        return ""
    pr = row["reference_case"]
    review = row["reviewer"]
    project = row["project_readback"]
    checks = pr.get("checks", {})
    reviews = pr.get("reviews", {})
    text = [
        "<h2>Linked contribution evidence</h2>",
        f'<p><a href="{escape(pr["url"])}">PR #{pr["number"]}</a> '
        "— reference case for Issue #45, not its implementation PR.</p>",
        f'<p>PR-stated objective: {escape(str(pr.get("stated_objective", "unknown")))}</p>',
        f'<p>Contribution: {escape(str(pr.get("title", "unavailable")))} '
        f'· head <code>{escape(str(pr.get("head_sha", "unknown")))}</code> '
        f'· merged: {escape(str(pr.get("merged", "unknown")))}</p>',
        "<p>Originating Project / Issue association: not established.</p>",
        f'<p>Native PR reviews: {len(reviews.get("items", []))} retrieved '
        f'({escape(reviews.get("observation", "unavailable"))}); '
        "reviewer authority not verified.</p>",
        f'<p>SAGE Reviewer: {escape(review["observation"])} · '
        f'{escape(review.get("model", "unknown"))} · '
        f'{escape(review["candidate_binding"])}. '
        "Not a native GitHub review or independent qualification.</p>",
        '<p>Referee: not established. Accountable disposition: not established. '
        "Merge does not establish objective acceptance or runtime activation.</p>",
        f'<p>Head check runs: {len(checks.get("items", []))} retrieved '
        f'({escape(checks.get("observation", "unavailable"))}). '
        "Individual checks are not aggregate SAGE qualification.</p>",
    ]
    for item in reviews.get("items", []):
        text.append(f'<p>Native review #{item["id"]}: {escape(item["actor"])} '
                    f'· {escape(str(item["state"]))} '
                    f'· exact head: {item["exact_head"]}; authority unverified.</p>')
    if review.get("result_sha256"):
        text.append(f'<p>Reviewer result SHA-256: <code>{review["result_sha256"]}'
                    f'</code> · finding counts: {escape(str(review["finding_counts"]))}</p>')
    text.extend(render_checks_and_artifacts(row, checks, project))
    return "".join(text)


def render_checks_and_artifacts(
    row: Dict[str, Any], checks: Dict[str, Any], project: Dict[str, Any],
) -> list[str]:
    """Display check observations and source pointers without qualification claims.

    Args:
        row: Association including local artifact fingerprints.
        checks: Native head check observations.
        project: Protected readback candidate reference.
    """
    from html import escape

    text = []
    for item in checks.get("items", []):
        text.append(f'<p>{escape(item["name"])}: '
                    f'{escape(str(item["conclusion"] or item["status"]))}'
                    f' · check #{item["id"]}</p>')
    artifacts = row.get("qualification_artifacts", {}).get("items", [])
    text.append(f"<p>Local qualification artifacts fingerprinted: {len(artifacts)}; "
                "exact candidate binding and aggregate qualification not established.</p>")
    if project.get("run_url"):
        text.append(f'<p><a href="{escape(project["run_url"])}">Dated Project '
                    "readback candidate</a>; protected Project fields not copied.</p>")
    else:
        text.append("<p>Project readback artifact unavailable.</p>")
    text.append("<p>Observation only; no publication or decision authority.</p>")
    return text

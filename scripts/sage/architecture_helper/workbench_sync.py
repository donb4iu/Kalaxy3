"""Bounded automatic workbench observations; no disposition or promotion."""
import json
import re
from datetime import datetime, timezone
from html import escape
from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib.request import Request, urlopen

from work_evidence import REPO, ROOT, native_pr, get_json, json_file

ISSUES = (43, 44, 45, 46)
WORKFLOW = "sage-workbench-project-readback.yml"
QUERY = """
query {
  repository(owner: "donb4iu", name: "Kalaxy3") {
    pullRequests(first: 30, orderBy: {field: UPDATED_AT, direction: DESC}) {
      pageInfo { hasNextPage }
      nodes {
        number headRefOid
        closingIssuesReferences(first: 20) {
          pageInfo { hasNextPage }
          nodes { number repository { nameWithOwner } }
        }
      }
    }
  }
}
"""


def graphql_links(token: Optional[str]) -> Any:
    """Read explicitly linked closing issues via ordinary repository access.

    Args:
        token: Ordinary read-only GitHub repository token.
    """
    if not token:
        return None
    request = Request("https://api.github.com/graphql",
                      data=json.dumps({"query": QUERY}).encode(),
                      headers={"Authorization": f"Bearer {token}",
                               "Content-Type": "application/json",
                               "User-Agent": "kalaxy3-workbench"})
    try:
        with urlopen(request, timeout=20) as response:
            raw = response.read(2_000_001)
        value = json.loads(raw) if len(raw) <= 2_000_000 else {}
        if value.get("errors"):
            return None
        return value["data"]["repository"]["pullRequests"]
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return None


def linked_candidates(raw: Any) -> Dict[str, Any]:
    """Extract only explicit same-repository links, retaining coverage limits.

    Args:
        raw: GitHub GraphQL pull request connection.
    """
    if not isinstance(raw, dict) or not isinstance(raw.get("nodes"), list):
        return {"observation": "unavailable", "items": []}
    items = []
    partial = raw.get("pageInfo", {}).get("hasNextPage") is not False
    for pr in raw["nodes"]:
        if not isinstance(pr, dict) or type(pr.get("number")) is not int:
            partial = True
            continue
        links = pr.get("closingIssuesReferences") or {}
        if links.get("pageInfo", {}).get("hasNextPage") is not False:
            partial = True
        if not isinstance(links.get("nodes"), list):
            partial = True
            continue
        refs = sorted({item["number"] for item in links["nodes"]
                       if isinstance(item, dict)
                       and item.get("number") in ISSUES
                       and (item.get("repository") or {}).get("nameWithOwner")
                       == REPO})
        if refs and re.fullmatch(r"[a-f0-9]{40}", str(pr.get("headRefOid"))):
            items.append({"number": pr["number"], "issues": refs,
                          "head_sha": pr["headRefOid"]})
    return {"observation": "partial" if partial or len(items) > 8 else "observed",
            "scanned": len(raw["nodes"]), "items": items[:8]}


def observe_links(token: Optional[str]) -> Dict[str, Any]:
    """Read exact candidate checks and native reviews for observed links.

    Args:
        token: Ordinary repository read credential; no Projects access.
    """
    links = linked_candidates(graphql_links(token))
    for item in links["items"]:
        candidate = native_pr(item["number"], token)
        if candidate.get("head_sha") != item["head_sha"]:
            item["candidate_observation"] = "head_changed_or_unavailable"
            continue
        item["candidate_observation"] = "observed"
        item["candidate"] = candidate
        item["referee"] = "not_established"
        item["sage_reviewer"] = "not_established"
        item["accountable_disposition"] = "not_established"
    return links


def latest_project_run(token: Optional[str]) -> Dict[str, Any]:
    """Observe only workflow metadata, never protected Project fields.

    Args:
        token: Ordinary repository read credential.
    """
    raw = get_json(f"/actions/workflows/{WORKFLOW}/runs"
                   "?branch=main&per_page=20", token)
    if not isinstance(raw, dict):
        return {"observation": "unavailable"}
    for run in raw.get("workflow_runs", []):
        if (run.get("head_branch") == "main"
                and (run.get("head_repository") or {}).get("full_name") == REPO
                and run.get("event") in ("schedule", "workflow_dispatch")
                and type(run.get("id")) is int
                and type(run.get("run_attempt")) is int
                and re.fullmatch(r"[a-f0-9]{40}", str(run.get("head_sha")))):
            return {"observation": "run_metadata_observed",
                    "run_id": run["id"], "run_attempt": run["run_attempt"],
                    "source_sha": run["head_sha"], "status": run.get("status"),
                    "conclusion": run.get("conclusion"),
                    "updated_at": run.get("updated_at"),
                    "run_url": f"{ROOT}/actions/runs/{run['id']}"}
    return {"observation": "unavailable"}


def private_project(path: Path, run: Dict[str, Any]) -> Dict[str, Any]:
    """Validate the protected receipt against an independently observed run.

    Args:
        path: Local readback downloaded from that exact workflow run.
        run: Native Actions metadata from the ordinary repository observer.
    """
    data = json_file(path)
    expected = {"record_type": "sage-workbench-project-readback-candidate",
                "repository": REPO, "project_number": 15,
                "publication_authority": "none",
                "run_id": str(run.get("run_id")),
                "run_attempt": str(run.get("run_attempt")),
                "source_sha": run.get("source_sha")}
    if (run.get("observation") != "run_metadata_observed"
            or run.get("status") != "completed"
            or any(data.get(k) != v for k, v in expected.items())):
        return {"observation": "unavailable_or_identity_mismatch", "rows": []}
    raw = data.get("rows")
    if not isinstance(raw, list) or len(raw) != len(ISSUES):
        return {"observation": "invalid_scope", "rows": []}
    if any(not isinstance(row, dict) for row in raw):
        return {"observation": "invalid_scope", "rows": []}
    if [row.get("issue_number") for row in raw] != list(ISSUES):
        return {"observation": "invalid_scope", "rows": []}
    rows = [private_row(row) for row in raw]
    return {"observation": "dated_receipt_observed", "rows": rows,
            "retrieved_at": data.get("retrieved_at_utc"),
            "run_url": run["run_url"], "priority": "not_retrieved",
            "acceptance": "not_implied"}


def private_row(row: Dict[str, Any]) -> Dict[str, Any]:
    """Retain only approved display fields from one bounded issue row.

    Args:
        row: Protected Project readback row.
    """
    number = row["issue_number"]
    result = {"issue_number": number, "observation": "unavailable"}
    status = row.get("project_status")
    if (row.get("observation") == "observed"
            and row.get("issue_url") == f"{ROOT}/issues/{number}"
            and isinstance(status, str) and status.isprintable()
            and 0 < len(status) <= 120):
        result.update(observation="observed", project_status=status,
                      retrieved_at=row.get("retrieved_at_utc"))
    return result


def observe_sync(token: Optional[str], private_path: Optional[Path] = None
                 ) -> Dict[str, Any]:
    """Build the current bounded observation, optionally in private context.

    Args:
        token: Ordinary repository token.
        private_path: Exact protected receipt, controller-local only.
    """
    run = latest_project_run(token)
    output = {"observed_at": datetime.now(timezone.utc).isoformat(),
              "linked_prs": observe_links(token), "project_run": run,
              "authority": "observation_only"}
    if private_path is not None:
        output["private_project"] = private_project(private_path, run)
    return output


def render_sync(data: Dict[str, Any]) -> str:
    """Render fresh native associations and explicit gaps, with no decisions.

    Args:
        data: Existing workbench projection.
    """
    sync = data.get("workbench_sync")
    if not isinstance(sync, dict):
        return ""
    run = sync["project_run"]
    links = sync["linked_prs"]
    parts = ["<h2>Current linked work evidence</h2>",
             f'<p>Observed {escape(sync["observed_at"])}. '
             f'PR linkage coverage: {escape(links["observation"])} '
             f'({links.get("scanned", 0)} recent PRs searched; max 8 linked). '
             "No link observed is not proof of no work.</p>"]
    if run.get("run_url"):
        parts.append(f'<p><a href="{escape(run["run_url"])}">Latest Project '
                     f'readback run</a>: {escape(str(run.get("status")))} / '
                     f'{escape(str(run.get("conclusion")))}. '
                     "Run metadata is not Project status.</p>")
    else:
        parts.append("<p>Project readback run unavailable.</p>")
    parts.extend(render_private(sync.get("private_project")))
    for entry in links["items"]:
        number = entry["number"]
        candidate = entry.get("candidate", {})
        checks = candidate.get("checks", {})
        reviews = candidate.get("reviews", {})
        parts.append(
            f'<p><a href="{ROOT}/pull/{number}">PR #{number}</a> · '
            f'Issues {escape(str(entry["issues"]))} · '
            f'<code>{escape(entry["head_sha"])}</code> · '
            f'{escape(entry["candidate_observation"])} · '
            f'{len(checks.get("items", []))} head checks · '
            f'{len(reviews.get("items", []))} native reviews. '
            "SAGE role evidence and accountable disposition not established.</p>")
    parts.append("<p>GitHub remains the work authority; missing evidence is "
                 "not an approval gate.</p>")
    return "".join(parts)


def render_private(raw: Any) -> List[str]:
    """Render the protected receipt only when explicitly supplied locally.

    Args:
        raw: Validated, minimized local receipt observation.
    """
    if not isinstance(raw, dict):
        return ["<p>Protected Project fields not copied into this artifact.</p>"]
    parts = [f'<p>Project receipt: {escape(raw["observation"])} · '
             f'{escape(str(raw.get("retrieved_at", "unknown")))}.</p>']
    for row in raw["rows"]:
        number = row["issue_number"]
        status = row.get("project_status", "unavailable")
        parts.append(f'<p><a href="{ROOT}/issues/{number}">Issue #{number}</a>: '
                     f'{escape(status)} (dated Project observation).</p>')
    return parts

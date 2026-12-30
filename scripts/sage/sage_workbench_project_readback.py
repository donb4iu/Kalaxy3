"""Qualify bounded Architect workbench Project observations from trusted CI."""

from __future__ import annotations

import argparse
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping

from workflow.projects_inspect import (
    ProjectsInspectionError,
    inspect_issue_work_item,
)

REPOSITORY = "donb4iu/Kalaxy3"
OWNER = "donb4iu"
PROJECT = 15
PROJECT_URL = "https://github.com/users/donb4iu/projects/15"
ISSUES = (43, 44, 45, 46)
WORKFLOW = "SAGE Architect workbench Project readback qualification"


class ReadbackError(RuntimeError):
    """Reject missing authority or unverified observation evidence."""


def now_utc() -> str:
    """Return a timezone-attributed observation timestamp."""
    return datetime.now(timezone.utc).isoformat()


def runtime_binding(environment: Mapping[str, str]) -> dict[str, str]:
    """Require a manually dispatched trusted main-branch Actions environment.

    Args:
        environment: Actual execution environment supplied by the caller.
    """
    expected = {
        "GITHUB_ACTIONS": "true",
        "GITHUB_REF": "refs/heads/main",
        "GITHUB_REPOSITORY": REPOSITORY,
        "GITHUB_WORKFLOW": WORKFLOW,
    }
    if environment.get('GITHUB_EVENT_NAME') not in {'workflow_dispatch', 'schedule'}:
        raise ReadbackError('Trusted main-branch qualification required')
    if any(environment.get(key) != value for key, value in expected.items()):
        raise ReadbackError("Trusted main-branch qualification required")
    bindings = {
        "source_sha": environment.get("GITHUB_SHA", ""),
        "run_id": environment.get("GITHUB_RUN_ID", ""),
        "run_attempt": environment.get("GITHUB_RUN_ATTEMPT", ""),
    }
    if not re.fullmatch(r"[0-9a-f]{40}", bindings["source_sha"]):
        raise ReadbackError("Missing source revision")
    if any(not re.fullmatch(r"[1-9][0-9]{0,19}", bindings[key])
           for key in ("run_id", "run_attempt")):
        raise ReadbackError("Missing run identity")
    return bindings


def verified_text(value: Any, limit: int) -> str:
    """Validate a bounded display value without copying untrusted extra fields.

    Args:
        value: Value returned by the existing Project adapter.
        limit: Maximum permitted character count.
    """
    if (not isinstance(value, str) or not value.strip()
            or len(value) > limit or not value.isprintable()):
        raise ReadbackError("Missing or invalid bounded Project field")
    return value


def verified_timestamp(value: Any) -> str:
    """Require an attributable source timestamp; retain the original value.

    Args:
        value: Timestamp returned by the existing Project adapter.
    """
    text = verified_text(value, 64)
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        raise ReadbackError("Invalid source timestamp") from None
    if parsed.tzinfo is None:
        raise ReadbackError("Source timestamp lacks timezone")
    return text


def unavailable(number: int) -> dict[str, Any]:
    """Return an explicit absence of observation, not an inferred disposition.

    Args:
        number: The allowlisted Issue number being observed.
    """
    return {
        "issue_number": number,
        "issue_url": f"https://github.com/{REPOSITORY}/issues/{number}",
        "observation": "unavailable",
        "attempted_at_utc": now_utc(),
        "reason": "project_readback_not_established",
    }


def observed(item: Mapping[str, Any], number: int) -> dict[str, Any]:
    """Project only attributable fields needed for the Architect workbench.

    Args:
        item: Existing governed adapter result for this linked Issue.
        number: Expected immutable work-item binding.
    """
    expected = {
        "repository": REPOSITORY,
        "issue_number": number,
        "project_number": PROJECT,
        "project_owner": OWNER,
        "project_url": PROJECT_URL,
        "project_listing_complete": True,
    }
    if any(item.get(key) != value for key, value in expected.items()):
        raise ReadbackError("Project or Issue identity differs")
    state = item.get("issue_state")
    if state not in ("OPEN", "CLOSED"):
        raise ReadbackError("Issue state unavailable")
    return {
        "issue_number": number,
        "issue_url": f"https://github.com/{REPOSITORY}/issues/{number}",
        "observation": "observed",
        "retrieved_at_utc": now_utc(),
        "project_id": verified_text(item.get("project_id"), 256),
        "project_item_id": verified_text(item.get("item_id"), 256),
        "issue_id": verified_text(item.get("issue_id"), 256),
        "project_status": verified_text(item.get("status"), 120),
        "project_status_updated_at": verified_timestamp(
            item.get("status_updated_at")
        ),
        "issue_state": state,
        "issue_updated_at": verified_timestamp(item.get("issue_updated_at")),
    }


def read_one(token: str, number: int) -> dict[str, Any]:
    """Use the existing fixed-query read adapter for one allowlisted Issue.

    Args:
        token: Existing protected credential; never persisted or logged.
        number: Issue number within the declared four-item scope.
    """
    if number not in ISSUES:
        raise ReadbackError("Issue outside declared qualification scope")
    try:
        item = inspect_issue_work_item(
            token, OWNER, PROJECT, REPOSITORY, number
        )
        return observed(item, number)
    except (ProjectsInspectionError, ReadbackError):
        # Never copy exception text, query responses, or issue bodies.
        return unavailable(number)


def create_receipt(environment: Mapping[str, str]) -> dict[str, Any]:
    """Produce a sanitized bounded readback receipt, not an acceptance record.

    Args:
        environment: Trusted runtime attribution and isolated credential source.
    """
    binding = runtime_binding(environment)
    token = environment.get("SAGE_PROJECTS_CREDENTIAL", "")
    if not token or len(token) > 4096 or not token.isprintable():
        raise ReadbackError("Governed Projects credential unavailable")
    rows = [read_one(token, number) for number in ISSUES]
    identities = {row["project_id"] for row in rows
                  if row["observation"] == "observed"}
    if len(identities) > 1:
        rows = [unavailable(number) for number in ISSUES]
    count = sum(row["observation"] == "observed" for row in rows)
    receipt = {
        "schema_version": "1.0",
        "record_type": "sage-workbench-project-readback-candidate",
        "repository": REPOSITORY,
        "project_owner": OWNER,
        "project_number": PROJECT,
        "project_url": PROJECT_URL,
        **binding,
        "retrieved_at_utc": now_utc(),
        "coverage": {
            "requested": len(ISSUES),
            "observed": count,
            "state": "complete" if count == len(ISSUES)
            else "partial" if count else "unavailable",
        },
        "priority": "not_retrieved",
        "architect_decision": "not_established",
        "architect_acceptance": "not_implied",
        "publication_authority": "none",
        "rows": rows,
    }
    if token in json.dumps(receipt, ensure_ascii=False):
        raise ReadbackError("Receipt contains protected credential material")
    return receipt


def main() -> int:
    """Write the allowed artifact and distinguish incomplete qualification."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    try:
        result = create_receipt(os.environ)
    except ReadbackError as error:
        print(f"BLOCKED: {error}")
        return 2
    args.output.write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    count = result["coverage"]["observed"]
    print(f"Project readback: {count}/{len(ISSUES)} observed")
    print("Priority not retrieved; Architect acceptance not implied.")
    if count != len(ISSUES):
        print("BLOCKED: incomplete bounded Project readback; inspect artifact.")
        return 2
    print("PASS: bounded source-attributed readback candidate.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

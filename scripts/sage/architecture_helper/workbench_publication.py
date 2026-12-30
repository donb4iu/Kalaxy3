"""Prepare an attributable public workbench handoff, never deploy it."""
import hashlib
import json
import os
import re
import sys
from pathlib import Path
from typing import Any, Dict

REPO = "donb4iu/Kalaxy3"
WORKFLOW = "Architect Git observability projection"
FILES = ("git-activity.html", "git-observations.json")
RECEIPT = "publication-receipt.json"


def source_run(event: Dict[str, Any]) -> Dict[str, Any]:
    """Accept only a successful same-repository main observation.

    Args:
        event: Native GitHub workflow_run event payload.
    """
    run = event["workflow_run"]
    if (run.get("name") != WORKFLOW
            or run.get("conclusion") != "success"
            or run.get("status") != "completed"
            or run.get("head_branch") != "main"
            or (run.get("head_repository") or {}).get("full_name") != REPO
            or (event.get("repository") or {}).get("full_name") != REPO
            or type(run.get("id")) is not int
            or type(run.get("run_attempt")) is not int
            or not re.fullmatch(r"[a-f0-9]{40}", run.get("head_sha", ""))):
        raise ValueError("Untrusted observation workflow run")
    return {"run_id": run["id"], "run_attempt": run["run_attempt"],
            "head_sha": run["head_sha"], "workflow": WORKFLOW,
            "artifact_name": f"architect-git-observability-{run['id']}"}


def asset_hashes(root: Path) -> Dict[str, str]:
    """Bind the public candidate and reject protected data.

    Args:
        root: Exact downloaded GitHub artifact directory.
    """
    if {p.name for p in root.iterdir()} != set(FILES):
        raise ValueError("Unexpected publication candidate members")
    if any(not (root / name).is_file() or (root / name).is_symlink()
           or (root / name).stat().st_size > 4_000_000 for name in FILES):
        raise ValueError("Invalid publication candidate file")
    data = json.loads((root / FILES[1]).read_text(encoding="utf-8"))
    sync = data.get("workbench_sync")
    if (data.get("record_type") != "architect-shared-git-observation"
            or data.get("schema_version") != "1.0"
            or data.get("repository") != REPO
            or not isinstance(sync, dict)
            or "private_project" in sync):
        raise ValueError("Candidate must contain ordinary observations only")
    return {name: hashlib.sha256((root / name).read_bytes()).hexdigest()
            for name in FILES}


def prepare(root: Path, event: Dict[str, Any],
            invocation: Dict[str, str]) -> Dict[str, Any]:
    """Write source/run and file digest bindings, without acceptance claims.

    Args:
        root: Staged observation artifact directory.
        event: Native workflow_run event.
        invocation: Trusted preparation workflow identity.
    """
    if (invocation.get("GITHUB_EVENT_NAME") != "workflow_run"
            or invocation.get("GITHUB_REPOSITORY") != REPO
            or invocation.get("GITHUB_REF") != "refs/heads/main"
            or not re.fullmatch(r"[a-f0-9]{40}",
                                invocation.get("GITHUB_SHA", ""))
            or not invocation.get("GITHUB_RUN_ID", "").isdigit()
            or not invocation.get("GITHUB_RUN_ATTEMPT", "").isdigit()):
        raise ValueError("Untrusted publication execution")
    receipt = {
        "record_type": "sage-workbench-publication-input",
        "schema_version": "1.0", "repository": REPO,
        "source": source_run(event),
        "files_sha256": asset_hashes(root),
        "preparation": {key: invocation[key] for key in (
            "GITHUB_SHA", "GITHUB_RUN_ID", "GITHUB_RUN_ATTEMPT")},
        "authority": "observation_only",
        "cluster_deployment": "not_performed",
        "protected_project_fields": "not_copied",
    }
    (root / RECEIPT).write_text(json.dumps(receipt, indent=2) + "\n",
                                encoding="utf-8")
    return receipt


def main() -> int:
    """Prepare the current trusted Actions handoff."""
    event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text())
    receipt = prepare(Path(sys.argv[1]), event, dict(os.environ))
    print(json.dumps(receipt, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())

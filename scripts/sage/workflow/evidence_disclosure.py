"""Shared classification and destination compatibility for evidence egress."""

from __future__ import annotations

import json
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Mapping

from .github_inspect import GitHubInspector
from .markdown import MarkdownDocument, require_inside
from .model import WorkflowError


# This publication destination is already fixed by the canonical publisher.
# No private evidence-storage authority is established by this contract.
PUBLICATION_REPOSITORY = "donb4iu/Kalaxy3"


def observe_publication_destination(
    fetch_urls: Iterable[str], push_urls: Iterable[str],
) -> dict[str, Any]:
    """Observe the exact approved repository's current visibility.

    Args:
        fetch_urls: Effective Git fetch destinations.
        push_urls: Effective Git push destinations, including pushurl rewrites.
    """
    allowed = {
        f"https://github.com/{PUBLICATION_REPOSITORY}",
        f"git@github.com:{PUBLICATION_REPOSITORY}",
        f"ssh://git@github.com/{PUBLICATION_REPOSITORY}",
    }
    values = (tuple(fetch_urls), tuple(push_urls))
    for urls in values:
        if len(urls) != 1 or urls[0].removesuffix(".git") not in allowed:
            raise WorkflowError("Publication destination identity is unapproved")
    inspector = GitHubInspector(*PUBLICATION_REPOSITORY.split("/"))
    receipt = inspector.repository_visibility()
    receipt["observed_at"] = datetime.now(timezone.utc).isoformat()
    return receipt


def require_publication_compatibility(
    classification: str, destination: Mapping[str, Any],
) -> None:
    """Reject release unless classification and verified audience agree.

    Args:
        classification: Canonical record's sensitivity classification.
        destination: Fresh provider-observed repository identity and visibility.
    """
    if classification != "public":
        raise WorkflowError(
            "Evidence disclosure blocked: classification is not public. "
            "Retain the unchanged package outside Git; use an authorized "
            "public derivative or a separately approved protected destination."
        )
    if (
        destination.get("repository") != PUBLICATION_REPOSITORY
        or type(destination.get("repository_id")) is not int
        or destination["repository_id"] <= 0
        or destination.get("visibility") != "public"
    ):
        raise WorkflowError(
            "Evidence disclosure blocked: public destination not verified. "
            "Retain the package; do not stage, commit or push evidence."
        )


def _is_evidence_candidate(path: Path, relative: str) -> bool:
    """Recognize canonical evidence and intact SAGE packages in Git scope.

    Args:
        path: Candidate filesystem path.
        relative: Repository-relative path.
    """
    parts = Path(relative).parts
    if parts[:2] == ("markdown", "evidence-artifacts"):
        return True
    if path.name == "sage-package.json":
        return True
    if not path.is_file():
        return False
    if path.suffix.lower() == ".md":
        document = MarkdownDocument.load(path)
        identifier = document.scalar("evidence_id")
        if (
            relative == "markdown/templates/sage-evidence-record-template.md"
            and identifier == "SAGE-K3-<DOMAIN>-<YYYYMMDD>-<NNN>"
        ):
            return False
        if identifier:
            return True
    # Private receipt, destination, and signature records are not Git evidence.
    if path.stat().st_size <= 1024 * 1024:
        try:
            raw = path.read_bytes()
            value = json.loads(raw) if raw.lstrip().startswith(b"{") else None
        except (ValueError, UnicodeError):
            value = None
        if isinstance(value, dict) and str(value.get("schema", "")).startswith(
            "sage-private-evidence-"
        ):
            return True
    if zipfile.is_zipfile(path):
        with zipfile.ZipFile(path) as archive:
            return "sage-package.json" in archive.namelist()
    return False


def require_routine_evidence_scope(repo: Path, paths: Iterable[str]) -> None:
    """Keep classified evidence out of ordinary engineering persistence.

    Args:
        repo: Candidate checkout root.
        paths: Exact proposed mutation scope.

    The publisher owns evidence admission, even for public-classified evidence.
    No new egress authority is granted by a routine engineering Git approval.
    """
    for relative in paths:
        path = require_inside(repo, repo / relative)
        if _is_evidence_candidate(path, relative):
            raise WorkflowError(
                "Evidence disclosure blocked in routine Git persistence. "
                "Retain the candidate; use the canonical evidence publisher "
                "and its exact public release approval."
            )

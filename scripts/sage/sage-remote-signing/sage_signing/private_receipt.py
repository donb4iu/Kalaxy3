"""Type-specific private evidence receipts; not PR audit or release authority."""

import json
import re
from typing import Any, Mapping

CUSTODY_SCHEMA = "sage-private-evidence-custody-v1"
AUDIT_SCHEMA = "sage-private-evidence-audit-v1"
DIGEST = re.compile(r"[0-9a-f]{64}")
IDENTIFIER = re.compile(r"SAGE-K3-[A-Z0-9-]+-\d{8}-\d{3}")
BUCKET = re.compile(r"[a-z0-9][a-z0-9-]{1,61}[a-z0-9]")
CUSTODY_FIELDS = {
    "schema", "classification", "evidence_id", "package_sha256",
    "package_size", "destination_sha256", "bucket", "key", "version_id",
}
AUDIT_FIELDS = {
    "schema", "classification", "signer_role", "disposition",
    "custody", "findings_sha256", "decision",
}


def canonical_bytes(value: Mapping[str, Any]) -> bytes:
    """Encode a receipt consistently with the existing signing contract.

    Args:
        value: Exact structured receipt to serialize.
    """
    return (json.dumps(value, sort_keys=True, separators=(",", ":"))
            + "\n").encode("utf-8")


def matches(pattern: re.Pattern[str], value: Any) -> bool:
    """Check a typed string against a complete pattern.

    Args:
        pattern: Allowed string format.
        value: Untrusted value.
    """
    return isinstance(value, str) and bool(pattern.fullmatch(value))


def check_custody(value: Any) -> dict[str, Any]:
    """Validate exact private object identity and content-addressed key.

    Args:
        value: Untrusted custody receipt; shape is not proof of custody.
    """
    if not isinstance(value, dict) or set(value) != CUSTODY_FIELDS:
        raise ValueError("Unexpected private custody fields")
    if (value["schema"] != CUSTODY_SCHEMA
            or value["classification"] != "internal"
            or not matches(IDENTIFIER, value["evidence_id"])
            or not matches(DIGEST, value["package_sha256"])
            or not matches(DIGEST, value["destination_sha256"])
            or not matches(BUCKET, value["bucket"])):
        raise ValueError("Invalid private custody identity")
    expected = ("sage-private/packages/" + value["evidence_id"] + "/"
                + value["package_sha256"] + ".zip")
    if value["key"] != expected:
        raise ValueError("Private object key must match its evidence digest")
    version = value["version_id"]
    if (not isinstance(version, str) or version in {"", "null"}
            or len(version) > 1024 or not version.isprintable()):
        raise ValueError("Immutable object version is required")
    size = value["package_size"]
    if type(size) is not int or not 0 < size <= 512 * 1024 * 1024:
        raise ValueError("Invalid private evidence size")
    return value


def check_private_audit(value: Any, role: str) -> dict[str, Any]:
    """Validate an executed independent review, never a release approval.

    Args:
        value: Parsed private audit receipt.
        role: Authenticated controller role.
    """
    if role != "auditor":
        raise PermissionError("Private evidence requires the Auditor")
    if not isinstance(value, dict) or set(value) != AUDIT_FIELDS:
        raise ValueError("Unexpected private audit fields")
    if (value["schema"] != AUDIT_SCHEMA
            or value["classification"] != "internal"
            or value["signer_role"] != "auditor"
            or value["disposition"] != "executed"
            or value["decision"] not in ("accepted", "qualified", "rejected")
            or not matches(DIGEST, value["findings_sha256"])):
        raise ValueError("Invalid private evidence audit disposition")
    check_custody(value["custody"])
    return value

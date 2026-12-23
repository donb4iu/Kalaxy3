"""Protected MinIO custody using an explicitly approved, versioned destination."""

from __future__ import annotations

import hashlib
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping
from urllib.parse import urlsplit

CONFIG_SCHEMA = "sage-private-evidence-destination-v1"
CANARY_KEY = "sage-private/qualification-canary"
CONFIG_FIELDS = {
    "schema", "endpoint", "bucket", "canary_version", "canary_sha256",
    "authority_reference",
}
MAX_PACKAGE = 512 * 1024 * 1024


def sha256(data: bytes) -> str:
    """Hash exact bytes.

    Args:
        data: Content to identify.
    """
    return hashlib.sha256(data).hexdigest()


def load_destination(path: Path, expected: str) -> dict[str, Any]:
    """Load an operator-approved destination without credentials.

    Args:
        path: Protected, out-of-repository configuration.
        expected: SHA-256 from the separately approved configuration.
    """
    data = path.read_bytes()
    if sha256(data) != expected:
        raise ValueError("Destination configuration digest differs")
    value = json.loads(data)
    if not isinstance(value, dict) or set(value) != CONFIG_FIELDS:
        raise ValueError("Unexpected private destination fields")
    if value["schema"] != CONFIG_SCHEMA:
        raise ValueError("Unrecognized private destination contract")
    endpoint = urlsplit(value["endpoint"])
    if (endpoint.scheme != "https" or not endpoint.hostname
            or endpoint.username or endpoint.password or endpoint.query
            or endpoint.fragment or endpoint.path not in ("", "/")):
        raise ValueError("Private evidence requires a verified HTTPS origin")
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{1,61}[a-z0-9]", value["bucket"]):
        raise ValueError("Invalid dedicated bucket name")
    if not re.fullmatch(r"[0-9a-f]{64}", value["canary_sha256"]):
        raise ValueError("Canary must be bound to exact bytes")
    for field in ("authority_reference", "canary_version"):
        if (not isinstance(value[field], str)
                or not value[field].strip() or value[field] == "null"):
            raise ValueError("Missing private custody authority or canary")
    return value


def clients(config: Mapping[str, Any], profile: str) -> tuple[Any, Any]:
    """Construct TLS-verifying S3 clients; anonymous client has no credentials.

    Args:
        config: Exact explicitly approved destination.
        profile: Operator-managed SDK credential profile; no secret arguments.
    """
    import boto3
    from botocore import UNSIGNED
    from botocore.config import Config

    settings = {"endpoint_url": config["endpoint"],
                "verify": os.environ.get("AWS_CA_BUNDLE") or True}
    options = {"s3": {"addressing_style": "path"},
               "connect_timeout": 5, "read_timeout": 30,
               "retries": {"max_attempts": 0}}
    session = boto3.Session(profile_name=profile)
    authenticated = session.client("s3", config=Config(**options), **settings)
    anonymous = session.client(
        "s3", config=Config(signature_version=UNSIGNED, **options), **settings,
    )
    return authenticated, anonymous


def error_code(error: Exception) -> str:
    """Extract a provider error code without exposing response data.

    Args:
        error: SDK exception from a bucket/object request.
    """
    return str(getattr(error, "response", {}).get("Error", {}).get("Code", ""))


def object_bytes(client: Any, bucket: str, key: str, version: str,
                 maximum: int = MAX_PACKAGE) -> bytes:
    """Read a bounded exact version, not the mutable latest object.

    Args:
        client: Authenticated storage client.
        bucket: Approved bucket.
        key: Content-addressed object key.
        version: Required provider version identifier.
        maximum: Maximum permitted response bytes.
    """
    result = client.get_object(Bucket=bucket, Key=key, VersionId=version)
    body = result["Body"]
    try:
        if result.get("VersionId") != version:
            raise ValueError("Object readback version differs")
        length = result["ContentLength"]
        if type(length) is not int or not 0 < length <= maximum:
            raise ValueError("Object readback size invalid")
        value = body.read(length + 1)
        if len(value) != length:
            raise ValueError("Object readback truncated or oversized")
        return value
    finally:
        body.close()


def require_no_bucket_policy(client: Any, bucket: str) -> None:
    """Refuse any bucket policy under this dedicated identity-only contract.

    Args:
        client: Authenticated storage client with read-only inspection rights.
        bucket: Approved bucket.
    """
    try:
        client.get_bucket_policy(Bucket=bucket)
    except Exception as exc:
        if error_code(exc) == "NoSuchBucketPolicy":
            return
        raise RuntimeError("Bucket policy could not be qualified") from exc
    raise PermissionError("Dedicated evidence bucket must have no bucket policy")


def require_anonymous_denial(client: Any, bucket: str, key: str,
                             version: str) -> None:
    """Prove anonymous GET of a known existing version is denied.

    Args:
        client: Unsigned S3 client.
        bucket: Approved bucket.
        key: Known existing object.
        version: Known existing version.
    """
    try:
        response = client.get_object(Bucket=bucket, Key=key, VersionId=version)
    except Exception as exc:
        if error_code(exc) in {"AccessDenied", "403", "Forbidden"}:
            return
        raise RuntimeError("Anonymous denial was not established") from exc
    response["Body"].close()
    raise PermissionError("Anonymous access to protected evidence is possible")


def qualify(client: Any, anonymous: Any,
            config: Mapping[str, Any]) -> dict[str, Any]:
    """Read only: qualify versioning, default retention, and known canary ACL.

    Args:
        client: Role-specific authenticated client.
        anonymous: Unsigned client.
        config: Approved destination configuration.
    """
    bucket = config["bucket"]
    if client.get_bucket_versioning(Bucket=bucket).get("Status") != "Enabled":
        raise ValueError("Private evidence bucket versioning is not enabled")
    lock = client.get_object_lock_configuration(Bucket=bucket).get(
        "ObjectLockConfiguration", {},
    )
    retention = lock.get("Rule", {}).get("DefaultRetention", {})
    if (lock.get("ObjectLockEnabled") != "Enabled"
            or retention.get("Mode") not in {"GOVERNANCE", "COMPLIANCE"}
            or not any(type(retention.get(k)) is int and retention[k] > 0
                       for k in ("Days", "Years"))):
        raise ValueError("Approved default object retention is not established")
    require_no_bucket_policy(client, bucket)
    version = config["canary_version"]
    data = object_bytes(client, bucket, CANARY_KEY, version, 65536)
    if sha256(data) != config["canary_sha256"]:
        raise ValueError("Qualification canary content differs")
    require_anonymous_denial(anonymous, bucket, CANARY_KEY, version)
    return {
        "storage_readiness": "qualified",
        "attestation_readiness": "not-established-by-storage-readback",
        "observed_at": datetime.now(timezone.utc).isoformat(),
        "retention_mode": retention["Mode"],
        "independent_custody": "not-established-by-storage-readback",
        "upload_authorized": False, "publication_authorized": False,
    }


def verified_version(client: Any, anonymous: Any, receipt: Mapping[str, Any],
                     config: Mapping[str, Any], config_sha: str) -> bytes:
    """Verify an exact retained version, its integrity and anonymous denial.

    Args:
        client: Independently authenticated read client.
        anonymous: Unsigned read client.
        receipt: Validated custody receipt.
        config: Approved destination.
        config_sha: Exact approved destination digest.
    """
    if (receipt["destination_sha256"] != config_sha
            or receipt["bucket"] != config["bucket"]):
        raise PermissionError("Custody receipt names a different destination")
    bucket, key, version = (receipt[k] for k in ("bucket", "key", "version_id"))
    require_no_bucket_policy(client, bucket)
    data = object_bytes(client, bucket, key, version)
    if len(data) != receipt["package_size"] or sha256(data) != receipt["package_sha256"]:
        raise ValueError("Retained evidence content differs")
    retained = client.get_object_retention(
        Bucket=bucket, Key=key, VersionId=version,
    ).get("Retention", {})
    expiry = retained.get("RetainUntilDate")
    if (retained.get("Mode") not in {"GOVERNANCE", "COMPLIANCE"}
            or not isinstance(expiry, datetime) or expiry.tzinfo is None
            or expiry <= datetime.now(timezone.utc)):
        raise ValueError("Retained object version lacks active retention")
    require_anonymous_denial(anonymous, bucket, key, version)
    return data


def retain(client: Any, anonymous: Any, package: bytes,
           evidence_id: str, config: Mapping[str, Any],
           config_sha: str) -> dict[str, Any]:
    """Write one content-addressed package, then verify exact retained version.

    Args:
        client: Explicitly authorized custody writer.
        anonymous: Unsigned read client.
        package: Already structurally checked, approved immutable bytes.
        evidence_id: Canonical SAGE evidence identifier.
        config: Approved private destination.
        config_sha: Exact approved destination digest.

    Caller must establish operator upload approval and private classification.
    No delete, retention change, Git or signer operation is performed.
    """
    qualify(client, anonymous, config)
    digest = sha256(package)
    key = f"sage-private/packages/{evidence_id}/{digest}.zip"
    try:
        response = client.put_object(
            Bucket=config["bucket"], Key=key, Body=package,
            ContentType="application/zip", IfNoneMatch="*",
        )
    except Exception as exc:
        if error_code(exc) not in {"PreconditionFailed", "412"}:
            raise
        # Reconcile an earlier successful content-addressed write.
        response = client.head_object(Bucket=config["bucket"], Key=key)
    version = response.get("VersionId")
    if not isinstance(version, str) or version in {"", "null"}:
        raise RuntimeError("Upload may exist; version missing; reconcile, do not retry")
    receipt = {
        "schema": "sage-private-evidence-custody-v1",
        "classification": "internal", "evidence_id": evidence_id,
        "package_sha256": digest, "package_size": len(package),
        "destination_sha256": config_sha, "bucket": config["bucket"],
        "key": key, "version_id": version,
    }
    verified_version(client, anonymous, receipt, config, config_sha)
    return receipt


def planning_readiness(repo: Path) -> dict[str, Any]:
    """Observe configured custody at planning time, without evidence egress.

    Args:
        repo: Repository whose public tree must not hold private configuration.
    """
    names = ("SAGE_PRIVATE_CUSTODY_CONFIG", "SAGE_PRIVATE_CUSTODY_SHA256",
             "SAGE_PRIVATE_CUSTODY_PROFILE")
    path, digest, profile = (os.environ.get(name) for name in names)
    result = {"storage_readiness": "not-configured",
              "attestation_readiness": "not-established",
              "independent_custody": "not-established",
              "upload_authorized": False, "publication_authorized": False}
    if not all((path, digest, profile)):
        return result
    try:
        outside_git(Path(path), repo)
        config = load_destination(Path(path), digest)
        client, anonymous = clients(config, profile)
        return qualify(client, anonymous, config)
    except Exception as exc:
        result.update(storage_readiness="blocked", reason=type(exc).__name__)
        return result


def outside_git(path: Path, repo: Path) -> Path:
    """Keep private input/output outside any discovered Git working tree.

    Args:
        path: Private path to inspect.
        repo: Current authoritative repository.
    """
    resolved = path.expanduser().resolve()
    if resolved.is_relative_to(repo.resolve()):
        raise PermissionError("Private evidence must remain outside Git")
    if any((parent / ".git").exists() for parent in resolved.parents):
        raise PermissionError("Private evidence must remain outside Git")
    return resolved

"""Reconcile the approved private evidence bucket; never transfer evidence."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Tuple

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parent.parent
BUCKET = "sage-private-evidence"
ENDPOINT = "https://192.168.2.23:9000"
CANARY_KEY = "sage-private/qualification-canary"
CANARY = b"Kalaxy3 private evidence qualification canary v1\n"
RETENTION = {"Mode": "GOVERNANCE", "Days": 365}


def require(condition: bool, message: str) -> None:
    """Reject an unqualified condition using a non-secret message."""
    if not condition:
        raise RuntimeError(message)


def error_code(error: Exception) -> str:
    """Return only the service error code, never request or response data."""
    return str(getattr(error, "response", {}).get("Error", {}).get("Code", ""))


def validate_ca(path: Path) -> None:
    """Compare previously qualified CA bytes with the current trust bundle."""
    value = subprocess.run(
        ["kubectl", "--kubeconfig", str(ROOT / "kubeconfig-kalaxy3.yaml"),
         "--context", "default", "-n", "minio", "get", "configmap",
         "kalaxy3-service-ca", "-o", "json"],
        capture_output=True, check=True, timeout=30,
    )
    live = json.loads(value.stdout)["data"]["ca.crt"].encode()
    require(path.read_bytes().strip() == live.strip(),
            "Previously qualified CA differs from live service trust")


def root_credentials() -> Dict[str, str]:
    """Retrieve existing OpenBao credentials through the admitted adapter."""
    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts/openbao-credential-reader.py"),
         "ansible"], capture_output=True, timeout=360, check=False,
    )
    require(result.returncode == 0, "Scoped OpenBao credential retrieval failed")
    record = json.loads(result.stdout)
    require(set(record) == {"minio_root_user", "minio_root_password"},
            "Unexpected root credential fields")
    require(all(isinstance(v, str) and v for v in record.values()),
            "Invalid credential record")
    return record


def clients(ca: Path) -> Tuple[Any, Any]:
    """Construct TLS-verifying admin and anonymous clients without profiles."""
    import boto3
    from botocore import UNSIGNED
    from botocore.config import Config

    require(boto3.__version__ == "1.40.45", "PR93 boto3 pin required")
    validate_ca(ca)
    cred = root_credentials()
    common = {
        "endpoint_url": ENDPOINT, "verify": str(ca), "region_name": "us-east-1",
    }
    settings = {
        "s3": {"addressing_style": "path"}, "connect_timeout": 5,
        "read_timeout": 30, "retries": {"max_attempts": 0},
        "proxies": {},
    }
    admin = boto3.client(
        "s3", aws_access_key_id=cred["minio_root_user"],
        aws_secret_access_key=cred["minio_root_password"],
        config=Config(**settings), **common,
    )
    anonymous = boto3.client(
        "s3", aws_access_key_id="anonymous", aws_secret_access_key="anonymous",
        config=Config(signature_version=UNSIGNED, **settings), **common,
    )
    return admin, anonymous


def exists(client: Any) -> bool:
    """Distinguish absent bucket from authorization and transport failures."""
    try:
        client.head_bucket(Bucket=BUCKET)
    except Exception as exc:
        if error_code(exc) in {"404", "NoSuchBucket", "NotFound"}:
            return False
        raise
    return True


def check_policy(client: Any) -> None:
    """Require the identity-only PR93 contract; never remove a policy."""
    try:
        client.get_bucket_policy(Bucket=BUCKET)
    except Exception as exc:
        if error_code(exc) == "NoSuchBucketPolicy":
            return
        raise
    raise RuntimeError("Unexpected bucket policy; no policy changed")


def check_retention(client: Any) -> None:
    """Require exact versioning and default retention, without weakening it."""
    require(client.get_bucket_versioning(Bucket=BUCKET)["Status"] == "Enabled",
            "Bucket versioning not enabled")
    config = client.get_object_lock_configuration(
        Bucket=BUCKET)["ObjectLockConfiguration"]
    require(config.get("ObjectLockEnabled") == "Enabled", "Object Lock absent")
    require(config.get("Rule", {}).get("DefaultRetention") == RETENTION,
            "Retention mismatch; do not alter existing bucket automatically")


def reconcile_bucket(client: Any) -> bool:
    """Create only an absent bucket; refuse an existing incompatible bucket."""
    created = not exists(client)
    if created:
        client.create_bucket(Bucket=BUCKET, ObjectLockEnabledForBucket=True)
        client.put_object_lock_configuration(
            Bucket=BUCKET, ObjectLockConfiguration={
                "ObjectLockEnabled": "Enabled",
                "Rule": {"DefaultRetention": RETENTION},
            },
        )
    check_policy(client)
    check_retention(client)
    return created


def canary_version(client: Any) -> Tuple[str, bool]:
    """Create a fixed non-sensitive canary conditionally, or read it back."""
    created = False
    try:
        response = client.head_object(Bucket=BUCKET, Key=CANARY_KEY)
    except Exception as exc:
        if error_code(exc) not in {"404", "NoSuchKey", "NotFound"}:
            raise
        try:
            response = client.put_object(
                Bucket=BUCKET, Key=CANARY_KEY, Body=CANARY,
                ContentType="text/plain", IfNoneMatch="*",
            )
            created = True
        except Exception as conflict:
            if error_code(conflict) not in {"412", "PreconditionFailed"}:
                raise
            response = client.head_object(Bucket=BUCKET, Key=CANARY_KEY)
    version = response.get("VersionId")
    require(isinstance(version, str) and version not in {"", "null"},
            "Canary version absent; reconcile before retry")
    return version, created


def verify_canary(client: Any, anonymous: Any, version: str) -> None:
    """Verify version-bound canary bytes, retention and anonymous refusal."""
    args = {"Bucket": BUCKET, "Key": CANARY_KEY, "VersionId": version}
    response = client.get_object(**args)
    body = response["Body"]
    try:
        require(response.get("VersionId") == version, "Canary version mismatch")
        require(body.read(len(CANARY) + 1) == CANARY, "Canary bytes mismatch")
    finally:
        body.close()
    retention = client.get_object_retention(**args)["Retention"]
    expiry = retention.get("RetainUntilDate")
    require(retention.get("Mode") == "GOVERNANCE"
            and isinstance(expiry, datetime) and expiry.tzinfo is not None
            and expiry > datetime.now(timezone.utc), "Canary retention inactive")
    try:
        response = anonymous.get_object(**args)
    except Exception as exc:
        require(error_code(exc) in {"403", "Forbidden", "AccessDenied"},
                "Anonymous refusal not demonstrated")
        return
    response["Body"].close()
    raise RuntimeError("Anonymous access possible")


def write_candidate(output: Path, authority: str, version: str) -> str:
    """Write an owner-only, immutable candidate PR93 destination config."""
    path = output.expanduser().resolve()
    require(not path.is_relative_to(REPO.resolve()), "Output inside repository")
    require(not any((p / ".git").exists() for p in path.parents),
            "Output must remain outside Git")
    require(path.parent.is_dir() and not path.exists(), "Use a new output path")
    document = {
        "schema": "sage-private-evidence-destination-v1",
        "endpoint": ENDPOINT, "bucket": BUCKET,
        "canary_version": version, "canary_sha256": hashlib.sha256(CANARY).hexdigest(),
        "authority_reference": authority,
    }
    data = (json.dumps(document, indent=2, sort_keys=True) + "\n").encode()
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "wb") as stream:
        stream.write(data)
    return hashlib.sha256(data).hexdigest()


def main() -> int:
    """Execute only an explicitly authorized administrative activation."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ca", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--authority", required=True)
    parser.add_argument("--activate", choices=[BUCKET], required=True)
    args = parser.parse_args()
    try:
        require(bool(args.authority.strip()), "Authority reference required")
        out = args.output.expanduser().resolve()
        require(not out.exists() and out.parent.is_dir()
                and not out.is_relative_to(REPO.resolve())
                and not any((p / ".git").exists() for p in out.parents),
                "Specify a new destination config outside Git")
        admin, anonymous = clients(args.ca)
        created = reconcile_bucket(admin)
        version, canary_created = canary_version(admin)
        verify_canary(admin, anonymous, version)
        digest = write_candidate(out, args.authority, version)
        print(json.dumps({
            "changed": created or canary_created, "bucket": BUCKET,
            "retention_days": 365, "destination_candidate_sha256": digest,
            "storage_admin_readback": "passed",
            "role_separation": "not-qualified", "upload_authorized": False,
            "audit_authorized": False, "publication_authorized": False,
        }))
        return 0
    except Exception as exc:
        print("Private storage activation stopped: " + type(exc).__name__,
              file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

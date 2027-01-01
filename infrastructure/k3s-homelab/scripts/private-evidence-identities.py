"""Reconcile dedicated MinIO identities and OpenBao custody, not evidence."""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import secrets
import sys
from pathlib import Path
from typing import Any, Dict, Mapping

HERE = Path(__file__).resolve().parent
FILES = HERE.parent / "playbooks/files"
PKI = Path.home() / "Downloads/kalaxy3-service-pki-foundation-v2"
PINS = {
    "pki.py": "729e8c8e87157867b9355d73a7bc249811c2259144665ee0fcda276c838bb704",
    "vendor/snapshot.py": "80fe1531382421fbe125756438c78f944b728311f671ffe00e007243f31e5fc7",
    "vendor/transit_provision.py": "ddbeb30d62c69a47adc61b11a561dd307b724505fa4b5b57836a1bc61bfa2adf",
}
CLUSTER = "be3a2d27-891a-2739-3b9d-6ada856a9cf1"
ROLES = ("writer", "auditor")


def require(condition: bool, message: str) -> None:
    """Reject drift with a non-secret diagnostic describing the condition."""
    if not condition:
        raise RuntimeError(message)


def load(path: Path, name: str) -> Any:
    """Load the exact local source module at path."""
    spec = importlib.util.spec_from_file_location(name, path)
    require(spec is not None and spec.loader is not None, "Module unavailable")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def identity(role: str) -> str:
    """Return the fixed independent technical identity for a known role."""
    require(role in ROLES, "Unknown evidence role")
    return "sage-private-evidence-" + role


def kv_path(role: str) -> str:
    """Return the exact OpenBao KV v2 path for the designated role."""
    return "/v1/applications/data/sage/private-evidence/" + role


def desired_policy(role: str) -> Dict[str, Any]:
    """Read the existing admitted PR103 role policy, without modifying it."""
    identity(role)
    return json.loads((FILES / f"private-evidence-{role}-policy.json").read_text())


def policy_shape(value: Mapping[str, Any]) -> str:
    """Normalize only ordering of policy statements and set-valued fields."""
    result = []
    require(set(value) == {"Version", "Statement"}, "Unexpected policy schema")
    for entry in value["Statement"]:
        require(set(entry) == {"Effect", "Action", "Resource"},
                "Unexpected policy statement fields")
        statement = dict(entry)
        for key in ("Action", "Resource"):
            items = statement[key]
            statement[key] = sorted(items if isinstance(items, list) else [items])
        result.append(json.dumps(statement, sort_keys=True))
    return json.dumps([value["Version"], sorted(result)])


def policy_reconcile(admin: Any, role: str) -> bool:
    """Create a missing role policy; never replace a conflicting live policy."""
    name = identity(role)
    desired = desired_policy(role)
    existing = json.loads(admin.policy_list()) or {}
    changed = name not in existing
    if changed:
        admin.policy_add(name, policy=desired)
    actual = json.loads(admin.policy_info(name))
    require(policy_shape(actual) == policy_shape(desired),
            "MinIO policy differs from admitted role policy")
    return changed


def record_fields(record: Mapping[str, Any], role: str) -> Dict[str, str]:
    """Validate exact role-bound credentials without disclosing key values."""
    fields = record["data"]["data"]
    require(set(fields) == {"access_key", "secret_key"},
            "Unexpected role credential fields")
    require(fields["access_key"] == identity(role), "Credential role mismatch")
    require(isinstance(fields["secret_key"], str)
            and len(fields["secret_key"]) >= 32, "Invalid role credential")
    return dict(fields)


def custody_record(client: Any, role: str, user_exists: bool) -> bool:
    """Create absent KV credentials only; never replace or adopt unknown keys."""
    path = kv_path(role)
    status, record = client.call("GET", path, allowed=(200, 404))
    if status == 200:
        record_fields(record, role)
        return False
    require(not user_exists, "Existing MinIO user has no custody record")
    fields = {"access_key": identity(role), "secret_key": secrets.token_urlsafe(32)}
    client.call("POST", path, {"options": {"cas": 0}, "data": fields})
    _, verified = client.call("GET", path)
    require(record_fields(verified, role) == fields, "KV create readback mismatch")
    return True


def user_scope(info: Mapping[str, Any], role: str, allow_unbound: bool) -> bool:
    """Reject disabled users, groups and additional policies before binding."""
    require(info.get("status") == "enabled", "Role user not enabled")
    require(not info.get("memberOf"), "Role user has unexpected group")
    policy = info.get("policyName", "")
    require(policy == identity(role) or (allow_unbound and not policy),
            "Role user has unexpected policy")
    return policy == identity(role)


def s3_client(ca: Path, credentials: Mapping[str, str]) -> Any:
    """Construct a role-specific HTTPS data-plane client using memory only."""
    import boto3
    from botocore.config import Config

    require(boto3.__version__ == "1.40.45", "Expected boto3 pin")
    return boto3.client(
        "s3", endpoint_url="https://192.168.2.23:9000", verify=str(ca),
        region_name="us-east-1", aws_access_key_id=credentials["access_key"],
        aws_secret_access_key=credentials["secret_key"],
        config=Config(s3={"addressing_style": "path"}, proxies={},
                      connect_timeout=5, read_timeout=30, retries={"max_attempts": 0}),
    )


def user_reconcile(admin: Any, client: Any, role: str, ca: Path,
                   destination: Mapping[str, Any], storage: Any) -> bool:
    """Create an absent user, bind only its policy and verify live credential."""
    name = identity(role)
    _, record = client.call("GET", kv_path(role))
    fields = record_fields(record, role)
    users = json.loads(admin.user_list()) or {}
    created = name not in users
    if created:
        admin.user_add(name, fields["secret_key"])
    info = json.loads(admin.user_info(name))
    bound = user_scope(info, role, allow_unbound=True)
    if not bound:
        admin.attach_policy([name], user=name)
    user_scope(json.loads(admin.user_info(name)), role, allow_unbound=False)
    role_client = s3_client(ca, fields)
    storage.check_retention(role_client)
    storage.check_policy(role_client)
    args = {"Bucket": storage.BUCKET, "Key": storage.CANARY_KEY,
            "VersionId": destination["canary_version"]}
    response = role_client.get_object(**args)
    try:
        require(response.get("VersionId") == destination["canary_version"]
                and hashlib.sha256(response["Body"].read()).hexdigest()
                == destination["canary_sha256"], "Role canary readback mismatch")
    finally:
        response["Body"].close()
    require(role_client.get_object_retention(**args)["Retention"]["Mode"]
            == "GOVERNANCE", "Role retention readback mismatch")
    return created or not bound


def admin_client(ca: Path, storage: Any) -> Any:
    """Reuse the admitted root reader only inside authorized administration."""
    from importlib.metadata import version
    from minio.credentials import StaticProvider
    from minio.minioadmin import MinioAdmin
    from urllib3 import PoolManager

    require(version("minio") == "7.2.20", "Expected MinIO SDK pin")
    storage.validate_ca(ca)
    values = storage.root_credentials()
    return MinioAdmin(
        endpoint="192.168.2.23:9000",
        credentials=StaticProvider(values["minio_root_user"],
                                   values["minio_root_password"]),
        secure=True, region="us-east-1",
        http_client=PoolManager(cert_reqs="CERT_REQUIRED", ca_certs=str(ca)),
    )


def load_pki() -> Any:
    """Reuse the exact prior qualified administrative custody helper."""
    for filename, digest in PINS.items():
        require(hashlib.sha256((PKI / filename).read_bytes()).hexdigest() == digest,
                "Existing custody helper differs from qualified source")
    return load(PKI / "pki.py", "private_identity_pki")


def reconcile(args: argparse.Namespace) -> None:
    """Provision custody first, back it up, then create and verify IAM identities."""
    raw = args.destination.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == args.destination_sha256,
            "Destination candidate digest mismatch")
    destination = json.loads(raw)
    require(destination["bucket"] == "sage-private-evidence"
            and destination["endpoint"] == "https://192.168.2.23:9000",
            "Unexpected destination")
    storage = load(HERE / "private-evidence-storage.py", "private_storage")
    pki = load_pki()
    pki.KUBECONFIG = HERE.parent / "kubeconfig-kalaxy3.yaml"
    pki.prepare_local()
    admin = admin_client(args.ca, storage)
    with pki.connection() as (client, cluster):
        require(cluster == CLUSTER, "Unexpected OpenBao cluster")
        mounts = pki.api_data(client, "GET", "/v1/sys/mounts")
        require(mounts["applications/"]["options"]["version"] == "2",
                "Expected applications KV v2")
        pki.snapshot(client, "private-evidence-identities-before")
        users = json.loads(admin.user_list()) or {}
        for role in ROLES:
            policy_reconcile(admin, role)
            custody_record(client, role, identity(role) in users)
        saved = pki.snapshot(client, "private-evidence-identity-custody")
        for role in ROLES:
            user_reconcile(admin, client, role, args.ca, destination, storage)
        receipt = {"roles": list(ROLES), "technical_identity_readback": "pass",
                   "custody_snapshot_sha256": saved["sha256"],
                   "independent_administration": "not-established",
                   "cross_role_negative_access": "not-tested",
                   "private_upload_authorized": False}
        pki.write_json(args.output, receipt)
        print(json.dumps(receipt, sort_keys=True))


def inspect_iam(ca: Path) -> None:
    """Read exact IAM policy and user scopes without OpenBao admin custody."""
    storage = load(HERE / "private-evidence-storage.py", "private_storage")
    admin = admin_client(ca, storage)
    for role in ROLES:
        name = identity(role)
        require(policy_shape(json.loads(admin.policy_info(name)))
                == policy_shape(desired_policy(role)), "Role policy drift")
        user_scope(json.loads(admin.user_info(name)), role, allow_unbound=False)
    print(json.dumps({"technical_iam_scope": "pass",
                      "independent_administration": "not-established",
                      "private_upload_authorized": False}))


def main() -> int:
    """Require explicit operator activation; never print credential exceptions."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ca", type=Path, required=True)
    parser.add_argument("--destination", type=Path)
    parser.add_argument("--destination-sha256")
    parser.add_argument("--output")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--activate", choices=["technical-identities"])
    mode.add_argument("--inspect-iam", action="store_true")
    args = parser.parse_args()
    try:
        if args.inspect_iam:
            inspect_iam(args.ca)
            return 0
        require(sys.stdin.isatty(), "Administrative activation requires a terminal")
        require(args.destination and args.destination_sha256 and args.output,
                "Exact candidate and output required")
        args.output = Path(args.output)
        out = args.output.resolve()
        require(out.parent.is_dir() and not out.exists()
                and not any((parent / ".git").exists() for parent in out.parents),
                "Use a new private output outside Git")
        reconcile(args)
        return 0
    except Exception as error:
        print("Identity reconciliation stopped: " + type(error).__name__,
              file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

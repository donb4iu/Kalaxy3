"""Role-bound passwordless evidence access through existing OpenBao readers."""
from __future__ import annotations

import argparse
import configparser
import json
import os
import shlex
import sys
import uuid
from pathlib import Path
from typing import Any, Dict

from importlib.util import module_from_spec, spec_from_file_location

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]


def load(path: Path, name: str) -> Any:
    """Load a specific admitted sibling or repository module."""
    spec = spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError("Required source unavailable")
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


identities = load(HERE / "private-evidence-identities.py", "identities")
reviewer = load(HERE / "sage-review.py", "evidence_reviewer_reuse")
reader = reviewer.reader
ROLES = identities.ROLES


def namespace(role: str) -> str:
    """Return a dedicated namespace for one of the two technical roles."""
    identities.identity(role)
    return "sage-evidence-" + role


def role_name(role: str) -> str:
    """Return the matching workload service-account and OpenBao role name."""
    return "kalaxy3-" + namespace(role) + "-credential-reader"


def secret_path(role: str) -> str:
    """Return the exact role-specific KV API policy path."""
    return identities.kv_path(role).removeprefix("/v1/")


def desired(role: str) -> Dict[str, Any]:
    """Adapt the existing admitted Reviewer reader contract, not its secret."""
    template = json.loads(reviewer.CONFIG.read_text())
    source_name = reviewer.NAME
    target_name = role_name(role)
    replacements = {
        source_name: target_name,
        source_name + "-ingress": target_name + "-ingress",
        source_name + "-isolation": target_name + "-isolation",
        reviewer.NAMESPACE: namespace(role),
        reviewer.AUDIENCE: "vault://" + namespace(role) + "/credential-reader",
    }
    encoded = json.dumps(template)
    for old, new in replacements.items():
        encoded = encoded.replace(json.dumps(old), json.dumps(new))
    config = json.loads(encoded)
    config["openbao"]["policy"] = (
        f'path "{secret_path(role)}" {{\n    capabilities = ["read"]\n}}'
    )
    identities.require(config["openbao"]["name"] == target_name,
                       "Reader template name mismatch")
    return config


def prepare() -> None:
    """Reconcile ownership-bound public resources for both reader namespaces."""
    ca = reader.public_ca()
    for role in ROLES:
        config = desired(role)
        reviewer.apply_owned({
            "apiVersion": "v1", "kind": "Namespace",
            "metadata": {"name": namespace(role),
                         "labels": {"kalaxy3.io/managed-by": reviewer.MANAGER}},
        })
        for item in config["resources"]:
            reviewer.apply_owned(item)
        reviewer.apply_owned({
            "apiVersion": "v1", "kind": "ConfigMap",
            "metadata": {"name": reviewer.CA_NAME, "namespace": namespace(role),
                         "labels": {"kalaxy3.io/managed-by": reviewer.MANAGER}},
            "data": {"ca.crt": ca},
        })
    print("PASS: Separate evidence reader resources reconciled")


def ensure(client: Any, path: str, desired_data: Dict[str, Any]) -> None:
    """Create a missing role or policy; reject any conflicting readback."""
    status, current = client.call("GET", path, allowed=(200, 404))
    if status == 404:
        client.call("POST", path, desired_data)
        _, current = client.call("GET", path)
    data = current["data"]
    for key, value in desired_data.items():
        actual = data.get(key)
        if key == "policy" and isinstance(actual, str):
            actual, value = actual.strip(), value.strip()
        identities.require(actual == value, "OpenBao reader scope mismatch")
    identities.require(not data.get("bound_service_account_namespace_selector"),
                       "Unexpected OpenBao namespace selector")


def configure(output: Path) -> None:
    """Create only role ACL and auth bindings within existing protected custody."""
    pki = identities.load_pki()
    pki.KUBECONFIG = HERE.parent / "kubeconfig-kalaxy3.yaml"
    pki.prepare_local()
    with pki.connection() as (client, cluster):
        identities.require(cluster == identities.CLUSTER, "Wrong OpenBao cluster")
        mounts = pki.api_data(client, "GET", "/v1/sys/mounts")
        auth = pki.api_data(client, "GET", "/v1/sys/auth")
        identities.require(mounts["applications/"]["options"]["version"] == "2"
                           and auth["kubernetes/"]["type"] == "kubernetes",
                           "Expected existing OpenBao mounts")
        for role in ROLES:
            _, current = client.call("GET", identities.kv_path(role))
            identities.record_fields(current, role)
        pki.snapshot(client, "private-evidence-access-before")
        for role in ROLES:
            config = desired(role)["openbao"]
            ensure(client, "/v1/sys/policies/acl/" + config["name"],
                   {"policy": config["policy"]})
            ensure(client, "/v1/auth/kubernetes/role/" + config["name"],
                   config["role"])
        saved = pki.snapshot(client, "private-evidence-access-configured")
        result = {"roles": list(ROLES), "snapshot_sha256": saved["sha256"],
                  "role_bindings": "configured",
                  "independent_administration": "not-established",
                  "private_upload_authorized": False}
        write_new(output, json.dumps(result, sort_keys=True) + "\n")
        print(json.dumps(result, sort_keys=True))


def pod(role: str, name: str) -> Dict[str, Any]:
    """Reuse the admitted confined ephemeral reader pod with distinct identity."""
    obj = reader.pod_manifest(name)
    obj["metadata"].update(namespace=namespace(role), labels={
        "app": role_name(role), "kalaxy3.io/managed-by": reviewer.MANAGER,
    })
    spec = obj["spec"]
    spec["serviceAccountName"] = role_name(role)
    spec["volumes"][0]["projected"]["sources"][0]["serviceAccountToken"][
        "audience"] = desired(role)["openbao"]["role"]["audience"]
    return obj


def read_command(role: str) -> str:
    """Require positive role read plus explicit HTTP 403 on unrelated paths."""
    other = next(item for item in ROLES if item != role)
    paths = [secret_path(other), "applications/data/minio/root",
             "applications/data/sage/openwebui-review", "sys/auth"]
    negatives = " ".join(shlex.quote(path) for path in paths)
    return f'''
set -eu
unset BAO_TOKEN VAULT_TOKEN
BAO_TOKEN="$(bao write -field=token auth/kubernetes/login role={role_name(role)} jwt=@/run/identity/token)"
test -n "$BAO_TOKEN"
export BAO_TOKEN
for path in {negatives}; do
    if result="$(bao read -format=json "$path" 2>&1)"; then
        exit 41
    fi
    printf '%s' "$result" | grep -Eq 'Code: 403([^0-9]|$)' || exit 42
    unset result
done
exec bao read -format=json {secret_path(role)}
'''.strip()


def retrieve(role: str) -> Dict[str, str]:
    """Return only the validated role credential through captured exec stdout."""
    scope = ["-n", namespace(role)]
    ca = reader.document([*scope, "get", "configmap", reviewer.CA_NAME,
                          "-o", "json"], "Evidence reader CA readback")
    identities.require(ca["data"]["ca.crt"] == reader.CA.read_text(),
                       "Evidence reader CA pin mismatch")
    name = role_name(role) + "-" + uuid.uuid4().hex[:8]
    try:
        reader.kubectl(["create", "-f", "-"], json.dumps(pod(role, name)).encode(),
                       "Evidence reader creation")
        reader.kubectl([*scope, "wait", "--for=condition=Ready", "pod/" + name,
                        "--timeout=90s"], label="Evidence reader readiness")
        raw = reader.kubectl([*scope, "exec", name, "-c", "reader", "--",
                             "/bin/sh", "-ec", read_command(role)],
                            label="Scoped evidence read and negative access")
        return identities.record_fields(json.loads(raw), role)
    finally:
        reader.kubectl([*scope, "delete", "pod", name, "--ignore-not-found",
                        "--wait=true", "--timeout=45s"],
                       label="Evidence reader cleanup")


def credential(role: str) -> None:
    """Emit AWS credential-process JSON to the noninteractive SDK pipe only."""
    identities.require(not sys.stdout.isatty(), "SDK pipe required")
    values = retrieve(role)
    print(json.dumps({"Version": 1, "AccessKeyId": values["access_key"],
                      "SecretAccessKey": values["secret_key"]}))


def new_output(path: Path) -> Path:
    """Validate an unused output outside Git before any remote operation."""
    out = path.expanduser().resolve()
    identities.require(out.parent.is_dir() and not out.exists()
                       and not any((p / ".git").exists() for p in out.parents),
                       "New output outside Git required")
    return out


def write_new(path: Path, text: str) -> None:
    """Create a new private non-Git output and never replace an existing file."""
    out = new_output(path)
    fd = os.open(out, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as stream:
        stream.write(text)


def profile_name(role: str) -> str:
    """Return the explicit dedicated SDK profile for a known role."""
    identities.identity(role)
    return "sage-private-evidence-" + role


def profile_text() -> str:
    """Render exact credential-free AWS profiles for the current SDK Python."""
    from io import StringIO

    config = configparser.ConfigParser(interpolation=None)
    for role in ROLES:
        cmd = [sys.executable, str(Path(__file__).resolve()), "credential",
               "--role", role]
        config["profile " + profile_name(role)] = {
            "credential_process": shlex.join(cmd),
            "region": "us-east-1",
        }
    value = StringIO()
    config.write(value)
    return value.getvalue()


def profiles(output: Path) -> None:
    """Persist exact dedicated SDK profiles without storing any credentials."""
    write_new(output, profile_text())
    print("PASS: Separate SDK profiles created; no credentials stored")


def qualify(args: argparse.Namespace) -> None:
    """Qualify exact PR93 profiles and live denied writes to isolated keys."""
    storage = load(REPO / "scripts/sage/workflow/private_evidence.py",
                   "private_evidence_contract")
    config = storage.load_destination(args.destination, args.destination_sha256)
    identities.require(config["bucket"] == "sage-private-evidence"
                       and config["endpoint"] == "https://192.168.2.23:9000",
                       "Unexpected destination")
    identities.require(args.profiles.read_text() == profile_text(),
                       "SDK profile configuration drift")
    os.environ["AWS_CONFIG_FILE"] = str(args.profiles.resolve())
    os.environ["AWS_SHARED_CREDENTIALS_FILE"] = os.devnull
    os.environ["AWS_CA_BUNDLE"] = str(args.ca.resolve())
    from importlib.metadata import version
    identities.require(version("boto3") == "1.40.45", "Expected SDK pin")
    store = load(HERE / "private-evidence-storage.py", "evidence_storage")
    store.validate_ca(args.ca)
    for role in ROLES:
        authenticated, anonymous = storage.clients(config, profile_name(role))
        observed = storage.qualify(authenticated, anonymous, config)
        identities.require(observed["storage_readiness"] == "qualified",
                           "Role storage verification failed")
        verify_denied_put(authenticated, role, config["bucket"])
    result = {"storage_profiles": "pass", "openbao_cross_role_denial": "pass",
              "openbao_root_and_reviewer_denial": "pass",
              "auditor_package_put_denial": "pass",
              "writer_outside_package_put_denial": "pass",
              "independent_administration": "not-established",
              "private_upload_authorized": False}
    write_new(args.output, json.dumps(result, sort_keys=True) + "\n")
    print(json.dumps(result, sort_keys=True))


def verify_denied_put(client: Any, role: str, bucket: str) -> None:
    """Use non-sensitive unique keys only; never overwrite or delete evidence."""
    prefix = ("sage-private/packages/" if role == "auditor" else "sage-private/")
    key = prefix + "qualification-negative-" + uuid.uuid4().hex + ".txt"
    try:
        client.put_object(Bucket=bucket, Key=key,
                          Body=b"Non-sensitive denial qualification\n",
                          IfNoneMatch="*")
    except Exception as error:
        code = getattr(error, "response", {}).get("Error", {}).get("Code")
        identities.require(code in {"AccessDenied", "403", "Forbidden"},
                           "Expected explicit S3 authorization denial")
        return
    raise RuntimeError("Unexpected write permission; synthetic object may remain")


def main() -> int:
    """Run public setup, authorized custody, SDK handoff, or qualification."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("prepare", "configure", "credential",
                                        "profiles", "qualify"))
    parser.add_argument("--role", choices=ROLES)
    for name in ("output", "profiles", "destination", "ca"):
        parser.add_argument("--" + name, type=Path)
    parser.add_argument("--destination-sha256")
    args = parser.parse_args()
    try:
        if args.mode == "prepare":
            prepare()
        elif args.mode == "configure":
            identities.require(sys.stdin.isatty() and args.output is not None,
                               "Administrative terminal and output required")
            new_output(args.output)
            configure(args.output)
        elif args.mode == "credential":
            credential(args.role)
        elif args.mode == "profiles":
            profiles(args.output)
        else:
            identities.require(all((args.output, args.profiles, args.ca,
                                    args.destination, args.destination_sha256)),
                               "Exact qualification inputs required")
            new_output(args.output)
            qualify(args)
        return 0
    except Exception as error:
        print("Evidence access stopped: " + type(error).__name__, file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

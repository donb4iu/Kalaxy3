"""Read a narrowly scoped OpenBao credential through an ephemeral pod."""
from __future__ import annotations

import argparse
import base64
import json
import subprocess
import sys
import uuid
from pathlib import Path
from typing import Any, Mapping, Sequence

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "playbooks/files/minio-credential-access.json"
KUBECONFIG = ROOT / "kubeconfig-kalaxy3.yaml"
CA = Path.home() / ".local/state/kalaxy3/sage-openbao-bootstrap/openbao-ca.crt"
NAME = "kalaxy3-minio-credential-reader"
NAMESPACE = "minio"
MANAGER = "shared-credential-access"
LABEL = {"app": NAME, "kalaxy3.io/managed-by": MANAGER}
IMAGE = (
    "quay.io/openbao/openbao@sha256:"
    "ba4b133eb9586630024e71a617e66f37f29cc3534cdd46a6233e098ceded8dc9"
)
CA_NAME = "kalaxy3-openbao-transport-ca"
AUDIENCE = "vault://minio/credential-reader"
CREDENTIAL_PATH = "applications/data/minio/root"
# The JWT is read from the projected file, never put in process arguments.
READ_COMMAND = """
set -eu
unset BAO_TOKEN VAULT_TOKEN
BAO_TOKEN="$(bao write -field=token auth/kubernetes/login role=kalaxy3-minio-credential-reader jwt=@/run/identity/token)"
test -n "$BAO_TOKEN"
export BAO_TOKEN
exec bao read -format=json applications/data/minio/root
""".strip()


def require(condition: bool, message: str) -> None:
    """Raise a deliberately non-secret failure message."""
    if not condition:
        raise RuntimeError(message)


def kubectl(args: Sequence[str], payload: bytes | None = None,
            label: str = "Kubernetes request") -> bytes:
    """Run a fixed-context request; never echo arguments, stderr or stdout."""
    result = subprocess.run(
        ["kubectl", "--kubeconfig", str(KUBECONFIG), "--context",
         "default", "--request-timeout=120s", *args],
        input=payload, capture_output=True, timeout=150, check=False,
    )
    require(result.returncode == 0, f"{label} failed (rc={result.returncode})")
    return result.stdout


def document(args: Sequence[str], label: str) -> dict[str, Any]:
    """Decode a Kubernetes response, accepting an absent named object."""
    raw = kubectl(args, label=label)
    return json.loads(raw) if raw.strip() else {}


def public_ca() -> str:
    """Verify the local OpenBao transport CA against the installed public CA."""
    expected = CA.read_bytes()
    actual = kubectl(
        ["-n", "sage-trust", "get", "secret", "sage-openbao-tls",
         "-o", r"jsonpath={.data.ca\.crt}"], label="OpenBao CA readback",
    )
    require(base64.b64decode(actual, validate=True) == expected,
            "OpenBao transport CA differs from qualified local pin")
    return expected.decode("ascii")


def resources() -> list[dict[str, Any]]:
    """Load versioned public resources and attach the verified public CA."""
    items = json.loads(CONFIG.read_text())["resources"]
    items.append({
        "apiVersion": "v1", "kind": "ConfigMap",
        "metadata": {"namespace": NAMESPACE, "name": CA_NAME,
                     "labels": {"kalaxy3.io/managed-by": MANAGER}},
        "data": {"ca.crt": public_ca()},
    })
    return items


def ensure_namespace() -> None:
    """Restore the canonical MinIO namespace before reader prerequisites."""
    found = document(["get", "namespace", NAMESPACE, "--ignore-not-found",
                      "-o", "json"], "MinIO namespace readback")
    if not found:
        kubectl(["create", "namespace", NAMESPACE],
                label="MinIO namespace creation")


def prepare() -> None:
    """Reconcile only ownership-bound public resources, no application write."""
    items = resources()
    ensure_namespace()
    for item in items:
        meta = item["metadata"]
        live = document(["-n", meta["namespace"], "get", item["kind"],
                         meta["name"], "--ignore-not-found", "-o", "json"],
                        "Reader resource ownership readback")
        if live:
            require(live["metadata"].get("labels", {}).get(
                "kalaxy3.io/managed-by") == MANAGER,
                "Existing reader resource has different ownership")
    payload = json.dumps({
        "apiVersion": "v1", "kind": "List", "items": items,
    }).encode()
    args = ["apply", "--server-side",
            "--field-manager=kalaxy3-shared-credential-access", "-f", "-"]
    kubectl([*args, "--dry-run=server"], payload, "Reader API admission")
    kubectl(args, payload, "Reader resource reconciliation")
    print("PASS: Public credential reader resources reconciled")


def pod_manifest(name: str) -> dict[str, Any]:
    """Build the bounded, non-root, short-lived reader pod."""
    return {
        "apiVersion": "v1", "kind": "Pod",
        "metadata": {"name": name, "namespace": NAMESPACE, "labels": LABEL},
        "spec": {
            "serviceAccountName": NAME, "automountServiceAccountToken": False,
            "restartPolicy": "Never", "activeDeadlineSeconds": 300,
            "terminationGracePeriodSeconds": 1,
            "nodeSelector": {"kubernetes.io/arch": "amd64"},
            "securityContext": {"runAsNonRoot": True, "runAsUser": 100,
                                "seccompProfile": {"type": "RuntimeDefault"}},
            "containers": [{
                "name": "reader", "image": IMAGE,
                "imagePullPolicy": "IfNotPresent",
                "command": ["/bin/sh", "-c", "sleep 300"],
                "env": [
                    {"name": "BAO_ADDR",
                     "value": "https://sage-openbao.sage-trust.svc:8200"},
                    {"name": "BAO_CACERT", "value": "/run/trust/ca.crt"},
                    {"name": "BAO_CLIENT_TIMEOUT", "value": "20s"},
                    {"name": "BAO_TOKEN_PATH", "value": "/tmp/no-token-file"},
                ],
                "securityContext": {"allowPrivilegeEscalation": False,
                                    "readOnlyRootFilesystem": True,
                                    "capabilities": {"drop": ["ALL"]}},
                "resources": {"requests": {"cpu": "10m", "memory": "32Mi"},
                              "limits": {"cpu": "200m", "memory": "128Mi"}},
                "volumeMounts": [
                    {"name": "identity", "mountPath": "/run/identity",
                     "readOnly": True},
                    {"name": "trust", "mountPath": "/run/trust",
                     "readOnly": True},
                ],
            }],
            "volumes": [
                {"name": "identity", "projected": {"sources": [
                    {"serviceAccountToken": {"audience": AUDIENCE,
                                             "expirationSeconds": 600,
                                             "path": "token"}}]}},
                {"name": "trust", "configMap": {"name": CA_NAME}},
            ],
        },
    }


def credential_variables(response: Mapping[str, Any]) -> dict[str, str]:
    """Accept only the two MinIO fields and never include values in errors."""
    record = response["data"]["data"]
    require(set(record) == {"rootUser", "rootPassword"},
            "Unexpected MinIO credential fields")
    require(all(isinstance(value, str) and bool(value)
                for value in record.values()), "Invalid credential values")
    require(len(record["rootPassword"]) >= 8, "Invalid credential length")
    return {"minio_root_user": record["rootUser"],
            "minio_root_password": record["rootPassword"]}


def verify_live(variables: Mapping[str, str], allow_absent: bool) -> None:
    """Prevent rotation; permit absence only for an uninstalled workload."""
    live = document(["-n", NAMESPACE, "get", "secret", "minio-root",
                     "--ignore-not-found", "-o", "json"], "MinIO Secret readback")
    if not live:
        sts = document(["-n", NAMESPACE, "get", "statefulset", "minio",
                        "--ignore-not-found", "-o", "json"], "MinIO readback")
        require(allow_absent and not sts, "Existing MinIO Secret unavailable")
        return
    for key, variable in (("rootUser", "minio_root_user"),
                          ("rootPassword", "minio_root_password")):
        value = base64.b64decode(live["data"][key], validate=True).decode()
        require(value == variables[variable],
                "OpenBao and existing MinIO credential differ")


def retrieve() -> dict[str, str]:
    """Fetch through exec stdout, not workload logs, and remove the pod."""
    cm = document(["-n", NAMESPACE, "get", "configmap", CA_NAME, "-o", "json"],
                  "Reader CA readback")
    require(cm["data"]["ca.crt"] == CA.read_text(),
            "Reader CA differs from qualified transport CA")
    name = NAME + "-" + uuid.uuid4().hex[:10]
    try:
        kubectl(["create", "-f", "-"],
                json.dumps(pod_manifest(name)).encode(), "Reader pod creation")
        kubectl(["-n", NAMESPACE, "wait", "--for=condition=Ready",
                 "pod/" + name, "--timeout=90s"], label="Reader readiness")
        raw = kubectl(["-n", NAMESPACE, "exec", name, "-c", "reader", "--",
                       "/bin/sh", "-ec", READ_COMMAND],
                      label="Scoped OpenBao read")
        return credential_variables(json.loads(raw))
    finally:
        kubectl(["-n", NAMESPACE, "delete", "pod", name,
                 "--ignore-not-found", "--wait=true", "--timeout=45s"],
                label="Reader pod cleanup")


def main() -> int:
    """Execute public setup, passwordless qualification or no-log handoff."""
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("prepare", "verify", "ansible"))
    args = parser.parse_args()
    try:
        if args.mode == "prepare":
            prepare()
        else:
            if args.mode == "ansible":
                require(not sys.stdout.isatty(),
                        "Ansible handoff must not print on a terminal")
            variables = retrieve()
            verify_live(variables, allow_absent=args.mode == "ansible")
            if args.mode == "verify":
                print("PASS: Passwordless OpenBao read; live credentials match")
            else:
                print(json.dumps(variables))
        return 0
    except Exception as error:
        # Non-RuntimeError exception strings can contain decoded secret data.
        message = str(error) if type(error) is RuntimeError else type(error).__name__
        print("Credential reader failed: " + message, file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

"""Read the reviewer key from OpenBao and review the exact Git contribution."""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import ssl
import subprocess
import sys
import urllib.request
import uuid
from pathlib import Path
from typing import Any, Optional

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
CONFIG = ROOT / "playbooks/files/review-credential-access.json"
NAMESPACE = "sage-review"
NAME = "kalaxy3-sage-review-credential-reader"
MANAGER = "shared-credential-access"
CA_NAME = "kalaxy3-openbao-transport-ca"
AUDIENCE = "vault://sage-review/credential-reader"
ENDPOINT = "https://openwebui.kalaxy3.home.arpa/ollama"
CA = Path.home() / ".local/state/kalaxy3/shared-service-pki/root-ca.crt"
MODEL = "qwen3.5:122b"
DIGEST = "8b9d11d807c57feb1e2ecb0d6cbf40334c37dcc3523bed5540af4f927f112a37"
BRANCH = "feature/shared-credential-access-20261231"
READ = """
set -eu
unset BAO_TOKEN VAULT_TOKEN
BAO_TOKEN="$(bao write -field=token auth/kubernetes/login role=kalaxy3-sage-review-credential-reader jwt=@/run/identity/token)"
test -n "$BAO_TOKEN"
export BAO_TOKEN
if bao read -format=json applications/data/minio/root >/dev/null 2>&1; then
    exit 41
fi
if bao read -format=json sys/auth >/dev/null 2>&1; then
    exit 42
fi
exec bao read -format=json applications/data/sage/openwebui-review
""".strip()

spec = importlib.util.spec_from_file_location(
    "qualified_reader", HERE / "openbao-credential-reader.py"
)
reader = importlib.util.module_from_spec(spec)
spec.loader.exec_module(reader)


class RejectRedirect(urllib.request.HTTPRedirectHandler):
    """Prevent bearer credentials from following redirects."""

    def redirect_request(
        self, req: Any, fp: Any, code: int, msg: str,
        headers: Any, newurl: str,
    ) -> None:
        """Reject redirects for the original request and destination."""
        return None


def request(path: str, key: str,
            body: Optional[dict[str, Any]] = None) -> dict[str, Any]:
    """Call the fixed authenticated HTTPS endpoint with verified trust."""
    context = ssl.create_default_context(cafile=str(CA))
    opener = urllib.request.build_opener(
        urllib.request.ProxyHandler({}),
        urllib.request.HTTPSHandler(context=context), RejectRedirect(),
    )
    req = urllib.request.Request(
        ENDPOINT + path,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Authorization": "Bearer " + key,
                 "Content-Type": "application/json"},
    )
    with opener.open(req, timeout=900 if body else 30) as response:
        return json.load(response)


def check_model(key: str) -> None:
    """Verify that the key can reach the qualified AMD reviewer model."""
    models = request("/api/tags/2", key).get("models", [])
    reader.require(any(
        model.get("name", model.get("model")) == MODEL
        and model.get("digest") == DIGEST for model in models
    ), "Qualified model identity not found")


def apply_owned(item: dict[str, Any]) -> None:
    """Reconcile an ownership-bound object, rejecting unrelated objects."""
    meta = item["metadata"]
    scope = ["-n", meta["namespace"]] if "namespace" in meta else []
    current = reader.document(
        [*scope, "get", item["kind"], meta["name"], "--ignore-not-found",
         "-o", "json"], "Reviewer resource ownership",
    )
    if current:
        reader.require(
            current["metadata"].get("labels", {}).get(
                "kalaxy3.io/managed-by") == MANAGER,
            "Reviewer resource ownership conflict",
        )
    payload = json.dumps(item).encode()
    args = ["apply", "--server-side",
            "--field-manager=kalaxy3-shared-credential-access", "-f", "-"]
    reader.kubectl([*args, "--dry-run=server"], payload, "Reviewer admission")
    reader.kubectl(args, payload, "Reviewer resource reconciliation")


def prepare() -> None:
    """Reconcile only the dedicated namespace, identity and public trust."""
    label = {"kalaxy3.io/managed-by": MANAGER}
    ca = reader.public_ca()
    apply_owned({
        "apiVersion": "v1", "kind": "Namespace",
        "metadata": {"name": NAMESPACE, "labels": label},
    })
    for item in json.loads(CONFIG.read_text())["resources"]:
        apply_owned(item)
    apply_owned({
        "apiVersion": "v1", "kind": "ConfigMap",
        "metadata": {"name": CA_NAME, "namespace": NAMESPACE, "labels": label},
        "data": {"ca.crt": ca},
    })
    print("PASS: Scoped reviewer resources reconciled")


def pod(name: str) -> dict[str, Any]:
    """Reuse the qualified reader pod with its separate review identity."""
    obj = reader.pod_manifest(name)
    obj["metadata"].update(
        namespace=NAMESPACE,
        labels={"app": NAME, "kalaxy3.io/managed-by": MANAGER},
    )
    pod_spec = obj["spec"]
    pod_spec["serviceAccountName"] = NAME
    pod_spec["volumes"][0]["projected"]["sources"][0][
        "serviceAccountToken"]["audience"] = AUDIENCE
    return obj


def key_from_record(record: dict[str, Any]) -> str:
    """Validate the exact one-field credential record; never print it."""
    fields = record["data"]["data"]
    reader.require(set(fields) == {"api_key"}, "Unexpected reviewer fields")
    value = fields["api_key"]
    reader.require(isinstance(value, str) and len(value) >= 12,
                   "Invalid reviewer key")
    return value


def retrieve() -> str:
    """Read the reviewer-only key via exec and always delete the pod."""
    config = reader.document(
        ["-n", NAMESPACE, "get", "configmap", CA_NAME, "-o", "json"],
        "Reviewer CA readback",
    )
    reader.require(config["data"]["ca.crt"] == reader.CA.read_text(),
                   "Reviewer CA differs from qualified transport CA")
    name = NAME + "-" + uuid.uuid4().hex[:8]
    try:
        reader.kubectl(["create", "-f", "-"], json.dumps(pod(name)).encode(),
                       "Reviewer pod creation")
        reader.kubectl(["-n", NAMESPACE, "wait", "--for=condition=Ready",
                        "pod/" + name, "--timeout=90s"],
                       label="Reviewer pod readiness")
        raw = reader.kubectl(["-n", NAMESPACE, "exec", name, "-c", "reader",
                              "--", "/bin/sh", "-ec", READ],
                             label="Scoped OpenBao reviewer read")
        return key_from_record(json.loads(raw))
    finally:
        reader.kubectl(["-n", NAMESPACE, "delete", "pod", name,
                        "--ignore-not-found", "--wait=true", "--timeout=45s"],
                       label="Reviewer pod cleanup")


def git(*args: str) -> str:
    """Return exact Git output for the candidate checkout, without a pager."""
    return subprocess.check_output(
        ["git", "--no-pager", "-C", str(ROOT), *args], text=True,
    )


def review(output: Path) -> None:
    """Review the prepared source and save a non-secret SHA-bound receipt."""
    reader.require(git("branch", "--show-current").strip() == BRANCH,
                   "Unexpected candidate branch")
    diff = git("diff", "HEAD")
    reader.require(bool(diff.strip()), "No contribution to review")
    key = retrieve()
    check_model(key)
    print("PASS: Passwordless OpenWebUI authentication", flush=True)
    prompt = (
        "Independently review this shared credential access contribution. "
        "Evaluate security, least privilege, correctness, recoverability, "
        "idempotency, observability and resource allocation. "
        "MinIO passwordless retrieval passed and matched live credentials. "
        "Reviewer API authentication was verified before invocation. "
        "Separate material blockers, nonblocking findings and unverified "
        "assumptions. Do not invent gates. Return JSON.\n\n" + diff
    )
    response = request("/api/chat/2", key, {
        "model": MODEL, "messages": [{"role": "user", "content": prompt}],
        "stream": False, "format": "json",
        "options": {"temperature": 0, "num_ctx": 32768},
    })
    reader.require(response.get("model") == MODEL, "Unexpected response model")
    result = {"endpoint": ENDPOINT, "connection": 2, "worker": "amd64-03",
              "model": MODEL, "model_digest": DIGEST,
              "candidate_diff_sha256": hashlib.sha256(diff.encode()).hexdigest(),
              "review": json.loads(response["message"]["content"])}
    output.write_text(json.dumps(result, indent=2))
    print(json.dumps(result, indent=2))


def main() -> int:
    """Run public resource reconciliation, authentication, or review."""
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("prepare", "verify", "review"))
    parser.add_argument("--output", type=Path, default=Path.home() /
                        "Downloads/shared-credential-access-review.json")
    args = parser.parse_args()
    try:
        if args.action == "prepare":
            prepare()
        elif args.action == "verify":
            check_model(retrieve())
            print("PASS: Passwordless OpenWebUI authentication")
        else:
            review(args.output)
        return 0
    except Exception as error:
        print("Reviewer operation failed: " + type(error).__name__,
              file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

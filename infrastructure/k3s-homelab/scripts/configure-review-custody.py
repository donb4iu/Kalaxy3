"""Deposit the existing inference key into the scoped OpenBao KV record."""
from __future__ import annotations

import getpass
import hashlib
import importlib.util
import json
import sys
from pathlib import Path
from typing import Any, Mapping

HERE = Path(__file__).resolve().parent
PKI = Path.home() / "Downloads/kalaxy3-service-pki-foundation-v2"
PINS = {
    "pki.py": "729e8c8e87157867b9355d73a7bc249811c2259144665ee0fcda276c838bb704",
    "vendor/snapshot.py": "80fe1531382421fbe125756438c78f944b728311f671ffe00e007243f31e5fc7",
    "vendor/transit_provision.py": "ddbeb30d62c69a47adc61b11a561dd307b724505fa4b5b57836a1bc61bfa2adf",
}
PATH = "/v1/applications/data/sage/openwebui-review"
CLUSTER = "be3a2d27-891a-2739-3b9d-6ada856a9cf1"


def load(file: Path, name: str) -> Any:
    """Load the specific qualified Python module at file."""
    spec = importlib.util.spec_from_file_location(name, file)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def same(actual: Mapping[str, Any], desired: Mapping[str, Any]) -> bool:
    """Compare expected policy or role fields without accepting extra scope."""
    for key, value in desired.items():
        observed = actual.get(key)
        if key == "policy" and isinstance(observed, str):
            observed, value = observed.strip(), value.strip()
        if observed != value:
            return False
    return not actual.get("bound_service_account_namespace_selector")


def ensure(client: Any, path: str, desired: Mapping[str, Any]) -> None:
    """Create only an absent role or policy and validate exact readback."""
    status, actual = client.call("GET", path, allowed=(200, 404))
    if status == 404:
        client.call("POST", path, desired)
        _, actual = client.call("GET", path)
    if not same(actual["data"], desired):
        raise RuntimeError("Existing OpenBao reader scope differs")


def deposit(client: Any, reviewer: Any) -> int:
    """Validate the existing key, creating the record only if absent."""
    status, current = client.call("GET", PATH, allowed=(200, 404))
    if status == 404:
        key = getpass.getpass("OpenWebUI API key (one-time custody): ")
        if len(key) < 12:
            raise RuntimeError("Invalid key")
        reviewer.check_model(key)
        client.call("POST", PATH, {
            "options": {"cas": 0}, "data": {"api_key": key},
        })
    else:
        key = reviewer.key_from_record(current)
        reviewer.check_model(key)
    _, verified = client.call("GET", PATH)
    if reviewer.key_from_record(verified) != key:
        raise RuntimeError("Credential readback mismatch")
    print("PASS: Existing authenticated key retained in OpenBao")
    return verified["data"]["metadata"]["version"]


def configure() -> None:
    """Use existing administrative custody once and preserve encrypted recovery."""
    for name, digest in PINS.items():
        if hashlib.sha256((PKI / name).read_bytes()).hexdigest() != digest:
            raise RuntimeError("Existing custody helper differs")
    pki = load(PKI / "pki.py", "pki")
    reviewer = load(HERE / "sage-review.py", "sage_review")
    config = json.loads(reviewer.CONFIG.read_text())["openbao"]
    pki.prepare_local()
    with pki.connection() as (client, cluster):
        pki.require(cluster == CLUSTER, "Unexpected OpenBao cluster")
        mounts = pki.api_data(client, "GET", "/v1/sys/mounts")
        pki.require(mounts["applications/"]["options"]["version"] == "2",
                    "Expected KV v2")
        methods = pki.api_data(client, "GET", "/v1/sys/auth")
        pki.require(methods["kubernetes/"]["type"] == "kubernetes",
                    "Existing Kubernetes auth unavailable")
        pki.snapshot(client, "review-credential-before")
        ensure(client, "/v1/sys/policies/acl/" + config["name"],
               {"policy": config["policy"]})
        ensure(client, "/v1/auth/kubernetes/role/" + config["name"],
               config["role"])
        version = deposit(client, reviewer)
        saved = pki.snapshot(client, "review-credential-configured")
        receipt = {"record_type": "sage-review-credential-custody",
                   "openbao_path": "applications/sage/openwebui-review",
                   "kv_version": version, "cluster_id": cluster,
                   "policy": config["name"], "snapshot_sha256": saved["sha256"]}
        pki.write_json(pki.WORK / "sage-review-credential-custody.json", receipt)
        print(json.dumps(receipt, indent=2))


if __name__ == "__main__":
    try:
        configure()
    except Exception as error:
        print("Custody operation failed: " + type(error).__name__, file=sys.stderr)
        raise SystemExit(1)

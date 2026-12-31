"""Reuse qualified PKI custody to establish the internal OpenWebUI HTTPS entry."""
from __future__ import annotations

import argparse
import base64
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path.home() / "Downloads/kalaxy3-minio-issuer-v1"))
import issuer
import pki

NAME = "kalaxy3-openwebui"
NS = "openwebui"
HOST = "openwebui.kalaxy3.home.arpa"
ADDRESS = "192.168.2.20"
SECRET = NAME + "-tls"
POLICY = f'path "pki-kalaxy3/sign/{NAME}" {{ capabilities = ["update"] }}'
ROOT = pki.WORK / "root-ca.crt"
EXPECTED_HELPER = "4da7754c8cfef4d75d8dcf88e3befee20f5d0bd900855c322fd763b16dd3e489"


def pki_role() -> dict[str, Any]:
    """Return the existing server-only signing pattern with one exact DNS SAN."""
    return dict(issuer.role(), allowed_domains=[HOST])


def auth_role() -> dict[str, Any]:
    """Bind short-lived signing authority only to the new namespace identity."""
    return dict(issuer.auth_role(), bound_service_account_names=[NAME],
                bound_service_account_namespaces=[NS],
                audience=f"vault://{NS}/{NAME}", token_policies=[NAME])


def verify_helpers() -> None:
    """Confirm the known custody helper and public service CA identities."""
    issuer.verify_helper()
    pki.require(pki.digest(Path(issuer.__file__).read_bytes()) == EXPECTED_HELPER,
                "issuer helper differs")
    pki.require(pki.digest(pki.cert_der(ROOT)) == issuer.ROOT_SHA and
                pki.digest(pki.cert_der(pki.WORK / "issuing-ca.crt")) ==
                issuer.ISSUER_SHA, "service CA pins differ")


def anonymous_denial(url: str, extra: list[str]) -> dict[str, int]:
    """Require denial for both native model discovery and chat requests."""
    statuses = {}
    for path, method in (("tags", []), ("chat", ["--request", "POST",
                          "--header", "Content-Type: application/json",
                          "--data", "{}"])):
        code = subprocess.check_output([
            "curl", "--noproxy", "*", "--silent", "--show-error",
            "--max-time", "20", "--output", "/dev/null", "--write-out",
            "%{http_code}", *extra, *method, f"{url}/api/{path}"], text=True)
        pki.require(code in ("401", "403"),
                    f"anonymous {path} denial not proven: {code}")
        statuses[path] = int(code)
    return statuses


def live_check() -> None:
    """Require the observed services and deny anonymous upstream API access."""
    expected = [("kube-system", "traefik", ADDRESS, 443),
                (NS, "openwebui", "192.168.2.21", 80)]
    for namespace, name, ip, port in expected:
        service = issuer.get_live("service", name, namespace)
        pki.require({x.get("ip") for x in service["status"]["loadBalancer"]
                     ["ingress"]} == {ip}, f"service address differs: {name}")
        pki.require(port in {x["port"] for x in service["spec"]["ports"]},
                    f"service port differs: {name}")
    live = json.loads(pki.k("get", "ingress", "-A", "-o", "json"))
    for item in live["items"]:
        if HOST in [r.get("host") for r in item.get("spec", {}).get("rules", [])]:
            pki.require(item["metadata"]["namespace"] == NS and
                        item["metadata"]["name"] == NAME,
                        "hostname already routed by another Ingress")
    anonymous_denial("http://192.168.2.21/ollama", [])


def configure() -> None:
    """Create only the scoped signing role and policy using existing custody."""
    verify_helpers()
    live_check()
    pki.prepare_local()
    intermediate = pki.WORK / "issuing-ca.crt"
    prepared = pki.read_json(pki.WORK / "prepared.json")
    with pki.connection() as (client, cluster):
        pki.validate_binding(client, cluster, prepared, pki.WORK / "intermediate.csr")
        actual = pki.select_issuer(pki.issuer_records(client), ROOT, intermediate,
                                   prepared["key_id"])
        pki.require(actual == issuer.ISSUER_ID, "installed issuer differs")
        pki.snapshot(client, "openwebui-issuer-before")
        issuer.ensure(client, "/v1/pki-kalaxy3/roles/" + NAME, pki_role())
        issuer.ensure(client, "/v1/sys/policies/acl/" + NAME, {"policy": POLICY})
        issuer.ensure(client, "/v1/auth/kubernetes/role/" + NAME, auth_role())
        pki.snapshot(client, "openwebui-issuer-configured")
    print("SCOPED_OPENBAO_ISSUER_CONFIGURED")


def identity_resources(ca: bytes, root: bytes) -> list[dict[str, Any]]:
    """Build namespace-local issuer identity, token grant and public trust."""
    obj = issuer.obj
    return [
        obj("ServiceAccount", "v1", NS, NAME, automountServiceAccountToken=False),
        obj("Role", "rbac.authorization.k8s.io/v1", NS, NAME,
            rules=[{"apiGroups": [""], "resources": ["serviceaccounts/token"],
                    "resourceNames": [NAME], "verbs": ["create"]}]),
        obj("RoleBinding", "rbac.authorization.k8s.io/v1", NS, NAME,
            roleRef={"apiGroup": "rbac.authorization.k8s.io", "kind": "Role",
                     "name": NAME},
            subjects=[{"kind": "ServiceAccount", "name": "cert-manager",
                       "namespace": "cert-manager"}]),
        obj("ConfigMap", "v1", NS, "kalaxy3-service-ca",
            data={"ca.crt": root.decode()}),
        obj("Issuer", "cert-manager.io/v1", NS, NAME,
            spec={"vault": {"server": "https://sage-openbao.sage-trust.svc:8200",
                            "path": f"pki-kalaxy3/sign/{NAME}",
                            "caBundle": base64.b64encode(ca).decode(),
                            "auth": {"kubernetes": {"role": NAME,
                                      "mountPath": "/v1/auth/kubernetes",
                                      "serviceAccountRef": {"name": NAME}}}}}),
    ]


def certificate() -> dict[str, Any]:
    """Request only the single private LAN hostname, not other identities."""
    return issuer.obj("Certificate", "cert-manager.io/v1", NS, NAME,
                      spec={"secretName": SECRET, "duration": "2160h",
                            "renewBefore": "720h", "dnsNames": [HOST],
                            "issuerRef": {"name": NAME, "kind": "Issuer",
                                          "group": "cert-manager.io"},
                            "privateKey": {"algorithm": "RSA", "size": 2048,
                                           "rotationPolicy": "Always"},
                            "usages": ["digital signature", "key encipherment",
                                       "server auth"]})


def ingress() -> dict[str, Any]:
    """Route only the designated HTTPS host through existing Traefik."""
    result = issuer.obj("Ingress", "networking.k8s.io/v1", NS, NAME,
                        spec={"ingressClassName": "traefik",
                              "tls": [{"hosts": [HOST], "secretName": SECRET}],
                              "rules": [{"host": HOST, "http": {"paths": [{
                                  "path": "/", "pathType": "Prefix",
                                  "backend": {"service": {"name": "openwebui",
                                              "port": {"number": 80}}}
                              }]}}]})
    result["metadata"]["annotations"] = {
        "traefik.ingress.kubernetes.io/router.entrypoints": "websecure",
        "traefik.ingress.kubernetes.io/router.tls": "true",
    }
    return result


def existing_policy() -> None:
    """Reuse the exact existing cert-manager OpenBao network boundary."""
    deploy = issuer.get_live("deployment", "cert-manager", "cert-manager")
    expected = issuer.resources(deploy["spec"]["selector"]["matchLabels"],
                                pki.CA.read_bytes(), ROOT.read_bytes())
    policy = next(x for x in expected if x["kind"] == "NetworkPolicy")
    actual = issuer.get_live("networkpolicy", policy["metadata"]["name"],
                             "sage-trust")
    pki.require(actual.get("spec") == policy["spec"],
                "existing cert-manager network policy differs; no widening")


def print_objects(objects: list[dict[str, Any]]) -> None:
    """Reject unowned collisions and emit Kubernetes public resources."""
    for obj in objects:
        meta = obj["metadata"]
        actual = issuer.get_live(obj["kind"].lower(), meta["name"], meta["namespace"])
        pki.require(not actual or actual["metadata"].get("labels", {}).get(
            "kalaxy3.io/managed-by") == issuer.MANAGER, "unowned resource collision")
    print(json.dumps({"apiVersion": "v1", "kind": "List", "items": objects}))


def render(stage: str) -> None:
    """Render one ordered component without changing the cluster."""
    verify_helpers()
    pki.preflight()
    live_check()
    existing_policy()
    if stage == "identity":
        print_objects(identity_resources(pki.CA.read_bytes(), ROOT.read_bytes()))
    elif stage == "certificate":
        print_objects([certificate()])
    else:
        print_objects([ingress()])


def verify_https() -> None:
    """Prove the TLS route validates and rejects anonymous native API access."""
    verify_helpers()
    statuses = anonymous_denial(f"https://{HOST}/ollama", [
        "--cacert", str(ROOT), "--resolve", f"{HOST}:443:{ADDRESS}"])
    print(json.dumps({"record_type": "kalaxy3-inference-endpoint",
                      "endpoint": f"https://{HOST}/ollama",
                      "transport_ca_sha256": issuer.ROOT_SHA,
                      "anonymous_http_status": statuses,
                      "tls_verification": "passed",
                      "authenticated_inference": "not_performed"}))


def main() -> None:
    """Run an explicit PKI, manifest, or live verification operation."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("configure", "identity", "certificate",
                                              "ingress", "verify", "preflight"))
    action = parser.parse_args().operation
    if action == "configure":
        configure()
    elif action == "verify":
        verify_https()
    elif action == "preflight":
        verify_helpers()
        live_check()
        existing_policy()
        print("ENDPOINT_PRECONDITIONS_PASSED")
    else:
        render(action)


if __name__ == "__main__":
    main()

"""Collect bounded Kubernetes readiness; publish only disposable JSON evidence."""

import json
import re
import ssl
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

TARGETS = (
    ("radar", "radar", "Radar"),
    ("observability", "kube-prometheus-stack-grafana", "Grafana"),
    ("ollama-amd", "ollama-amd", "AMD inference workload"),
)
NAMESPACE = "documentation"
NAME = "sage-readiness-publisher"
OUTPUT = "sage-operational-readiness"
KEY = "readiness.json"
API = "https://kubernetes.default.svc"
IDENTITY = Path("/var/run/secrets/kubernetes.io/serviceaccount")


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """Never forward the service-account credential on a redirect."""

    def redirect_request(
        self, req: Any, fp: Any, code: int, msg: str,
        headers: Any, newurl: str,
    ) -> None:
        """Deny redirect of any request.

        Args:
            req: Initial request.
            fp: Response stream.
            code: HTTP status.
            msg: HTTP reason.
            headers: Response headers.
            newurl: Redirect destination.
        """
        return None


def bounded_status(data: Dict[str, Any]) -> Dict[str, Any]:
    """Reduce a Deployment response to readiness facts only.

    Args:
        data: Kubernetes Deployment object.
    """
    unavailable = {"state": "unavailable"}
    try:
        desired = data["spec"]["replicas"]
        generation = data["metadata"]["generation"]
        status = data.get("status", {})
        observed = status.get("observedGeneration")
        ready = status.get("readyReplicas", 0)
        values = (desired, ready, generation)
        if any(type(value) is not int or value < 0 for value in values):
            return unavailable
        if generation == 0:
            return unavailable
        if type(observed) is not int or observed != generation:
            return {"state": "pending"}
        if desired == 0:
            return {"state": "scaled-zero", "ready": ready, "desired": desired}
        state = ("ready" if ready == desired else
                 "degraded" if ready < desired else "mismatch")
        return {"state": state, "ready": ready, "desired": desired}
    except (AttributeError, KeyError, TypeError):
        return unavailable


class KubernetesAPI:
    """Use only the in-cluster CA and dedicated service-account token."""

    def __init__(self) -> None:
        """Initialize a strictly same-origin, TLS-verified client."""
        self.token = (IDENTITY / "token").read_text().strip()
        context = ssl.create_default_context(cafile=str(IDENTITY / "ca.crt"))
        self.opener = urllib.request.build_opener(
            urllib.request.ProxyHandler({}),
            urllib.request.HTTPSHandler(context=context),
            NoRedirect(),
        )

    def request(
        self, path: str, method: str = "GET",
        payload: bytes = b"",
    ) -> Dict[str, Any]:
        """Request an exact API resource and bound the response size.

        Args:
            path: Fixed Kubernetes resource path.
            method: GET or PATCH.
            payload: Serialized merge patch for the output object.
        """
        allowed = {
            f"/apis/apps/v1/namespaces/{ns}/deployments/{name}"
            for ns, name, _ in TARGETS
        }
        patch_path = f"/api/v1/namespaces/{NAMESPACE}/configmaps/{OUTPUT}"
        if not ((method == "GET" and path in allowed and not payload)
                or (method == "PATCH" and path == patch_path and payload)):
            raise ValueError("Request outside bounded publisher contract.")
        headers = {"Authorization": "Bearer " + self.token,
                   "Accept": "application/json"}
        if method == "PATCH":
            headers["Content-Type"] = "application/merge-patch+json"
        request = urllib.request.Request(
            API + path, data=payload if method == "PATCH" else None,
            headers=headers, method=method,
        )
        with self.opener.open(request, timeout=8) as response:
            raw = response.read(2_000_001)
        if len(raw) > 2_000_000:
            raise ValueError("API response exceeds bound.")
        result = json.loads(raw)
        if not isinstance(result, dict):
            raise ValueError("Invalid API response.")
        return result


def observe(api: KubernetesAPI) -> Dict[str, Any]:
    """Observe only the fixed deployments; never emit provider errors.

    Args:
        api: Narrowly scoped in-cluster client.
    """
    rows: List[Dict[str, Any]] = []
    for ns, name, label in TARGETS:
        path = f"/apis/apps/v1/namespaces/{ns}/deployments/{name}"
        try:
            state = bounded_status(api.request(path))
        except (OSError, ValueError, urllib.error.URLError):
            state = {"state": "unavailable"}
        rows.append({"namespace": ns, "name": name, "label": label, **state})
    return {
        "schema_version": "1.0",
        "observed_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source": "kubernetes-deployment-status",
        "rows": rows,
    }


def publish(api: KubernetesAPI, record: Dict[str, Any]) -> None:
    """Replace only the snapshot key of the dedicated projection.

    Args:
        api: Narrowly scoped client.
        record: Sanitized readiness observation.
    """
    payload = json.dumps({"data": {KEY: json.dumps(record)}}).encode()
    api.request(f"/api/v1/namespaces/{NAMESPACE}/configmaps/{OUTPUT}",
                "PATCH", payload)


def role_resources() -> List[Dict[str, Any]]:
    """Construct object-name-scoped Roles and bindings for the publisher."""
    resources = []
    scopes = [(ns, "apps", "deployments", name, ["get"])
              for ns, name, _ in TARGETS]
    scopes.append((NAMESPACE, "", "configmaps", OUTPUT, ["patch"]))
    for ns, group, resource, name, verbs in scopes:
        resources.extend([
            {"apiVersion": "rbac.authorization.k8s.io/v1", "kind": "Role",
             "metadata": {"name": NAME, "namespace": ns},
             "rules": [{"apiGroups": [group], "resources": [resource],
                        "resourceNames": [name], "verbs": verbs}]},
            {"apiVersion": "rbac.authorization.k8s.io/v1", "kind": "RoleBinding",
             "metadata": {"name": NAME, "namespace": ns},
             "subjects": [{"kind": "ServiceAccount", "name": NAME,
                           "namespace": NAMESPACE}],
             "roleRef": {"apiGroup": "rbac.authorization.k8s.io",
                         "kind": "Role", "name": NAME}},
        ])
    return resources


def job_template(image: str) -> Dict[str, Any]:
    """Create the constrained scheduled Pod template.

    Args:
        image: CI-resolved immutable Python image reference.
    """
    if not re.fullmatch(r"docker\.io/library/python@sha256:[0-9a-f]{64}", image):
        raise ValueError("Require an exact official Python image digest.")
    return {
        "spec": {"backoffLimit": 0, "activeDeadlineSeconds": 60,
                 "template": {"spec": {
                     "serviceAccountName": NAME, "automountServiceAccountToken": True,
                     "restartPolicy": "Never",
                     "securityContext": {"runAsNonRoot": True, "runAsUser": 65532,
                                         "seccompProfile": {"type": "RuntimeDefault"}},
                     "containers": [{
                         "name": "publisher", "image": image,
                         "command": ["python3", "-B", "/publisher/publisher.py"],
                         "securityContext": {"allowPrivilegeEscalation": False,
                                             "readOnlyRootFilesystem": True,
                                             "capabilities": {"drop": ["ALL"]}},
                         "resources": {"requests": {"cpu": "25m", "memory": "32Mi"},
                                       "limits": {"cpu": "250m", "memory": "128Mi"}},
                         "volumeMounts": [{"name": "source", "mountPath": "/publisher",
                                           "readOnly": True}],
                     }],
                     "volumes": [{"name": "source", "configMap": {"name": NAME}}],
                 }}}
    }


def resources(image: str, code: str) -> List[Dict[str, Any]]:
    """Render the inactive publisher candidate with a separate data projection.

    Args:
        image: Immutable runtime image reference.
        code: Exact collector source to mount in the job.
    """
    meta = {"name": NAME, "namespace": NAMESPACE}
    return [
        {"apiVersion": "v1", "kind": "ServiceAccount", "metadata": meta,
         "automountServiceAccountToken": False},
        {"apiVersion": "v1", "kind": "ConfigMap", "metadata": meta,
         "data": {"publisher.py": code}},
        {"apiVersion": "v1", "kind": "ConfigMap",
         "metadata": {"name": OUTPUT, "namespace": NAMESPACE},
         "data": {KEY: json.dumps({"schema_version": "1.0",
                                   "observed_at": None, "rows": []})}},
        *role_resources(),
        {"apiVersion": "batch/v1", "kind": "CronJob", "metadata": meta,
         "spec": {"schedule": "*/2 * * * *", "concurrencyPolicy": "Forbid",
                  "successfulJobsHistoryLimit": 1, "failedJobsHistoryLimit": 1,
                  "startingDeadlineSeconds": 60,
                  "jobTemplate": job_template(image)}},
    ]


def main() -> None:
    """Run one scheduled observation; expose no raw provider data or errors."""
    try:
        api = KubernetesAPI()
        record = observe(api)
        publish(api, record)
        print("PASS: bounded readiness observation published", flush=True)
    except (OSError, ValueError, urllib.error.URLError):
        # Exception bodies can include credentials or Deployment details.
        raise SystemExit("BLOCKED: readiness projection publication failed") from None


if __name__ == "__main__":
    main()

"""Qualify scheduled read-only observation and narrow data publication in CI."""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import uuid
from pathlib import Path
from typing import Any, Callable, Dict, List

import sage_readiness_publisher as publisher


def require(condition: bool, reason: str) -> None:
    """Fail closed when a required qualification condition fails.

    Args:
        condition: Required condition.
        reason: Actionable failure message.
    """
    if not condition:
        raise RuntimeError(reason)


def run(args: List[str], capture: bool = True) -> str:
    """Run a local disposable-runner command without shell interpolation.

    Args:
        args: Exact command arguments.
        capture: Capture stdout when true.
    """
    result = subprocess.run(args, check=True, text=True,
                            stdout=subprocess.PIPE if capture else None)
    return result.stdout or ""


def self_test() -> None:
    """Check exact source reduction, scoped RBAC, and image pinning."""
    cases = [
        (2, 2, 3, 3, "ready"), (3, 1, 4, 4, "degraded"),
        (2, 2, 4, 3, "pending"), (0, 0, 4, 4, "scaled-zero"),
        (1, 2, 4, 4, "mismatch"), (1, "private", 4, 4, "unavailable"),
    ]
    for desired, ready, generation, observed, state in cases:
        raw = {"spec": {"replicas": desired, "private": "DO_NOT_OUTPUT"},
               "metadata": {"generation": generation},
               "status": {"readyReplicas": ready, "observedGeneration": observed}}
        reduced = publisher.bounded_status(raw)
        require(reduced["state"] == state, f"Incorrect disposition: {state}")
        require("DO_NOT_OUTPUT" not in json.dumps(reduced), "Raw data escaped.")
    exact = {
        (ns, "apps", "deployments", name, ("get",))
        for ns, name, _ in publisher.TARGETS
    }
    exact.add((publisher.NAMESPACE, "", "configmaps", publisher.OUTPUT, ("patch",)))
    manifests = publisher.resources("docker.io/library/python@sha256:" + "a"*64, "")
    actual = set()
    for resource in manifests:
        require(resource["kind"] not in {"ClusterRole", "ClusterRoleBinding",
                                        "Service", "Ingress", "Deployment"},
                "Unexpected production authority.")
        if resource["kind"] == "Role":
            rule = resource["rules"][0]
            actual.add((resource["metadata"]["namespace"], rule["apiGroups"][0],
                        rule["resources"][0], rule["resourceNames"][0],
                        tuple(rule["verbs"])))
    require(actual == exact, "Publisher RBAC expanded.")
    try:
        publisher.resources("python:latest", "")
    except ValueError:
        pass
    else:
        raise RuntimeError("Unpinned image accepted.")
    print("PASS bounded observations, exact object permissions, immutable image")


class FixtureAPI:
    """Exercise the real collector and publisher without a Kubernetes cluster."""

    def __init__(self) -> None:
        """Record exact calls and the serialized data projection."""
        self.calls: List[Any] = []

    def request(self, path: str, method: str = "GET",
                payload: bytes = b"") -> Dict[str, Any]:
        """Supply bounded synthetic readiness and one inaccessible source.

        Args:
            path: Exact resource URI.
            method: GET or PATCH request.
            payload: Serialized output patch.
        """
        self.calls.append((path, method, payload))
        if path.endswith("/deployments/radar"):
            raise OSError("PRIVATE_FIXTURE_ERROR")
        if method == "PATCH":
            return {}
        return {"spec": {"replicas": 1, "private": "PRIVATE_DEPLOYMENT"},
                "metadata": {"generation": 7},
                "status": {"observedGeneration": 7, "readyReplicas": 1}}


def verify_collector_path() -> None:
    """Exercise the real bounded observation and publication path."""
    fixture = FixtureAPI()
    record = publisher.observe(fixture)
    publisher.publish(fixture, record)
    expected = [
        (f"/apis/apps/v1/namespaces/{ns}/deployments/{name}", "GET", b"")
        for ns, name, _ in publisher.TARGETS
    ]
    require(fixture.calls[:3] == expected, "Read target scope changed.")
    path, method, payload = fixture.calls[-1]
    require(path == f"/api/v1/namespaces/{publisher.NAMESPACE}/configmaps/"
            f"{publisher.OUTPUT}" and method == "PATCH"
            and len(fixture.calls) == 4, "Publication scope changed.")
    content = json.loads(payload)
    require(set(content) == {"data"} and set(content["data"]) == {publisher.KEY},
            "Unexpected projected output.")
    require(json.loads(content["data"][publisher.KEY]) == record,
            "Snapshot bytes differ.")
    require([row["state"] for row in record["rows"]]
            == ["unavailable", "ready", "ready"], "Missing-data handling failed.")
    require(b"PRIVATE" not in payload, "Private source data escaped.")
    print("PASS real collector path, unavailable state, and sanitized PATCH")


def qualify_runner() -> None:
    """Require the dedicated GitHub-hosted qualification branch and local Docker."""
    require(os.environ.get("GITHUB_ACTIONS") == "true"
            and os.environ.get("RUNNER_ENVIRONMENT") == "github-hosted"
            and os.environ.get("RUNNER_OS") == "Linux"
            and os.environ.get("GITHUB_REPOSITORY") == "donb4iu/Kalaxy3"
            and os.environ.get("GITHUB_REF", "").startswith(
                "refs/heads/qualification/sage-readiness-publisher-"),
            "Disposable GitHub-hosted qualification branch required.")
    require(not os.environ.get("DOCKER_HOST") and not os.environ.get("DOCKER_CONTEXT"),
            "Remote Docker context is forbidden.")
    for command in ("kind", "kubectl", "docker"):
        require(shutil.which(command) is not None, f"Runner missing {command}.")
    require(Path("/var/run/docker.sock").is_socket(), "Local Docker socket absent.")
    print("PASS isolated GitHub-hosted runner, local Docker")
    print(run(["kind", "version"]).strip())


def resolve_image() -> str:
    """Resolve the fixture's official Python image to an immutable digest."""
    tag = "docker.io/library/python:3.12-slim"
    run(["docker", "pull", tag], capture=False)
    digests = json.loads(run(["docker", "image", "inspect", tag,
                              "--format", "{{json .RepoDigests}}"]))
    for item in digests:
        match = re.fullmatch(r"(?:docker\.io/)?(?:library/)?python@(sha256:[a-f0-9]{64})",
                             item)
        if match:
            image = "docker.io/library/python@" + match.group(1)
            print(f"Fixture image: {image}")
            return image
    raise RuntimeError("Official Python image digest unavailable.")


def apply(kube: List[str], objects: List[Dict[str, Any]]) -> None:
    """Apply only synthetic resources into the private kind cluster.

    Args:
        kube: Explicit ephemeral kubeconfig and context command.
        objects: Synthetic Kubernetes resources.
    """
    subprocess.run(kube + ["apply", "-f", "-"], check=True, text=True,
                   input=json.dumps({"apiVersion": "v1", "kind": "List",
                                     "items": objects}))


def fixture_objects(image: str) -> List[Dict[str, Any]]:
    """Create synthetic Deployments in the fixture namespaces.

    Args:
        image: Immutable fixture image reference.
    """
    names = {ns for ns, _, _ in publisher.TARGETS} | {publisher.NAMESPACE}
    objects = [
        {"apiVersion": "v1", "kind": "Namespace", "metadata": {"name": ns}}
        for ns in sorted(names)
    ]
    for ns, name, _ in publisher.TARGETS:
        labels = {"app": name}
        pod = {"automountServiceAccountToken": False,
               "containers": [{"name": "fixture", "image": image,
                               "command": ["python3", "-c",
                                           "import time; time.sleep(1800)"]}]}
        objects.append({
            "apiVersion": "apps/v1", "kind": "Deployment",
            "metadata": {"name": name, "namespace": ns},
            "spec": {"replicas": 1, "selector": {"matchLabels": labels},
                     "template": {"metadata": {"labels": labels}, "spec": pod}},
        })
    return objects


def reader(image: str) -> Dict[str, Any]:
    """Create a tokenless consumer using a directory mount, not subPath.

    Args:
        image: Immutable fixture image reference.
    """
    return {
        "apiVersion": "v1", "kind": "Pod",
        "metadata": {"name": "readiness-consumer", "namespace": publisher.NAMESPACE},
        "spec": {"automountServiceAccountToken": False,
                 "containers": [{"name": "reader", "image": image,
                                 "command": ["python3", "-c", "import time; time.sleep(1800)"],
                                 "volumeMounts": [{"name": "snapshot", "mountPath": "/snapshot",
                                                   "readOnly": True}]}],
                 "volumes": [{"name": "snapshot", "configMap": {
                     "name": publisher.OUTPUT,
                     "items": [{"key": publisher.KEY, "path": publisher.KEY}],
                 }}]},
    }


def check_rbac(kube: List[str]) -> None:
    """Verify effective permission decisions, including explicit denied actions.

    Args:
        kube: Explicit ephemeral kubeconfig and context command.
    """
    ns = publisher.NAMESPACE
    subject = f"system:serviceaccount:{ns}:{publisher.NAME}"
    auth = kube + ["--as", subject, "--as-group", "system:serviceaccounts",
                   "--as-group", f"system:serviceaccounts:{ns}",
                   "--as-group", "system:authenticated", "auth", "can-i"]
    cases = [(ns, "get", f"deployment/{name}", True)
             for ns, name, _ in publisher.TARGETS]
    cases += [
        (ns, "patch", f"configmap/{publisher.OUTPUT}", True),
        ("radar", "list", "deployments", False),
        ("radar", "get", "deployment/other", False),
        ("radar", "patch", "deployment/radar", False),
        ("ollama-amd", "delete", "deployment/ollama-amd", False),
        (ns, "patch", "configmap/sage-experience-page", False),
        (ns, "patch", f"configmap/{publisher.NAME}", False),
        (ns, "create", "configmaps", False),
        (ns, "delete", f"configmap/{publisher.OUTPUT}", False),
        (ns, "get", "secret/any", False),
        (ns, "create", "pods", False),
        (ns, "create", "jobs", False),
        (ns, "create", "rolebindings", False),
    ]
    for namespace, verb, resource, allowed in cases:
        result = subprocess.run(auth + [verb, resource, "-n", namespace],
                                text=True, capture_output=True)
        expected = "yes" if allowed else "no"
        require(result.stdout.strip() == expected and
                result.returncode == (0 if allowed else 1),
                f"Unexpected RBAC decision: {namespace} {verb} {resource}")
        print(f"PASS {expected}: {namespace} {verb} {resource}")


def read_snapshot(kube: List[str]) -> Dict[str, Any]:
    """Read the snapshot exactly as the tokenless fixture consumer sees it.

    Args:
        kube: Explicit ephemeral kubeconfig and context command.
    """
    raw = run(kube + ["-n", publisher.NAMESPACE, "exec", "readiness-consumer",
                     "--", "python3", "-c",
                     "from pathlib import Path; "
                     "print(Path('/snapshot/readiness.json').read_text())"])
    return json.loads(raw)


def await_snapshot(
    kube: List[str], predicate: Callable[[Dict[str, Any]], bool],
    seconds: int,
) -> Dict[str, Any]:
    """Allow scheduled publication and kubelet projection propagation.

    Args:
        kube: Explicit ephemeral kubeconfig and context command.
        predicate: Exact expected observed-state predicate.
        seconds: Qualification deadline.
    """
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        try:
            snapshot = read_snapshot(kube)
            if predicate(snapshot):
                return snapshot
        except (OSError, ValueError, subprocess.CalledProcessError):
            pass
        time.sleep(5)
    raise RuntimeError("Scheduled snapshot did not converge by deadline.")


def identity(kube: List[str]) -> Dict[str, Any]:
    """Return only the reader Pod identity and restart count.

    Args:
        kube: Explicit ephemeral kubeconfig and context command.
    """
    data = json.loads(run(kube + ["-n", publisher.NAMESPACE, "get", "pod",
                                 "readiness-consumer", "-o", "json"]))
    return {"uid": data["metadata"]["uid"],
            "restart_count": data["status"]["containerStatuses"][0]["restartCount"]}


def exercise(kube: List[str], image: str) -> None:
    """Exercise actual scheduled publications and an unchanged reader Pod.

    Args:
        kube: Explicit ephemeral kubeconfig and context command.
        image: Immutable fixture image reference.
    """
    apply(kube, fixture_objects(image))
    for ns, name, _ in publisher.TARGETS:
        run(kube + ["-n", ns, "rollout", "status", f"deployment/{name}",
                    "--timeout=120s"], capture=False)
    code = Path(publisher.__file__).read_text()
    apply(kube, publisher.resources(image, code))
    check_rbac(kube)
    apply(kube, [reader(image)])
    run(kube + ["-n", publisher.NAMESPACE, "wait", "--for=condition=Ready",
                "pod/readiness-consumer", "--timeout=120s"], capture=False)
    baseline = identity(kube)
    first = await_snapshot(kube, lambda value: bool(value.get("observed_at"))
                           and len(value.get("rows", [])) == 3
                           and all(row["state"] == "ready" for row in value["rows"]), 300)
    print("PASS scheduled baseline", json.dumps(first, sort_keys=True))
    run(kube + ["-n", "ollama-amd", "scale", "deployment/ollama-amd",
                "--replicas=0"], capture=False)
    second = await_snapshot(kube, lambda value: bool(value.get("observed_at"))
                            and value["observed_at"] > first["observed_at"]
                            and any(row["name"] == "ollama-amd"
                                    and row["state"] == "scaled-zero"
                                    for row in value["rows"]), 300)
    print("PASS scheduled changed-state projection", json.dumps(second, sort_keys=True))
    require(identity(kube) == baseline, "Reader Pod was restarted or replaced.")
    print("PASS timestamp and state changed without reader rollout.")
    print("PASS disposable scheduled publisher; no production qualification claimed.")


def qualify() -> None:
    """Run the actual candidate only in a disposable local kind cluster."""
    qualify_runner()
    image = resolve_image()
    name = "sage-readiness-" + uuid.uuid4().hex[:10]
    with tempfile.TemporaryDirectory(prefix="sage-readiness-kind-") as td:
        config = Path(td) / "kubeconfig"
        kube = ["kubectl", "--kubeconfig", str(config), "--context", f"kind-{name}"]
        try:
            run(["kind", "create", "cluster", "--name", name,
                 "--kubeconfig", str(config), "--wait", "120s"], capture=False)
            endpoint = run(kube + ["config", "view", "--minify",
                                   "-o", "jsonpath={.clusters[0].cluster.server}"])
            require(bool(re.fullmatch(r"https://127\.0\.0\.1:\d+", endpoint)),
                    "Unexpected non-loopback fixture Kubernetes endpoint.")
            print(run(kube + ["version", "-o", "json"]))
            exercise(kube, image)
        finally:
            run(["kind", "delete", "cluster", "--name", name], capture=False)


if __name__ == "__main__":
    self_test()
    verify_collector_path()
    if sys.argv[1:] == []:
        qualify()
    elif sys.argv[1:] != ["--self-test"]:
        raise SystemExit("Use --self-test or the hosted-runner qualification.")

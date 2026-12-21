#!/usr/bin/env python3
"""Exercise the actual experience template with all projection combinations."""

from copy import deepcopy
from itertools import product
from pathlib import Path
from typing import Any, Dict, List, Optional, Set

import yaml
from jinja2 import Environment, StrictUndefined

ROOT = Path(__file__).resolve().parents[2]
TEMPLATE = ROOT / (
    "infrastructure/k3s-homelab/cloudflare/sage-experience.yaml.j2"
)
DIRECTORY = "/usr/share/nginx/html/architecture-helper"
KEYS = {
    "sage-architecture-helper-page": {
        "index.html", "evidence.json", "artifact-manifest.json"
    },
    "sage-git-observability-page": {
        "git-activity.html", "git-observations.json"
    },
}


def render_resources(
    helper: str, git: str,
    readiness: Optional[Dict[str, Any]] = None,
) -> List[Dict[str, Any]]:
    """Render new or retained projections for the requested presence flags.

    Args:
        helper: Architecture Helper state: absent, retained or supplied.
        git: Git observability state: absent, retained or supplied.
        readiness: Optional bounded observation fixture.
    """
    values = {
        "sage_experience_image_ref": "example.invalid/docs@sha256:" + "a" * 64,
        "sage_external_hostname": "sage.example.invalid",
        "grafana_host": "grafana.example.invalid",
        "headlamp_host": "headlamp.example.invalid",
        "sage_experience_template_stat": {"stat": {"checksum": "c" * 64}},
        "sage_mount_architecture_helper": helper != "absent",
        "sage_mount_git_observability": git != "absent",
    }
    for prefix, present, count, digest_name in (
        ("sage_architecture_helper", helper, 3, "manifest_sha256"),
        ("sage_git_observability", git, 2, "projection_sha256"),
    ):
        if present == "supplied":
            values[prefix + "_artifact_dir"] = "/fixture"
            values[prefix + "_" + digest_name] = "b" * 64
            values[prefix + "_files"] = {
                "results": [{"content": "YQ=="}] * count
            }
    if readiness is not None:
        values.update(readiness)
    env = Environment(undefined=StrictUndefined, trim_blocks=True)
    docs = list(yaml.safe_load_all(env.from_string(TEMPLATE.read_text()).render(
        **values
    )))
    return docs


def render(helper: str, git: str) -> Dict[str, Any]:
    """Verify existing projection cases and return the Deployment.

    Args:
        helper: Architecture Helper projection state.
        git: Git observability projection state.
    """
    docs = render_resources(helper, git)
    configs = {doc["metadata"]["name"] for doc in docs
               if doc["kind"] == "ConfigMap"}
    expected = {"sage-experience-page"}
    if helper == "supplied":
        expected.add("sage-architecture-helper-page")
    if git == "supplied":
        expected.add("sage-git-observability-page")
    assert configs == expected, (configs, expected)
    landing = next(doc["data"]["index.html"] for doc in docs
                   if doc["metadata"]["name"] == "sage-experience-page")
    assert "Work and decisions" in landing
    assert "What SAGE prevented" in landing
    assert "https://github.com/donb4iu/Kalaxy3/pull/77" in landing
    assert "https://github.com/donb4iu/Kalaxy3/branches" in landing
    assert "grafana.example.invalid" in landing
    assert "https://github.com/users/donb4iu/projects/15" in landing
    assert ("git-activity.html" in landing) == (git != "absent")
    assert ("Work disposition and decision evidence" in landing) == (git != "absent")
    return next(doc for doc in docs if doc["kind"] == "Deployment")


def verify(deployment: Dict[str, Any], expected: Set[str]) -> None:
    """Require unique mount paths and exact projected source/key mappings.

    Args:
        deployment: Rendered Kubernetes Deployment resource.
        expected: ConfigMap names expected in the projected volume.
    """
    annotations = deployment["spec"]["template"]["metadata"]["annotations"]
    assert annotations["sage.kalaxy3/experience-template-sha256"] == "c" * 64
    spec = deployment["spec"]["template"]["spec"]
    mounts = spec["containers"][0]["volumeMounts"]
    paths = [mount["mountPath"] for mount in mounts]
    assert len(paths) == len(set(paths)), paths
    for left, right in product(paths, repeat=2):
        assert not right.startswith(left.rstrip("/") + "/"), (left, right)
    volumes = {volume["name"]: volume for volume in spec["volumes"]}
    assert "git-observability" not in volumes
    assert ("architecture-helper" in volumes) == bool(expected)
    assert (DIRECTORY in paths) == ("sage-architecture-helper-page" in expected)
    if not expected:
        return
    projection = [m for m in mounts if m["name"] == "architecture-helper"]
    assert all(m["readOnly"] for m in projection)
    if "sage-architecture-helper-page" in expected:
        assert [m["mountPath"] for m in projection] == [DIRECTORY]
    else:
        assert {m["subPath"] for m in projection} == KEYS[
            "sage-git-observability-page"
        ]
        assert all(m["mountPath"] == DIRECTORY + "/" + m["subPath"]
                   for m in projection)
    sources = volumes["architecture-helper"]["projected"]["sources"]
    actual = {source["configMap"]["name"] for source in sources}
    assert actual == expected and len(sources) == len(expected)
    all_paths = []
    for source in sources:
        config = source["configMap"]
        items = config["items"]
        assert {item["key"] for item in items} == KEYS[config["name"]]
        assert all(item["key"] == item["path"] for item in items)
        all_paths.extend(item["path"] for item in items)
    assert len(all_paths) == len(set(all_paths))


def verify_operational_readiness() -> None:
    """Render absent, degraded, pending, zero and invalid observations."""
    def row(rc: int, stdout: str, name: str) -> Dict[str, Any]:
        """Create a result matching the native Ansible command loop.

        Args:
            rc: Command return code.
            stdout: Selected deployment status fields.
            name: Synthetic component name.
        """
        return {
            "rc": rc, "stdout": stdout, "stderr": "PRIVATE_ERROR_FIXTURE",
            "item": {"label": name, "namespace": "fixture", "name": name},
        }

    fixtures = [
        row(0, "2|2|3|3", "ready"),
        row(0, "3|1|4|4", "degraded"),
        row(0, "2||4|4", "zero-ready"),
        row(0, "2|2|4|3", "pending"),
        row(0, "0||4|4", "scaled-zero"),
        row(1, "PRIVATE_STDOUT_FIXTURE", "failed"),
        row(0, "PRIVATE_STDOUT_FIXTURE", "invalid"),
    ]
    snapshot = {
        "sage_readiness_observations": {"results": fixtures},
        "sage_readiness_observed_at": {"stdout": "2026-12-20T20:00:00Z"},
        "sage_readiness_rollout_sha256": "d" * 64,
    }
    for values in (None, snapshot):
        docs = render_resources("retained", "retained", values)
        landing = docs[0]["data"]["index.html"]
        spec = next(doc for doc in docs if doc["kind"] == "Deployment")
        annotations = spec["spec"]["template"]["metadata"]["annotations"]
        assert ("sage.kalaxy3/readiness-sha256" in annotations) == bool(values)
        assert "PRIVATE_STDOUT_FIXTURE" not in landing
        assert "PRIVATE_ERROR_FIXTURE" not in landing
        assert "production data scope" in landing
        if values:
            assert annotations["sage.kalaxy3/readiness-sha256"] == "d" * 64
            assert "2026-12-20T20:00:00Z" in landing
            for expected in ("2/2 replicas ready", "1/3 replicas ready",
                             "0/2 replicas ready", "Scaled to zero",
                             "not yet observed", "Observation unavailable"):
                assert expected in landing, expected
            assert landing.count("Observation unavailable.") == 2
        else:
            assert "Operational readiness not observed" in landing
    print("PASS bounded operational readiness render and missing-data cases")


def verify_readiness_collection() -> None:
    """Check the actual playbook lookup is narrowly read-only."""
    source = TEMPLATE.with_name("deploy-sage-e2e.yml")
    tasks = yaml.safe_load(source.read_text())[0]["pre_tasks"]
    task = next(item for item in tasks
                if item["name"] == "Read bounded operational deployment readiness")
    argv = task["ansible.builtin.command"]["argv"]
    assert argv[:9] == [
        "k3s", "kubectl", "--request-timeout=8s", "-n", "{{ item.namespace }}",
        "get", "deployment", "{{ item.name }}", "-o",
    ]
    assert argv[9] == ('jsonpath={.spec.replicas}{"|"}{.status.readyReplicas}'
                       '{"|"}{.metadata.generation}{"|"}'
                       '{.status.observedGeneration}')
    assert len(argv) == 10
    assert task["changed_when"] is False and task["no_log"] is True
    assert task["failed_when"] is False
    assert {(item["namespace"], item["name"]) for item in task["loop"]} == {
        ("radar", "radar"),
        ("observability", "kube-prometheus-stack-grafana"),
        ("ollama-amd", "ollama-amd"),
    }
    print("PASS exact read-only deployment status field and target allowlist")


def verify_continuous_readiness() -> None:
    """Check all nine exact template cases with the optional reader enabled."""
    for helper in ("absent", "retained", "supplied"):
        for git in ("absent", "retained", "supplied"):
            before = render_resources(helper, git)
            after = render_resources(
                helper, git, {"sage_readiness_projection_enabled": True}
            )
            assert len(before) == len(after)
            for original, candidate in zip(before, after):
                if original["kind"] == "Deployment":
                    spec = candidate["spec"]["template"]["spec"]
                    assert len(spec["containers"]) == 1
                    mount = spec["containers"][0]["volumeMounts"].pop(0)
                    volume = spec["volumes"].pop(0)
                    assert mount == {
                        "name": "continuous-readiness",
                        "mountPath": "/usr/share/nginx/html/sage-readiness",
                        "readOnly": True,
                    }
                    assert volume == {
                        "name": "continuous-readiness",
                        "configMap": {
                            "name": "sage-operational-readiness",
                            "optional": True,
                            "items": [{"key": "readiness.json",
                                       "path": "readiness.json"}],
                        },
                    }
                elif original["metadata"]["name"] == "sage-experience-page":
                    page = candidate["data"]["index.html"]
                    start = page.index("<!-- sage-continuous-readiness:start -->")
                    end = page.index("<!-- sage-continuous-readiness:end -->")
                    assert "Continuous operational readiness" in page[start:end]
                    assert "/sage-readiness/readiness.json" in page[start:end]
                    assert "sage-readiness-client" in page[start:end]
                    # Compare every other existing landing byte exactly.
                    start = page.rfind("\n", 0, start) + 1
                    end = page.index("\n", end) + 1
                    candidate["data"]["index.html"] = page[:start] + page[end:]
                assert original == candidate, original["kind"]
    print("PASS nine optional read-only mount cases; all other resources unchanged")


def task_sequence(tasks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Flatten normal execution blocks in their declared order.

    Args:
        tasks: Parsed Ansible task or block mappings.
    """
    sequence = []
    for task in tasks:
        if "block" in task:
            sequence.extend(task_sequence(task["block"]))
        else:
            sequence.append(task)
    return sequence


def name_difference(left: List[str], right: List[str]) -> List[str]:
    """Evaluate the Ansible difference contract for lists of resource names.

    Args:
        left: Names present on the existing workload.
        right: Names explicitly owned by the experience.
    """
    return [name for name in left if name not in right]


def reconciliation_accepts(deployment: Dict[str, Any],
                           expressions: List[str]) -> bool:
    """Evaluate the actual playbook ownership expressions on a fixture.

    Args:
        deployment: Existing rendered Deployment or a negative fixture.
        expressions: Exact parsed native assert expressions.
    """
    env = Environment(undefined=StrictUndefined)
    env.filters["difference"] = name_difference
    return all(bool(env.compile_expression(expression)(
        sage_live_deployment=deployment
    )) for expression in expressions)


def verify_reconciliation() -> None:
    """Qualify repeat activation of every declared projection combination."""
    source = TEMPLATE.with_name("deploy-sage-e2e.yml")
    play = yaml.safe_load(source.read_text())[0]
    sequence = task_sequence(play["tasks"])
    names = [task.get("name") for task in sequence]
    guard = "Require bounded nginx workload before replacing owned lists"
    apply = "Apply experience ConfigMaps, Service and Ingress"
    patch = "Atomically reconcile declared Deployment spec using JSON merge patch"
    expressions = sequence[names.index(guard)]["ansible.builtin.assert"]["that"]
    for helper, git, readiness in product(
        ("absent", "retained", "supplied"),
        ("absent", "retained", "supplied"), (False, True)
    ):
        docs = render_resources(helper, git, {
            "sage_readiness_projection_enabled": readiness
        })
        deployment = next(doc for doc in docs if doc["kind"] == "Deployment")
        assert reconciliation_accepts(deployment, expressions), (
            "No reactivation of declared workload", helper, git, readiness
        )
    assert names.index(guard) < names.index(apply) < names.index(patch)
    print("PASS all 18 declared existing workload shapes before experience apply")
    verify_reconciliation_negatives(deployment, expressions)


def verify_reconciliation_negatives(
    deployment: Dict[str, Any], expressions: List[str]
) -> None:
    """Preserve the retired mount and reject every unowned workload fixture.

    Args:
        deployment: Rendered Deployment with continuous readiness enabled.
        expressions: Exact native ownership assert expressions.
    """
    legacy = deepcopy(deployment)
    spec = legacy["spec"]["template"]["spec"]
    spec["volumes"].append({"name": "git-observability", "emptyDir": {}})
    spec["containers"][0]["volumeMounts"].append({
        "name": "git-observability", "mountPath": "/legacy"
    })
    assert reconciliation_accepts(legacy, expressions)
    for unexpected in ("volume", "mount", "sidecar", "init"):
        fixture = deepcopy(deployment)
        spec = fixture["spec"]["template"]["spec"]
        if unexpected == "volume":
            spec["volumes"].append({"name": "unowned", "emptyDir": {}})
        elif unexpected == "mount":
            spec["containers"][0]["volumeMounts"].append({
                "name": "unowned", "mountPath": "/unowned"
            })
        elif unexpected == "sidecar":
            spec["containers"].append({"name": "unowned"})
        else:
            spec["initContainers"] = [{"name": "unowned"}]
        assert not reconciliation_accepts(fixture, expressions), unexpected
    print("PASS retired volume allowed; unowned volume, mount, sidecar and init denied")


def main() -> int:
    """Run native projection and operational readiness cases."""
    verify_readiness_collection()
    verify_operational_readiness()
    verify_continuous_readiness()
    verify_reconciliation()
    for helper, git in product(("absent", "retained", "supplied"), repeat=2):
        expected = {name for name, state in zip(KEYS, (helper, git))
                    if state != "absent"}
        verify(render(helper, git), expected)
        print(f"PASS helper={helper} git={git}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

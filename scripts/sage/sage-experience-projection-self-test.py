#!/usr/bin/env python3
"""Exercise the actual experience template with all projection combinations."""

from itertools import product
from pathlib import Path
from typing import Any, Dict, Set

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


def render(helper: str, git: str) -> Dict[str, Any]:
    """Render new or retained projections for the requested presence flags.

    Args:
        helper: Architecture Helper state: absent, retained or supplied.
        git: Git observability state: absent, retained or supplied.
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
    env = Environment(undefined=StrictUndefined, trim_blocks=True)
    docs = list(yaml.safe_load_all(env.from_string(TEMPLATE.read_text()).render(
        **values
    )))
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


def main() -> int:
    """Run all retained and newly supplied projection cases."""
    for helper, git in product(("absent", "retained", "supplied"), repeat=2):
        expected = {name for name, state in zip(KEYS, (helper, git))
                    if state != "absent"}
        verify(render(helper, git), expected)
        print(f"PASS helper={helper} git={git}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

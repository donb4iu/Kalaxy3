"""Read-only worker health observations; never infer individual execution."""

from __future__ import annotations

import json
import math
import subprocess
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Dict

PROMETHEUS_SERVICE = "kube-prometheus-stack-prometheus"
GPU_QUERY = (
    'kalaxy3_gpu_utilization_ratio{job="node-exporter",node="amd64-03"}'
    ' and on(node,vendor,model,device) '
    '((time() - kalaxy3_gpu_sample_timestamp_seconds'
    '{job="node-exporter"}) < 120)'
)


def ollama_health(base: str, model: str) -> Dict[str, Any]:
    """Read the existing Ollama running-model endpoint without credentials."""
    with urllib.request.urlopen(base + "/api/ps", timeout=5) as result:
        value = json.loads(result.read(1_000_001))
    models = value.get("models")
    if not isinstance(models, list):
        raise ValueError("Invalid running-model response")
    return {"status": "observed", "service": "reachable",
            "model_resident": any(
                item.get("name", item.get("model")) == model
                for item in models if isinstance(item, dict)),
            "request_attribution": "not-established"}


def gpu_observation(raw: bytes) -> Dict[str, Any]:
    """Project only current finite GPU utilization samples and their identities."""
    data = json.loads(raw)
    if data.get("status") != "success":
        raise ValueError("Prometheus query failed")
    rows = data["data"]["result"]
    samples = []
    for row in rows:
        labels = row["metric"]
        if labels.get("node") != "amd64-03":
            continue
        stamp, value = row["value"]
        ratio = float(value)
        if not math.isfinite(ratio) or not 0 <= ratio <= 1:
            continue
        samples.append({"node": labels["node"], "device": labels.get("device"),
                        "model": labels.get("model"), "sample_epoch": stamp,
                        "utilization_ratio": ratio})
    return {"status": "observed" if samples else "no-fresh-samples",
            "source": "existing-prometheus-dashboard-metric",
            "samples": samples, "request_attribution": "not-established"}


def amd_health(kubeconfig: Path, model: str) -> Dict[str, Any]:
    """Query the existing cluster Prometheus service through scoped readback."""
    path = (
        "/api/v1/namespaces/observability/services/http:" +
        PROMETHEUS_SERVICE + ":9090/proxy/api/v1/query?" +
        urllib.parse.urlencode({"query": GPU_QUERY})
    )
    base = ["kubectl", "--kubeconfig", str(kubeconfig), "--context",
            "default", "--request-timeout=5s"]
    facts: Dict[str, Any] = {"request_attribution": "not-established"}
    try:
        result = subprocess.run(
            [*base, "-n", "ollama-amd", "exec", "deployment/ollama-amd",
             "--", "ollama", "ps"],
            capture_output=True, check=True, timeout=8,
        )
        rows = result.stdout.decode().splitlines()
        facts["service"] = "reachable"
        facts["model_resident"] = any(
            line.split() and line.split()[0] == model for line in rows[1:])
    except (OSError, subprocess.SubprocessError, ValueError):
        facts["service"] = "unavailable"
    try:
        result = subprocess.run(
            [*base, "get", "--raw", path],
            capture_output=True, check=True, timeout=8,
        )
        facts["gpu"] = gpu_observation(result.stdout)
    except (OSError, subprocess.SubprocessError, ValueError, KeyError, TypeError):
        facts["gpu"] = {"status": "unavailable"}
    return facts

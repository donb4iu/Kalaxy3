"""Exercise the actual Ansible transport against a fixture-only k3s command."""
import hashlib
import json
import os
import shlex
import stat
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, List

HERE = Path(__file__).resolve().parent
SOURCE_SHA256 = "aa04e2f5cf7c236f122a512596af0ca84a630e97964962e4fe31aa31ef40db4e"
CORRUPT_SHA256 = "88602721f4e0b64524be5b9f761cc9b09553bf0cd9138c7b2c51867c2e93eb45"
NAME = "sage-readiness-publisher"
NAMESPACE = "documentation"
IDENTITY = [
    "--as=system:serviceaccount:documentation:sage-readiness-publisher",
    "--as-group=system:serviceaccounts",
    "--as-group=system:serviceaccounts:documentation",
    "--as-group=system:authenticated",
]
ALLOW = {
    ("radar", "get", "deployment/radar"),
    ("observability", "get", "deployment/kube-prometheus-stack-grafana"),
    ("ollama-amd", "get", "deployment/ollama-amd"),
    (NAMESPACE, "patch", "configmap/sage-operational-readiness"),
}
DENY = {
    ("radar", "list", "deployments"),
    ("radar", "get", "deployment/other"),
    ("radar", "patch", "deployment/radar"),
    ("ollama-amd", "delete", "deployment/ollama-amd"),
    (NAMESPACE, "patch", "configmap/sage-experience-page"),
    (NAMESPACE, "patch", f"configmap/{NAME}"),
    (NAMESPACE, "create", "configmaps"),
    (NAMESPACE, "delete", "configmap/sage-operational-readiness"),
    (NAMESPACE, "get", "secret/any"),
    (NAMESPACE, "list", "secrets"),
    (NAMESPACE, "create", "pods"),
    (NAMESPACE, "create", "jobs"),
    (NAMESPACE, "create", "rolebindings"),
}


def require(condition: bool, reason: str) -> None:
    """Fail closed if the disposable fixture deviates from its exact contract.

    Args:
        condition: Required condition.
        reason: Bounded diagnostic.
    """
    if not condition:
        raise RuntimeError(reason)


def digest(data: bytes) -> str:
    """Compute SHA256 for byte identity.

    Args:
        data: Input bytes.
    """
    return hashlib.sha256(data).hexdigest()


def source_object(manifest: Dict[str, Any]) -> Dict[str, Any]:
    """Select the exact qualified source ConfigMap.

    Args:
        manifest: Rendered Kubernetes List.
    """
    return find_object(manifest, "ConfigMap", NAME)


def find_object(
    manifest: Dict[str, Any], kind: str, name: str
) -> Dict[str, Any]:
    """Select a uniquely named fixture resource.

    Args:
        manifest: Fixture Kubernetes List.
        kind: Exact Kubernetes resource kind.
        name: Exact resource name.
    """
    matches = [item for item in manifest["items"] if item["kind"] == kind
               and item["metadata"]["name"] == name
               and item["metadata"]["namespace"] == NAMESPACE]
    require(len(matches) == 1, "Unexpected fixture object identity.")
    return matches[0]


def audit(root: Path, event: Dict[str, Any]) -> None:
    """Preserve a local-only trace of fake API calls.

    Args:
        root: Temporary fixture root.
        event: Bounded event fields.
    """
    with (root / "events.jsonl").open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(event) + "\n")


def events(root: Path) -> List[Dict[str, Any]]:
    """Read the local-only trace.

    Args:
        root: Temporary fixture root.
    """
    return [json.loads(line) for line in
            (root / "events.jsonl").read_text().splitlines()]


def fixture_create(root: Path, args: List[str]) -> None:
    """Simulate create-only API operations after checking exact file bytes.

    Args:
        root: Isolated fixture directory.
        args: Arguments after the kubectl prefix.
    """
    dry = args[:2] == ["create", "--dry-run=server"]
    prefix = ["create", "--dry-run=server", "-f"] if dry else ["create", "-f"]
    require(args[:-1] == prefix and args[-1] != "-",
            "Native creation must use a transferred private file.")
    target = Path(args[-1])
    require(target.is_file() and stat.S_IMODE(target.stat().st_mode) == 0o600,
            "Target manifest is not private.")
    raw = target.read_bytes()
    require(raw == (root / "expected.json").read_bytes(),
            "Manifest bytes changed during actual Ansible transfer.")
    manifest = json.loads(raw)
    source = source_object(manifest)
    code = source["data"]["publisher.py"]
    require(digest(code.encode()) == SOURCE_SHA256, "Qualified source differs.")
    cronjob = find_object(manifest, "CronJob", NAME)
    require(cronjob["spec"]["suspend"] is True, "Initial job is not suspended.")
    audit(root, {"operation": "dry-run" if dry else "create",
                 "manifest_path": str(target), "sha256": digest(raw)})
    if not dry:
        require(not (root / "live.json").exists(), "Repeated create forbidden.")
        if (root / "mode").read_text() == "corrupt":
            source["data"]["publisher.py"] = code.replace("\\", "\\\\").replace("\n", "\\n")
            require(digest(source["data"]["publisher.py"].encode()) ==
                    CORRUPT_SHA256, "Historical corruption not reproduced.")
        (root / "live.json").write_text(json.dumps(manifest))
    print("fixture create-only operation accepted")


def fixture_auth(root: Path, args: List[str]) -> int:
    """Simulate the exact named authorization contract without a real API.

    Args:
        root: Isolated fixture directory.
        args: Arguments after the kubectl prefix.
    """
    require(args[:-6] == IDENTITY and args[-6] == "-n" and
            args[-4:-2] == ["auth", "can-i"], "Unexpected impersonation scope.")
    subject = (args[-5], args[-2], args[-1])
    require(subject in ALLOW | DENY, "Unexpected permission probe.")
    require((root / "live.json").is_file(), "Authorization before create.")
    audit(root, {"operation": "auth", "target": list(subject)})
    print("yes" if subject in ALLOW else "no")
    return 0 if subject in ALLOW else 1


def fixture_get(root: Path, args: List[str]) -> None:
    """Return only the named source or CronJob from the simulated API.

    Args:
        root: Isolated fixture directory.
        args: Arguments after the kubectl prefix.
    """
    require(args[:3] == ["-n", NAMESPACE, "get"] and
            args[4:] == [NAME, "-o", "json"], "Unexpected API read.")
    kind = {"configmap": "ConfigMap", "cronjob": "CronJob"}.get(args[3])
    require(kind is not None, "Unexpected API resource kind.")
    manifest = json.loads((root / "live.json").read_text())
    audit(root, {"operation": "get", "kind": kind})
    print(json.dumps(find_object(manifest, kind, NAME)))


def fixture_enable(root: Path, args: List[str]) -> None:
    """Simulate enabling only after all checkable prerequisites.

    Args:
        root: Isolated fixture directory.
        args: Arguments after the kubectl prefix.
    """
    require(args == ["-n", NAMESPACE, "patch", "cronjob", NAME,
                     "--type=merge", "-p", '{"spec":{"suspend":false}}'],
            "Unexpected mutation outside the dedicated schedule.")
    record = events(root)
    probes = [tuple(item["target"]) for item in record if item["operation"] == "auth"]
    require(len(probes) == 17 and set(probes) == ALLOW | DENY,
            "Incomplete or broadened authorization checks.")
    kinds = {item["kind"] for item in record if item["operation"] == "get"}
    require(kinds == {"ConfigMap", "CronJob"}, "Live readback not performed.")
    manifest = json.loads((root / "live.json").read_text())
    require(digest(source_object(manifest)["data"]["publisher.py"].encode()) ==
            SOURCE_SHA256, "Corrupted live source reached scheduling.")
    find_object(manifest, "CronJob", NAME)["spec"]["suspend"] = False
    (root / "live.json").write_text(json.dumps(manifest))
    audit(root, {"operation": "enable"})
    print("fixture dedicated schedule enabled")


def fixture_cli(args: List[str]) -> int:
    """Handle only the expected safe simulated commands; never reach Kubernetes.

    Args:
        args: Command arguments from the temporary k3s wrapper.
    """
    root = Path(os.environ["SAGE_TRANSPORT_FIXTURE_ROOT"])
    require((root / "fixture-only").read_text() == "no-real-api",
            "Fixture-only marker missing.")
    require(args and args[0] == "kubectl", "Unexpected fake k3s command.")
    command = args[1:]
    if command[0] == "create":
        fixture_create(root, command)
    elif command[:len(IDENTITY)] == IDENTITY:
        return fixture_auth(root, command)
    elif command[:3] == ["-n", NAMESPACE, "get"]:
        fixture_get(root, command)
    elif command[:3] == ["-n", NAMESPACE, "patch"]:
        fixture_enable(root, command)
    else:
        raise RuntimeError("Unrecognized fake API operation.")
    return 0


def build_fixture(root: Path, mode: str) -> Dict[str, str]:
    """Create an isolated local-only Ansible inventory and fake k3s API.

    Args:
        root: Fresh private temporary directory.
        mode: Successful or historically corrupted simulated storage.
    """
    (root / "fixture-only").write_text("no-real-api")
    (root / "mode").write_text(mode)
    (root / "events.jsonl").touch()
    expected = subprocess.check_output(
        [sys.executable, "-B", str(HERE / "render-readiness-publisher.py")]
    )
    (root / "expected.json").write_bytes(expected)
    bindir = root / "bin"
    bindir.mkdir()
    fake = bindir / "k3s"
    fake.write_text("#!/bin/sh\nexec " + shlex.join(
        [sys.executable, str(Path(__file__).resolve()), "--fixture-cli"]
    ) + ' "$@"\n')
    fake.chmod(0o700)
    (root / "inventory.ini").write_text("arm64-01 ansible_connection=local\n")
    (root / "ansible.cfg").write_text("[defaults]\nretry_files_enabled=False\n")
    env = {k: v for k, v in os.environ.items() if not k.startswith("ANSIBLE_")}
    env.update({
        "SAGE_TRANSPORT_FIXTURE_ROOT": str(root),
        "ANSIBLE_CONFIG": str(root / "ansible.cfg"),
        "ANSIBLE_LOCAL_TEMP": str(root / "local-ansible"),
        "ANSIBLE_REMOTE_TEMP": str(root / "remote-ansible"),
        "KUBECONFIG": str(root / "no-real-kubeconfig"),
        "TMPDIR": str(root),
        "PATH": os.pathsep.join([str(bindir), str(Path(sys.executable).parent),
                                 os.environ.get("PATH", "")]),
    })
    return env


def run_case(mode: str) -> None:
    """Execute actual native playbook and check the resulting fixture-only trace.

    Args:
        mode: Good or deliberately corrupted simulated API storage.
    """
    with tempfile.TemporaryDirectory(prefix="sage-readiness-transport-test.") as temp:
        root = Path(temp)
        env = build_fixture(root, mode)
        ansible = Path(sys.executable).parent / "ansible-playbook"
        require(ansible.is_file(), "Use the existing Ansible virtual environment.")
        settings = {"ansible_connection": "local", "ansible_become": False,
                    "ansible_python_interpreter": sys.executable,
                    "sage_readiness_publisher_activate": True}
        result = subprocess.run([
            str(ansible), "-i", str(root / "inventory.ini"), "--limit", "arm64-01",
            str(HERE / "deploy-sage-readiness-publisher.yml"),
            "--extra-vars", json.dumps(settings),
        ], env=env, cwd=root, text=True, stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, timeout=240, check=False)
        trace = events(root)
        operations = [item["operation"] for item in trace]
        # Require actual file transfer in both the positive and negative cases.
        expected = ["dry-run", "create"] + ["auth"] * 17 + ["get", "get"]
        require(operations == expected + (["enable"] if mode == "good" else []),
                f"Unexpected native trace for {mode}: {operations}\n{result.stdout}")
        require((result.returncode == 0) == (mode == "good"),
                f"Unexpected playbook outcome for {mode}:\n{result.stdout}")
        if mode == "corrupt":
            require("BLOCKED: live publisher source or suspension differs" in result.stdout,
                    "Negative result did not originate at the live byte guard.")
        for item in trace[:2]:
            require(not Path(item["manifest_path"]).exists(),
                    "Temporary target manifest was not removed.")
        require(not list(root.glob("sage-readiness-manifest.*")),
                "Temporary controller manifest was not removed.")
        print(f"PASS actual native Ansible transport case: {mode}", flush=True)


def main() -> int:
    """Dispatch fixture CLI or the two actual Ansible regression cases."""
    if sys.argv[1:2] == ["--fixture-cli"]:
        return fixture_cli(sys.argv[2:])
    require(not sys.argv[1:], "Unexpected fixture argument.")
    run_case("good")
    run_case("corrupt")
    print("PASS simulated API only; no production qualification or mutation claimed.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (RuntimeError, OSError, ValueError, KeyError, subprocess.SubprocessError) as error:
        print(f"BLOCKED: {error}", file=sys.stderr)
        sys.exit(2)

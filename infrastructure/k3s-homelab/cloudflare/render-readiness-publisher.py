"""Render the PR86-qualified publisher for explicit local activation."""
import hashlib
import json
import os
import stat
import sys
from pathlib import Path
from typing import Any, Dict, List

import sage_readiness_publisher as publisher

SOURCE_SHA256 = "aa04e2f5cf7c236f122a512596af0ca84a630e97964962e4fe31aa31ef40db4e"
ARTIFACT_SHA256 = "80cf729abad3ebdfeaa40ff434a74c3ae87808688aa6529812c348ad9295d765"
QUALIFICATION_COMMIT = "5ea173dd9c127ffd309103a3e28efc86e6563b40"
QUALIFICATION_RUN = "50688777906"
IMAGE = (
    "docker.io/library/python@sha256:"
    "d348349087e79cfc52b4a3eda389c62ff9cee8f71f01cafb9e0f4e3e7eb70c14"
)


def render() -> List[Dict[str, Any]]:
    """Bind the qualified collector and image; keep the job initially suspended."""
    source = Path(publisher.__file__).read_bytes()
    if hashlib.sha256(source).hexdigest() != SOURCE_SHA256:
        raise ValueError("Collector differs from qualified PR86 bytes.")
    resources = publisher.resources(IMAGE, source.decode("utf-8"))
    for resource in resources:
        # The initialization ConfigMap is created only by the local playbook.
        resource["metadata"] = dict(resource["metadata"])
        resource["metadata"]["annotations"] = {
            "sage.kalaxy3/qualification-commit": QUALIFICATION_COMMIT,
            "sage.kalaxy3/qualification-run": QUALIFICATION_RUN,
            "sage.kalaxy3/qualification-artifact-sha256": ARTIFACT_SHA256,
            "sage.kalaxy3/publisher-source-sha256": SOURCE_SHA256,
        }
        if resource["kind"] == "CronJob":
            spec = resource["spec"]
            spec["suspend"] = True
            pod = spec["jobTemplate"]["spec"]["template"]["spec"]
            pod["nodeSelector"] = {"kubernetes.io/arch": "amd64"}
    return resources


def self_test() -> None:
    """Verify the local activation changes only scheduling and provenance."""
    result = render()
    original = publisher.resources(
        IMAGE, Path(publisher.__file__).read_text(encoding="utf-8")
    )
    assert len(result) == len(original)
    for actual, expected in zip(result, original):
        annotations = actual["metadata"].pop("annotations")
        assert annotations["sage.kalaxy3/qualification-run"] == QUALIFICATION_RUN
        if actual["kind"] == "CronJob":
            assert actual["spec"].pop("suspend") is True
            pod = actual["spec"]["jobTemplate"]["spec"]["template"]["spec"]
            assert pod.pop("nodeSelector") == {"kubernetes.io/arch": "amd64"}
        assert actual == expected
    print("PASS qualified collector, exact image, suspended initial job and RBAC")


def manifest_bytes() -> bytes:
    """Return the exact native JSON List independently of shell or Jinja."""
    value = {"apiVersion": "v1", "kind": "List", "items": render()}
    return (json.dumps(value) + "\n").encode("utf-8")


def write_manifest(path: Path) -> None:
    """Write exact bytes into a pre-created, private regular file.

    Args:
        path: Controller-local tempfile owned by the invoking user.
    """
    # Open without following links or implicitly creating/truncating a file.
    fd = os.open(path, os.O_WRONLY | os.O_NOFOLLOW)
    with os.fdopen(fd, "wb") as stream:
        info = os.fstat(stream.fileno())
        if (not stat.S_ISREG(info.st_mode)
                or stat.S_IMODE(info.st_mode) != 0o600
                or info.st_uid != os.geteuid()):
            raise ValueError("Require an existing private controller tempfile.")
        os.ftruncate(stream.fileno(), 0)
        stream.write(manifest_bytes())


def main() -> None:
    """Emit exact JSON bytes or exercise the pure rendering contract."""
    args = sys.argv[1:]
    if args == ["--self-test"]:
        self_test()
    elif not args:
        sys.stdout.buffer.write(manifest_bytes())
    elif len(args) == 2 and args[0] == "--output":
        write_manifest(Path(args[1]))
    else:
        raise SystemExit("Use no arguments, --output FILE or --self-test.")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Retain and independently attest exact internal evidence, outside public Git."""

from __future__ import annotations

import argparse
import base64
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path
from types import ModuleType
from typing import Any

from workflow import private_evidence as storage

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts/sage/sage-remote-signing"))
from sage_signing.private_receipt import (  # noqa: E402
    AUDIT_SCHEMA, canonical_bytes, check_custody, check_private_audit,
)


def publisher() -> ModuleType:
    """Reuse the canonical publisher's structural-only validator."""
    spec = importlib.util.spec_from_file_location(
        "private_evidence_publisher", ROOT / "scripts/sage/sage-publish.py",
    )
    if spec is None or spec.loader is None:
        raise RuntimeError("Canonical evidence publisher unavailable")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def facts(data: bytes, repo: Path | None) -> dict[str, Any]:
    """Validate an immutable package snapshot before custody or review.

    Args:
        data: Exact package bytes to validate.
        repo: Canonical trusted checkout, or None for isolated regression tests.
    """
    if not 0 < len(data) <= storage.MAX_PACKAGE:
        raise ValueError("Invalid package size")
    module = publisher()
    with tempfile.TemporaryDirectory(prefix="sage-private-") as directory:
        path = Path(directory) / "package.zip"
        path.write_bytes(data)
        manifest, _ = module.package_check(path, repo, structural_only=True)
        with zipfile.ZipFile(path) as archive:
            record = archive.read("payload/" + manifest["record_path"])
        scalars, _, _, _ = module.parse_frontmatter(record.decode("utf-8"))
        if scalars.get("classification") != "internal":
            raise PermissionError("Private custody currently accepts internal only")
    return {"evidence_id": manifest["evidence_id"],
            "package_sha256": storage.sha256(data), "package_size": len(data)}


def read_package(path: Path) -> bytes:
    """Take one bounded snapshot of the package.

    Args:
        path: Local internal package outside Git.
    """
    with storage.outside_git(path, ROOT).open("rb") as stream:
        return stream.read(storage.MAX_PACKAGE + 1)


def read_json(path: Path) -> dict[str, Any]:
    """Read an owner-controlled private JSON record.

    Args:
        path: Custody, receipt or signature record outside Git.
    """
    value = json.loads(storage.outside_git(path, ROOT).read_bytes())
    if not isinstance(value, dict):
        raise ValueError("Expected JSON object")
    return value


def write_private(path: Path, data: bytes) -> None:
    """Write new private bytes once, without replacing earlier evidence.

    Args:
        path: Output outside Git in an existing private directory.
        data: Exact output bytes.
    """
    destination = storage.outside_git(path, ROOT)
    flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY
    fd = os.open(destination, flags, 0o600)
    with os.fdopen(fd, "wb") as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())


def require_new_output(path: Path) -> None:
    """Reject unusable output paths before a remote operation.

    Args:
        path: Proposed new private output.
    """
    target = storage.outside_git(path, ROOT)
    if target.exists() or not target.parent.is_dir():
        raise ValueError("Output must be new, in an existing private directory")


def approve_upload(config: dict[str, Any], config_sha: str,
                   identity: dict[str, Any]) -> None:
    """Request explicit exact package/destination custody approval, not release.

    Args:
        config: Separately approved destination configuration.
        config_sha: Approved configuration digest.
        identity: Canonical package facts.
    """
    if not sys.stdin.isatty():
        raise PermissionError("Interactive custody approval required")
    challenge = f'{config_sha}:{identity["package_sha256"]}'
    print(json.dumps({"destination": config["endpoint"], "bucket": config["bucket"],
                      "authority_reference": config["authority_reference"],
                      **identity}, sort_keys=True))
    print("Approve only after separate storage/access authorization is established.")
    if input(f"Type this exact custody approval: {challenge}\n> ").strip() != challenge:
        raise PermissionError("Custody approval did not match")


def validate_readback(data: bytes, custody: dict[str, Any]) -> None:
    """Revalidate canonical identity from the actual retained version.

    Args:
        data: Independently retrieved bytes.
        custody: Exact object reference.
    """
    observed = facts(data, ROOT)
    if any(custody[key] != value for key, value in observed.items()):
        raise ValueError("Retained package identity does not match receipt")


def attestation(custody: dict[str, Any], findings: bytes,
                decision: str) -> dict[str, Any]:
    """Prepare an unsigned receipt binding actual independent findings.

    Args:
        custody: Verified private object reference.
        findings: Auditor's actual independent findings bytes.
        decision: Independent Auditor disposition of the evidence.
    """
    if not findings.strip():
        raise ValueError("Actual independent review findings are required")
    result = {"schema": AUDIT_SCHEMA, "classification": "internal",
              "signer_role": "auditor", "disposition": "executed",
              "custody": custody, "findings_sha256": storage.sha256(findings),
              "decision": decision}
    return check_private_audit(result, "auditor")


def verify_signature(receipt: bytes, signature: dict[str, Any],
                     trusted_base: str) -> None:
    """Verify exact signed bytes with prior trusted main's Auditor public key.

    Args:
        receipt: Canonical private audit receipt bytes.
        signature: Existing remote-signing result.
        trusted_base: Explicit trusted admitted commit, not a candidate key.
    """
    import re
    if not re.fullmatch(r"[0-9a-f]{40}", trusted_base):
        raise ValueError("Expected full trusted base commit")
    if (signature.get("schema") != "sage-private-evidence-signature-v1"
            or signature.get("sha256") != storage.sha256(receipt)
            or signature.get("signer_role") != "auditor"
            or signature.get("signature_algorithm") != "pkcs1v15"
            or signature.get("hash_algorithm") != "sha2-256"
            or type(signature.get("key_version")) is not int
            or signature["key_version"] < 1):
        raise ValueError("Signature envelope is not bound to private Auditor receipt")
    subprocess.run(["git", "merge-base", "--is-ancestor", trusted_base,
                    "refs/remotes/origin/main"], cwd=ROOT, check=True)
    pem = subprocess.check_output(
        ["git", "show", trusted_base + ":.github/sage/authorized-signers/auditor.pem"],
        cwd=ROOT,
    )
    with tempfile.TemporaryDirectory(prefix="sage-private-verify-") as directory:
        root = Path(directory)
        (root / "key.pem").write_bytes(pem)
        (root / "receipt").write_bytes(receipt)
        raw = base64.b64decode(signature["signature_b64"], validate=True)
        if len(raw) != 384:
            raise ValueError("Expected trusted 3072-bit RSA signature")
        (root / "signature").write_bytes(raw)
        subprocess.run(["openssl", "dgst", "-sha256", "-verify",
                        str(root / "key.pem"), "-signature",
                        str(root / "signature"), str(root / "receipt")],
                       check=True, capture_output=True)


def auditor_readiness(url: str, approved_destination: str) -> dict[str, Any]:
    """Use existing Access authentication to inspect role capability, not sign.

    Args:
        url: Independently administered, approved Auditor Access application.
        approved_destination: Exact approved destination configuration digest.
    """
    from urllib.request import HTTPRedirectHandler, Request, build_opener
    path = ROOT / "scripts/sage/sage-remote-signing/tools/operator.py"
    spec = importlib.util.spec_from_file_location("existing_signer_client", path)
    if spec is None or spec.loader is None:
        raise RuntimeError("Existing signer client unavailable")
    operator = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(operator)
    token = operator.cloudflare_token(url)

    class NoRedirect(HTTPRedirectHandler):
        """Prevent forwarding the role token to another origin."""

        def redirect_request(self, req: Any, fp: Any, code: int,
                             msg: str, headers: Any, newurl: str) -> None:
            """Refuse every redirect carrying a role credential.

            Args:
                req: Original request.
                fp: Response body.
                code: Redirect status.
                msg: Status text.
                headers: Response headers.
                newurl: Untrusted redirect target.
            """
            return None

    request = Request(url.rstrip("/") + "/v1/capabilities", headers={
        "Cf-Access-Token": token, "Cf-Access-Jwt-Assertion": token,
    })
    with build_opener(NoRedirect()).open(request, timeout=20) as response:
        result = json.loads(response.read(65537))
    if (result.get("signer_role") != "auditor"
            or result.get("private_evidence_destination_sha256") != approved_destination
            or result.get("publication_authorized") is not False):
        raise PermissionError("Auditor destination capability not established")
    return {"attestation_readiness": "role-capability-observed",
            "independent_custody": "requires-separate-administration-verification",
            "signing_authorized": False}


def execute(args: argparse.Namespace) -> None:
    """Execute a single explicitly selected private custody/review operation.

    Args:
        args: Validated CLI arguments.
    """
    config = storage.load_destination(
        storage.outside_git(args.config, ROOT), args.config_sha256,
    )
    client, anonymous = storage.clients(config, args.profile)
    readiness = storage.qualify(client, anonymous, config)
    if args.operation == "qualify":
        readiness["destination_sha256"] = args.config_sha256
        readiness["attestation_readiness"] = "not-established"
        if args.auditor_url:
            readiness.update(auditor_readiness(args.auditor_url, args.config_sha256))
        print(json.dumps(readiness, sort_keys=True))
        return
    if args.operation == "retain":
        require_new_output(args.output)
        data = read_package(args.package)
        identity = facts(data, ROOT)
        approve_upload(config, args.config_sha256, identity)
        custody = storage.retain(client, anonymous, data, identity["evidence_id"],
                                 config, args.config_sha256)
        write_private(args.output, canonical_bytes(check_custody(custody)))
        print("Private custody verified; audit and publication not authorized")
        return
    custody = check_custody(read_json(args.custody))
    data = storage.verified_version(client, anonymous, custody, config,
                                    args.config_sha256)
    validate_readback(data, custody)
    if args.operation == "retrieve":
        write_private(args.output, data)
        print("Independent role readback verified; no audit decision inferred")
        return
    findings = storage.outside_git(args.findings, ROOT).read_bytes()
    if args.operation == "prepare-attestation":
        result = attestation(custody, findings, args.decision)
        write_private(args.output, canonical_bytes(result))
        print("Unsigned receipt prepared; independent signature required")
        return
    raw = storage.outside_git(args.receipt, ROOT).read_bytes()
    result = check_private_audit(json.loads(raw), "auditor")
    if (raw != canonical_bytes(result) or result["custody"] != custody
            or result["findings_sha256"] != storage.sha256(findings)):
        raise ValueError("Private receipt does not bind exact readback and findings")
    verify_signature(raw, read_json(args.signature), args.trusted_base)
    print(f'Private Auditor attestation verified; decision={result["decision"]}; '
          "no publication authority")


def parse_args() -> argparse.Namespace:
    """Parse explicit role-specific custody operations and private paths."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--config-sha256", required=True)
    parser.add_argument("--profile", required=True)
    commands = parser.add_subparsers(dest="operation", required=True)
    qualification = commands.add_parser("qualify")
    qualification.add_argument("--auditor-url")
    retain = commands.add_parser("retain")
    retain.add_argument("--package", type=Path, required=True)
    retain.add_argument("--output", type=Path, required=True)
    for operation in ("retrieve", "prepare-attestation", "verify"):
        command = commands.add_parser(operation)
        command.add_argument("--custody", type=Path, required=True)
        if operation != "verify":
            command.add_argument("--output", type=Path, required=True)
        if operation != "retrieve":
            command.add_argument("--findings", type=Path, required=True)
        if operation == "prepare-attestation":
            command.add_argument("--decision", choices=("accepted", "qualified",
                                                        "rejected"), required=True)
        if operation == "verify":
            command.add_argument("--receipt", type=Path, required=True)
            command.add_argument("--signature", type=Path, required=True)
            command.add_argument("--trusted-base", required=True)
    return parser.parse_args()


def main() -> int:
    """Fail closed without reporting credentials or private payloads."""
    try:
        execute(parse_args())
        return 0
    except Exception as exc:
        print(f"STOP: {type(exc).__name__}; private operation incomplete. "
              "Retain local evidence; reconcile prior object versions before retry.",
              file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())

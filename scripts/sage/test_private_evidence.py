"""Private custody and early planning regressions, without live credentials."""

import base64
import importlib.util
import io
import json
import os
import sys
import subprocess
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from unittest.mock import patch
from types import ModuleType

from workflow import private_evidence as storage

sys.path.insert(0, str(Path(__file__).resolve().parent / "sage-remote-signing"))
from sage_signing.private_receipt import check_custody  # noqa: E402

DATA = b"synthetic private package"
CANARY = b"public-free synthetic canary"
EVIDENCE = "SAGE-K3-OBS-20261211-001"
DEST = "a" * 64
CONFIG = {
    "schema": storage.CONFIG_SCHEMA, "endpoint": "https://storage.example.test",
    "bucket": "sage-internal", "canary_version": "canary-v1",
    "canary_sha256": storage.sha256(CANARY), "authority_reference": "test-only",
}


def cli_module() -> ModuleType:
    """Load the private CLI without invoking any provider."""
    path = Path(__file__).with_name("sage-private-evidence.py")
    spec = importlib.util.spec_from_file_location("test_private_cli", path)
    if spec is None or spec.loader is None:
        raise RuntimeError("Private evidence CLI missing")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def command(root: Path, *args: str) -> bytes:
    """Run isolated local test commands without accessing real keys.

    Args:
        root: Disposable fixture directory.
        args: Complete command arguments.
    """
    return subprocess.check_output(list(args), cwd=root, stderr=subprocess.DEVNULL)


class ProviderError(Exception):
    """Represent a structured S3 provider error without an SDK dependency."""

    def __init__(self, code: str) -> None:
        """Set provider error code.

        Args:
            code: SDK-style error code.
        """
        self.response = {"Error": {"Code": code}}
        super().__init__(code)


class Storage:
    """Minimal versioned test storage, with fault injection."""

    def __init__(self, anonymous: bool = False) -> None:
        """Initialize default private versioned state.

        Args:
            anonymous: Whether GET has no authenticated identity.
        """
        self.anonymous = anonymous
        self.public = False
        self.policy = False
        self.versioning = True
        self.lock = True
        self.expired = False
        self.puts = 0
        self.objects = {(storage.CANARY_KEY, "canary-v1"): CANARY}

    def get_bucket_versioning(self, **kwargs: Any) -> dict[str, Any]:
        """Return configured versioning status.

        Args:
            kwargs: Provider request parameters.
        """
        return {"Status": "Enabled" if self.versioning else "Suspended"}

    def get_bucket_policy(self, **kwargs: Any) -> dict[str, Any]:
        """Return policy when present, otherwise explicit absence.

        Args:
            kwargs: Provider request parameters.
        """
        if not self.policy:
            raise ProviderError("NoSuchBucketPolicy")
        return {"Policy": "{}"}

    def get_object_lock_configuration(self, **kwargs: Any) -> dict[str, Any]:
        """Return configured immutable retention support.

        Args:
            kwargs: Provider request parameters.
        """
        if not self.lock:
            return {}
        return {"ObjectLockConfiguration": {"ObjectLockEnabled": "Enabled",
                "Rule": {"DefaultRetention": {"Mode": "GOVERNANCE", "Days": 1}}}}

    def get_object(self, **kwargs: Any) -> dict[str, Any]:
        """Read the exact version or refuse anonymous access.

        Args:
            kwargs: Provider object address.
        """
        if self.anonymous and not self.public:
            raise ProviderError("AccessDenied")
        version = kwargs["VersionId"]
        value = self.objects[(kwargs["Key"], version)]
        return {"VersionId": version, "ContentLength": len(value),
                "Body": io.BytesIO(value)}

    def get_object_retention(self, **kwargs: Any) -> dict[str, Any]:
        """Return active or expired version-specific retention.

        Args:
            kwargs: Provider object address.
        """
        offset = -1 if self.expired else 1
        return {"Retention": {"Mode": "GOVERNANCE", "RetainUntilDate":
                datetime.now(timezone.utc) + timedelta(days=offset)}}

    def put_object(self, **kwargs: Any) -> dict[str, Any]:
        """Simulate atomic create-if-absent, not replacement.

        Args:
            kwargs: Provider write parameters.
        """
        self.puts += 1
        key = kwargs["Key"]
        if kwargs["IfNoneMatch"] != "*":
            raise AssertionError("Unconditional write")
        if (key, "v1") in self.objects:
            raise ProviderError("PreconditionFailed")
        self.objects[(key, "v1")] = kwargs["Body"]
        return {"VersionId": "v1"}

    def head_object(self, **kwargs: Any) -> dict[str, Any]:
        """Resolve existing version for recovery without rewriting.

        Args:
            kwargs: Provider object address.
        """
        if (kwargs["Key"], "v1") not in self.objects:
            raise ProviderError("NoSuchKey")
        return {"VersionId": "v1"}


class CustodyTests(unittest.TestCase):
    """Exercise refusal, exact version verification and resumable custody."""

    def setUp(self) -> None:
        """Create independent authenticated and anonymous test clients."""
        self.writer = Storage()
        self.anon = Storage(anonymous=True)
        self.anon.objects = self.writer.objects

    def retain(self) -> dict[str, Any]:
        """Retain the synthetic payload through the actual adapter."""
        return storage.retain(self.writer, self.anon, DATA, EVIDENCE, CONFIG, DEST)

    def test_readiness_is_not_authority(self) -> None:
        """Verify read-only qualification grants neither upload nor audit."""
        result = storage.qualify(self.writer, self.anon, CONFIG)
        self.assertEqual(result["storage_readiness"], "qualified")
        self.assertFalse(result["upload_authorized"])
        self.assertIn("not-established", result["independent_custody"])
        self.assertEqual(self.writer.puts, 0)

    def test_unsafe_destination_stops_before_put(self) -> None:
        """Reject public access, bucket policy, missing lock and versioning."""
        for client, field, value in (
            (self.writer, "policy", True), (self.writer, "lock", False),
            (self.writer, "versioning", False), (self.anon, "public", True),
        ):
            original = getattr(client, field)
            setattr(client, field, value)
            with self.assertRaises((ValueError, PermissionError)):
                self.retain()
            setattr(client, field, original)
        self.assertEqual(self.writer.puts, 0)

    def test_exact_version_and_recovery(self) -> None:
        """Verify exact stored bytes, then recover the existing immutable version."""
        receipt = check_custody(self.retain())
        self.assertEqual(storage.verified_version(
            self.writer, self.anon, receipt, CONFIG, DEST), DATA)
        self.assertEqual(self.retain(), receipt)
        self.assertEqual(len(self.writer.objects), 2)
        self.writer.objects[(receipt["key"], "v2")] = b"later"
        self.assertEqual(storage.verified_version(
            self.writer, self.anon, receipt, CONFIG, DEST), DATA)

    def test_wrong_version_digest_destination_retention(self) -> None:
        """Reject changed identity, content, and expired retention."""
        receipt = self.retain()
        with self.assertRaises(PermissionError):
            storage.verified_version(self.writer, self.anon, receipt, CONFIG, "b"*64)
        self.writer.expired = True
        with self.assertRaises(ValueError):
            storage.verified_version(self.writer, self.anon, receipt, CONFIG, DEST)
        self.writer.expired = False
        self.writer.objects[(receipt["key"], "v1")] = b"tampered"
        with self.assertRaises(ValueError):
            storage.verified_version(self.writer, self.anon, receipt, CONFIG, DEST)

    def test_destination_hash_and_transport(self) -> None:
        """Do not accept destination drift or insecure HTTP."""
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.json"
            content = json.dumps(CONFIG).encode()
            path.write_bytes(content)
            self.assertEqual(storage.load_destination(path, storage.sha256(content)), CONFIG)
            with self.assertRaises(ValueError):
                storage.load_destination(path, DEST)
            content = json.dumps({**CONFIG, "endpoint": "http://host"}).encode()
            path.write_bytes(content)
            with self.assertRaises(ValueError):
                storage.load_destination(path, storage.sha256(content))

    def test_early_planning_inactive_and_qualified(self) -> None:
        """Planning never confers authority even with observed storage."""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with patch.dict(os.environ, {}, clear=True):
                result = storage.planning_readiness(root)
                self.assertEqual(result["storage_readiness"], "not-configured")
                self.assertFalse(result["upload_authorized"])
            config = root.parent / f"{root.name}-destination.json"
            try:
                content = json.dumps(CONFIG).encode()
                config.write_bytes(content)
                with patch.dict(os.environ, {
                    "SAGE_PRIVATE_CUSTODY_CONFIG": str(config),
                    "SAGE_PRIVATE_CUSTODY_SHA256": storage.sha256(content),
                    "SAGE_PRIVATE_CUSTODY_PROFILE": "fixture",
                }), patch.object(storage, "clients", return_value=(self.writer, self.anon)):
                    result = storage.planning_readiness(root)
                    self.assertEqual(result["storage_readiness"], "qualified")
                    self.writer.policy = True
                    self.assertEqual(storage.planning_readiness(root)["storage_readiness"],
                                     "blocked")
            finally:
                config.unlink(missing_ok=True)
            self.assertEqual(self.writer.puts, 0)

    def test_real_fixture_signature_and_findings_binding(self) -> None:
        """Verify RSA receipt against an admitted fixture key, not production keys."""
        module = cli_module()
        custody = self.retain()
        receipt = module.attestation(custody, b"independent fixture findings",
                                     "qualified")
        raw = module.canonical_bytes(receipt)
        self.assertEqual(receipt["decision"], "qualified")
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            repo = root / "repo"
            repo.mkdir()
            command(repo, "git", "init", "-q")
            command(repo, "git", "config", "user.name", "Fixture")
            command(repo, "git", "config", "user.email", "fixture@example.test")
            keys = repo / ".github/sage/authorized-signers"
            keys.mkdir(parents=True)
            key = root / "test-private.pem"
            command(root, "openssl", "genpkey", "-algorithm", "RSA",
                    "-pkeyopt", "rsa_keygen_bits:3072", "-out", str(key))
            command(root, "openssl", "pkey", "-in", str(key), "-pubout",
                    "-out", str(keys / "auditor.pem"))
            command(repo, "git", "add", ".")
            command(repo, "git", "commit", "-qm", "fixture public trust anchor")
            base = command(repo, "git", "rev-parse", "HEAD").decode().strip()
            command(repo, "git", "update-ref", "refs/remotes/origin/main", base)
            (root / "receipt").write_bytes(raw)
            signature = command(root, "openssl", "dgst", "-sha256", "-sign",
                                str(key), str(root / "receipt"))
            envelope = {"schema": "sage-private-evidence-signature-v1",
                        "sha256": storage.sha256(raw), "signer_role": "auditor",
                        "signature_algorithm": "pkcs1v15", "hash_algorithm": "sha2-256",
                        "key_version": 1, "signature_b64": base64.b64encode(signature).decode()}
            with patch.object(module, "ROOT", repo):
                module.verify_signature(raw, envelope, base)
                changed = module.canonical_bytes({**receipt, "decision": "accepted"})
                with self.assertRaises(subprocess.CalledProcessError):
                    module.verify_signature(changed, {
                        **envelope, "sha256": storage.sha256(changed)}, base)
        with self.assertRaises(ValueError):
            module.attestation(custody, b"", "accepted")

    def test_private_locations(self) -> None:
        """Reject private outputs in repository trees."""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / ".git").mkdir()
            with self.assertRaises(PermissionError):
                storage.outside_git(root / "output.json", root)


if __name__ == "__main__":
    unittest.main()

"""Private receipt authority separation and exact-byte signing regressions."""

import base64
import hashlib
import tempfile
import unittest
from pathlib import Path
from typing import Any

from sage_signing.private_receipt import (
    AUDIT_SCHEMA, CUSTODY_SCHEMA, canonical_bytes,
)
from sage_signing.receipt_policy import check_receipt
from sage_signing.server import SigningGateway
from sage_signing.store import IntentStore
from test_signing import FakeIdentity, FakeSigner, call_app
from sage_signing.config import Settings
import io
import json

DEST = "a" * 64
PACKAGE = "b" * 64
EVIDENCE = "SAGE-K3-OBS-20261211-001"


def fixture() -> dict[str, Any]:
    """Return a synthetic private evidence audit receipt."""
    return {
        "schema": AUDIT_SCHEMA, "classification": "internal",
        "signer_role": "auditor", "disposition": "executed",
        "decision": "qualified", "findings_sha256": "c" * 64,
        "custody": {"schema": CUSTODY_SCHEMA, "classification": "internal",
                    "evidence_id": EVIDENCE, "package_sha256": PACKAGE,
                    "package_size": 123, "destination_sha256": DEST,
                    "bucket": "sage-internal",
                    "key": f"sage-private/packages/{EVIDENCE}/{PACKAGE}.zip",
                    "version_id": "version-one"},
    }


class PrivateReceiptTests(unittest.TestCase):
    """Verify private receipts cannot expand prior public/PR authority."""

    def test_private_denied_by_default_architect_or_wrong_destination(self) -> None:
        """Reject inactive, incorrect role, and unapproved destination."""
        data = canonical_bytes(fixture())
        for role, destination in (("auditor", None), ("architect", DEST),
                                  ("auditor", "d" * 64)):
            with self.assertRaises(PermissionError):
                check_receipt(data, role, private_destination=destination)
        self.assertEqual(check_receipt(data, "auditor",
                                      private_destination=DEST), fixture())

    def test_reject_mutated_schema_and_authority(self) -> None:
        """Reject changed version, classification, and public release claims."""
        for field, value in (("version_id", "null"), ("package_sha256", "d"*64)):
            receipt = fixture()
            receipt["custody"][field] = value
            with self.assertRaises(ValueError):
                check_receipt(canonical_bytes(receipt), "auditor",
                              private_destination=DEST)
        for field, value in (("classification", "public"), ("disposition", "bypassed"),
                             ("publication_authorized", True)):
            receipt = fixture()
            receipt[field] = value
            with self.assertRaises(ValueError):
                check_receipt(canonical_bytes(receipt), "auditor",
                              private_destination=DEST)
        with self.assertRaises(ValueError):
            check_receipt(canonical_bytes(fixture()) + b" ", "auditor",
                          private_destination=DEST)

    def test_authenticated_readiness_does_not_stage(self) -> None:
        """Observe capability only with the existing role authentication."""
        with tempfile.TemporaryDirectory() as directory:
            signer = FakeSigner()
            gateway = SigningGateway(FakeIdentity(), signer,
                                     IntentStore(Path(directory) / "store.db"),
                                     "pkcs1v15", "auditor", DEST)
            for token, code in (("", "403"), ("good-access-token", "200")):
                status: list[str] = []

                def respond(value: str, headers: list[tuple[str, str]]) -> None:
                    """Capture HTTP status.

                    Args:
                        value: Response status.
                        headers: Response headers.
                    """
                    status.append(value)

                data = b"".join(gateway({
                    "REQUEST_METHOD": "GET", "PATH_INFO": "/v1/capabilities",
                    "HTTP_CF_ACCESS_JWT_ASSERTION": token, "wsgi.input": io.BytesIO(),
                }, respond))
                self.assertTrue(status[0].startswith(code))
                if code == "200":
                    result = json.loads(data)
                    self.assertEqual(result["private_evidence_destination_sha256"], DEST)
                    self.assertFalse(result["publication_authorized"])
            self.assertEqual(signer.calls, [])

    def test_settings_require_auditor_key_and_destination(self) -> None:
        """Prevent a deployment setting from expanding Architect authority."""
        env = {
            "CF_TEAM_DOMAIN": "https://example.cloudflareaccess.com",
            "CF_ACCESS_AUD": "test", "SAGE_SIGNER_EMAIL": "auditor@example.test",
            "SAGE_SIGNER_ROLE": "auditor", "BAO_ADDR": "https://bao.example.test",
            "BAO_K8S_ROLE": "auditor", "BAO_SIGN_KEY": "sage-auditor",
            "BAO_CA_BUNDLE": "/tmp/ca", "BAO_SA_TOKEN_FILE": "/tmp/token",
            "SAGE_SIGN_DB": "/tmp/db", "SAGE_RSA_PADDING": "pkcs1v15",
            "SAGE_PRIVATE_EVIDENCE_ENABLED": "true",
            "SAGE_PRIVATE_EVIDENCE_DESTINATION_SHA256": DEST,
        }
        self.assertEqual(Settings.from_env(env).private_evidence_destination, DEST)
        for field, value in (("SAGE_SIGNER_ROLE", "architect"),
                             ("BAO_SIGN_KEY", "sage-architect"),
                             ("SAGE_PRIVATE_EVIDENCE_DESTINATION_SHA256", "")):
            with self.assertRaises(ValueError):
                Settings.from_env({**env, field: value})

    def test_one_time_signature_and_revoked_activation(self) -> None:
        """Sign only once; deactivation invalidates already staged private intent."""
        with tempfile.TemporaryDirectory() as directory:
            signer = FakeSigner()
            store = IntentStore(Path(directory) / "state.db")
            gateway = SigningGateway(FakeIdentity(), signer, store, "pkcs1v15",
                                     "auditor", DEST)
            data = canonical_bytes(fixture())
            request = {"purpose": "Independent private evidence audit",
                       "receipt_bytes_b64": base64.b64encode(data).decode()}
            status, stage = call_app(gateway, "/v1/intents", request)
            self.assertTrue(status.startswith("201"))
            digest = hashlib.sha256(data).hexdigest()
            approval = {"intent_id": stage["intent_id"], "confirm_sha256": digest}
            self.assertTrue(call_app(gateway, "/v1/approve", approval)[0].startswith("200"))
            self.assertEqual(signer.calls, [data])
            self.assertFalse(call_app(gateway, "/v1/approve", approval)[0].startswith("200"))
            _, stage = call_app(gateway, "/v1/intents", request)
            gateway.private_evidence_destination = None
            approval["intent_id"] = stage["intent_id"]
            self.assertFalse(call_app(gateway, "/v1/approve", approval)[0].startswith("200"))
            self.assertEqual(signer.calls, [data])


if __name__ == "__main__":
    unittest.main()

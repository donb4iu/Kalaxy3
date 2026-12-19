"""Regression tests for read-only accountability evidence recovery."""
from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from typing import Any
from zipfile import ZipFile

from workflow.recovery import (
    digest_value,
    recover_accountability_evidence,
    resolve_audit_reference,
)


def write_archive(path: Path, members: dict[str, bytes]) -> str:
    """Write synthetic fixture members and return the exact outer digest.

    Args:
        path: Temporary fixture path.
        members: Exact fixture member bytes.
    """
    with ZipFile(path, "w") as archive:
        for name, raw in members.items():
            archive.writestr(name, raw)
    return hashlib.sha256(path.read_bytes()).hexdigest()


def as_bytes(value: Any) -> bytes:
    """Serialize a fixture object; value is JSON compatible."""
    return json.dumps(value).encode()


class AccountabilityRecoveryTests(unittest.TestCase):
    """Test exact references, integrity, and bounded read-only reentry."""

    def setUp(self) -> None:
        """Prepare private synthetic archives without network or Git access."""
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        self.audit = root / "audit.zip"
        self.package = root / "package.zip"
        self.receipts = root / "receipts.zip"
        self.raw = b"valid evidence\n"
        sha = hashlib.sha256(self.raw).hexdigest()
        self.evidence = {"artifact": {"sha256": sha, "total_lines": 1,
                                       "excerpt": "1: valid evidence"},
                         "limits": {"assignment": "not demonstrated"}}
        self.invocation = {"objective_id": "fixture", "role": "audit",
                           "context": {"evidence": self.evidence}}
        self.findings = {"findings": [{"id": "Q1", "status": "partial",
                                      "evidence_paths": ["limits/assignment",
                                                         "artifact"]}]}
        self.binding = {"package": write_archive(self.package, {
            "payload/artifact": self.raw}),
            "receipts": write_archive(self.receipts, {"receipt": b"receipt"})}
        self.expected = {"receipt": hashlib.sha256(b"receipt").hexdigest()}
        self.write_audit()

    def write_audit(self) -> None:
        """Rebuild fixture audit and content-binding receipt."""
        receipt = {"invocation_sha256": digest_value(self.invocation),
                   "role_result_sha256": digest_value(self.findings),
                   "objective_id": "fixture", "role": "audit"}
        self.binding["audit"] = write_archive(self.audit, {
            "audit-input.json": as_bytes(self.invocation),
            "audit-findings.json": as_bytes(self.findings),
            "invocation-receipt.json": as_bytes(receipt),
        })

    def recover(self) -> dict[str, Any]:
        """Invoke production recovery against bound fixture data."""
        return recover_accountability_evidence(
            self.audit, self.package, self.receipts,
            expected_sha256=self.binding, historical_receipts=self.expected,
        )

    def test_valid_recovery_is_idempotent(self) -> None:
        """Repeat verification without changing original findings or gates."""
        first = self.recover()
        self.assertEqual(first, self.recover())
        self.assertEqual(first["original_findings"], self.findings)
        self.assertEqual(first["affected_audit_gate"], "not satisfied by recovery")
        self.assertFalse(first["mutation_authority"])
        self.assertFalse(first["inference_replayed"])
        self.assertFalse(first["architect_attention_required"])
        self.assertEqual(first["verified_recovery"]["historical_receipts"]
                         ["receipt"]["status"], "verified")

    def test_invented_reference(self) -> None:
        """Reject a citation even when the response hash itself matches."""
        self.findings["findings"][0]["evidence_paths"] = ["limits/invented"]
        self.write_audit()
        with self.assertRaisesRegex(ValueError, "Unknown or ambiguous"):
            self.recover()

    def test_ambiguous_reference(self) -> None:
        """Reject a collision between literal and child identities."""
        with self.assertRaisesRegex(ValueError, "ambiguous"):
            resolve_audit_reference({"a": {"b": 1}, "a/b": 2}, "a/b")

    def test_receipt_mismatch_and_absence(self) -> None:
        """Retain mismatched and missing receipts without claiming success."""
        self.expected = {"receipt": "0" * 64, "absent": "1" * 64}
        recovered = self.recover()["verified_recovery"]["historical_receipts"]
        self.assertEqual(recovered["receipt"]["status"], "mismatch")
        self.assertEqual(recovered["absent"]["status"], "unresolved")

    def test_archive_mismatch(self) -> None:
        """Reject modified bytes at the outer archive boundary."""
        self.binding["audit"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "archive digest mismatch"):
            self.recover()

    def test_false_excerpt(self) -> None:
        """Reject an excerpt that is not grounded in the original bytes."""
        self.evidence["artifact"]["excerpt"] = "1: invented"
        self.write_audit()
        with self.assertRaisesRegex(ValueError, "Excerpt mismatch"):
            self.recover()

    def test_explicit_truncation(self) -> None:
        """Allow only an explicitly truncated final line prefix."""
        self.evidence["artifact"]["excerpt"] = "1: valid"
        self.evidence["artifact"]["excerpt_truncated"] = True
        self.write_audit()
        self.assertEqual(len(self.recover()["verified_recovery"]["artifacts"]), 1)
        self.evidence["artifact"]["excerpt_truncated"] = False
        self.write_audit()
        with self.assertRaisesRegex(ValueError, "Excerpt mismatch"):
            self.recover()


if __name__ == "__main__":
    unittest.main()

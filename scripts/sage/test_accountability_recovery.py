"""Regression tests for read-only accountability evidence recovery."""
from __future__ import annotations

import hashlib
import json
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from unittest.mock import patch
from zipfile import ZipFile

from workflow import AtomicFileWriter, WorkflowError
from workflows import intent_to_outcome as intent
from workflows import request_execution as execution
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


class AccountabilityFixture(unittest.TestCase):
    """Shared temporary archive fixture for the recovery and dispatch tests."""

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
                   "objective_id": self.invocation["objective_id"],
                   "role": self.invocation["role"]}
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



class AccountabilityRecoveryTests(AccountabilityFixture):
    """Test exact references, integrity, and bounded read-only reentry."""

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


class AccountabilityDispatchTests(AccountabilityFixture):
    """Exercise the live bridge with isolated Git and inference boundaries."""

    def setUp(self) -> None:
        """Prepare real candidate provenance and active approval fixtures."""
        super().setUp()
        self.root = Path(self.temp.name)
        self.repo = Path(__file__).resolve().parents[2]
        self.state = self.root / "state.json"
        self.proposal = self.root / "proposal.zip"
        self.proposal.write_bytes(b"fixture proposal")
        self.contribution = intent._write_fixture_contribution(
            self.root / "candidate.zip"
        )
        self.source = self.contribution.source_files[0]
        self.request = "Correct the approved validator."
        self.head = "a" * 40
        self.bundle = SimpleNamespace(
            package_path=self.proposal,
            manifest={"repository": {"head": self.head, "branch": "feature"},
                      "evidence_references": [
                          "engineering-contribution-sha256:"
                          + self.contribution.package_sha256,
                          "engineering-contribution-package:"
                          + str(self.contribution.package_path),
                      ]},
            source_files=self.contribution.source_files,
            declared_paths=self.contribution.paths,
        )
        self.context = self._context()
        self.approval = self.root / "approval.json"
        self._write_approval()
        self._write_state()

    def _context(self) -> Any:
        """Isolate owner state while using real decision/provenance code."""
        state_dir = self.root / "sage-request-execution" / "fixture"
        state_dir.mkdir(parents=True)
        return SimpleNamespace(
            repo=self.repo, request=self.request, bundle=self.bundle,
            state_dir=state_dir, writer=AtomicFileWriter((state_dir,)),
            remote_main_head=self.head,
        )

    def _write_approval(self, objective_id: str = "fixture") -> None:
        """Write an exact approval fixture for the specified objective."""
        decision = {
            "schema_version": "1.0",
            "record_type": "sage-objective-path-decision",
            "active_objective_id": objective_id,
            "request_sha256": hashlib.sha256(self.request.encode()).hexdigest(),
            "proposal_sha256": hashlib.sha256(
                self.proposal.read_bytes()
            ).hexdigest(),
            "classification": "direct-objective-value",
            "architect_disposition": {
                "status": "approved", "authority": "architect",
                "basis": "operator-supplied-to-governed-execution",
                "rationale": "Fixture approval",
            },
        }
        for field in ("who", "what", "why", "when", "where", "how",
                      "deferral_consequence", "next_value_milestone"):
            decision[field] = "Fixture " + field
        self.approval.write_bytes(as_bytes(decision))

    def _write_state(self, status: str = "objective-path-decision-required") -> None:
        """Retain the active intent boundary or supplied negative status."""
        self.state.write_bytes(as_bytes({
            "record_type": "sage-intent-to-outcome-state",
            "objective_id": "fixture",
            "request": self.request,
            "request_sha256": hashlib.sha256(self.request.encode()).hexdigest(),
            "status": status,
            "planning_proposal": str(self.proposal),
            "contribution": str(self.contribution.package_path),
            "current_iteration": 1,
            "iterations": [{"iteration": 1, "status": "objective-path-decision",
                            "next_boundary": "objective-path-decision"}],
        }))

    def _source_audit(self) -> None:
        """Build a bound source contradiction plus an unresolved evidence gap."""
        path = self.source.path
        lines = self.source.payload.decode().splitlines()
        self.evidence[path] = {
            "sha256": self.source.sha256, "total_lines": len(lines),
            "excerpt": "\n".join(
                f"{i}: {line}" for i, line in enumerate(lines, 1)
            ),
        }
        self.invocation["role"] = "fresh-accountability-review-unsigned"
        self.invocation["context"].update({
            "source": self.head,
            "accountability_dispatch": {
                "owner": "sage.request-execution",
                "proposal_sha256": hashlib.sha256(
                    self.proposal.read_bytes()
                ).hexdigest(),
                "contribution_sha256": self.contribution.package_sha256,
            },
        })
        self.findings["findings"].append({
            "id": "Q2", "status": "contradicted",
            "repair_kind": "source-correction", "evidence_paths": [path],
            "rationale": "The validator returns old instead of corrected.",
            "remaining_obligation": "Correct the validator inside approved scope.",
        })
        self.binding["package"] = write_archive(self.package, {
            "payload/artifact": self.raw,
            "payload/" + path: self.source.payload,
        })
        self.write_audit()

    def _role_loop(self, *args: Any, **kwargs: Any) -> Any:
        """Run the real role loop with fixture inference and validation seam."""
        kwargs["implementation_invoker"] = self._responsible
        kwargs["reviewer_invoker"] = self._reviewer
        return self.real_role_loop(*args, **kwargs)

    def _responsible(self, **kwargs: Any) -> Any:
        """Return a bounded source edit from the fixture Responsible role."""
        self.calls.append(kwargs["envelope"]["role"])
        return ({
            "status": "corrected", "summary": "Correct validator",
            "changes": [{"path": self.source.path, "replacements": [
                {"old": "return 'old'", "new": "return 'corrected'"}
            ]}],
            "requested_context": [], "validation_recommendations": [],
            "material_decision_reason": None,
        }, {"architect_chat_history_included": False})

    def _reviewer(self, **kwargs: Any) -> Any:
        """Review the fixture correction as a separate role invocation."""
        self.calls.append(kwargs["envelope"]["role"])
        return ({
            "disposition": "pass", "summary": "Scoped repair",
            "findings": [], "required_changes": [],
            "material_decision_reason": None,
        }, {"architect_chat_history_included": False})

    def _recover_dispatch(self) -> Any:
        """Drive the public recovery path with the exact fixture archives."""
        return intent.recover_accountability(
            self.audit, self.package, self.receipts,
            {"archives_sha256": self.binding,
             "historical_receipts": self.expected},
            repo=self.repo, state_path=self.state,
        )

    def test_evidence_gap_never_dispatches(self) -> None:
        """Avoid replay or authority inference for historical-only evidence."""
        with patch.object(intent, "build_context") as build:
            result = self._recover_dispatch()
        self.assertEqual(result["accountability_dispatch"]["status"],
                         "evidence-obligations-only")
        build.assert_not_called()

    def test_unbound_active_candidate_rejected(self) -> None:
        """Reject mismatched content even with syntactically valid findings."""
        self._source_audit()
        self.invocation["context"]["accountability_dispatch"][
            "proposal_sha256"
        ] = "0" * 64
        self.write_audit()
        with patch.object(intent, "load_proposal", return_value=self.bundle):
            with self.assertRaisesRegex(WorkflowError, "binding mismatch"):
                self._recover_dispatch()

    def test_completed_state_rejected(self) -> None:
        """Never re-open promoted engineering because a finding exists."""
        self._source_audit()
        self._write_state("promotion-complete")
        with self.assertRaisesRegex(WorkflowError, "pre-mutation"):
            self._recover_dispatch()

    def test_active_citation_has_to_match_candidate(self) -> None:
        """Reject a source claim based solely on unrelated evidence."""
        self._source_audit()
        self.findings["findings"][-1]["evidence_paths"] = ["artifact"]
        self.write_audit()
        with patch.object(intent, "load_proposal", return_value=self.bundle):
            with self.assertRaisesRegex(WorkflowError, "exact candidate"):
                self._recover_dispatch()

    def test_wrong_objective_approval_rejected(self) -> None:
        """An approval for another objective never admits role correction."""
        self._source_audit()
        self._write_approval("different-objective")
        with patch.dict(os.environ, {
            "SAGE_OBJECTIVE_PATH_DECISION": str(self.approval)
        }), patch.object(intent, "load_proposal", return_value=self.bundle), \
                patch.object(intent, "build_context", return_value=self.context):
            with self.assertRaisesRegex(WorkflowError, "approval mismatch"):
                self._recover_dispatch()

    def test_owner_nonconvergence_does_not_dispatch(self) -> None:
        """Do not confuse stalled local work with Architect escalation."""
        claim = self.root / "claim"
        claim.mkdir()
        admission = {
            "claim": str(claim),
            "decision": {
                "disposition": "repair", "next_boundary": "implementation-local",
                "architect_attention_required": False,
                "metrics": {"non_convergence_detected": True},
            },
        }
        with patch.object(intent, "promote_implementation_local_recovery") as role:
            result = intent._continue_accountability_dispatch(
                self.repo, self.state, admission, {}
            )
        role.assert_not_called()
        self.assertEqual(result["status"], "owner-boundary-required")
        self.assertFalse(result["decision"]["architect_attention_required"])
        self.assertTrue((claim / "dispatch-result.json").is_file())

    def test_unresolved_claim_suppresses_duplicate(self) -> None:
        """A missing result is not proof that inference never occurred."""
        claim = self.root / "claim"
        claim.mkdir()
        result = execution._existing_accountability_dispatch(claim)
        self.assertEqual(result["status"], "existing-dispatch-unresolved")

    def test_active_dispatch_and_duplicate_suppression(self) -> None:
        """Real owner and role-loop integration; mock external boundaries."""
        self._source_audit()
        self.calls: list[str] = []
        self.real_role_loop = intent.promote_implementation_local_recovery
        role_dir = self.root / "roles"
        role_dir.mkdir()
        policy = execution._recovery_policy(self.context)
        policy["state_root"] = str(self.root)
        with patch.dict(os.environ, {
            "SAGE_OBJECTIVE_PATH_DECISION": str(self.approval)
        }), patch.object(intent, "load_proposal", return_value=self.bundle), \
                patch.object(intent, "build_context", return_value=self.context), \
                patch.object(execution, "git_action"), \
                patch.object(execution, "_recovery_policy", return_value=policy), \
                patch.object(intent, "new_state_dir", return_value=role_dir), \
                patch.object(intent, "promote_implementation_local_recovery",
                             side_effect=self._role_loop), \
                patch.object(intent, "consume_recovery_decision",
                             return_value={"status": "consumed"}) as consume, \
                patch.object(intent, "begin_candidate_iteration",
                             return_value={"status": "continued"}) as start:
            first = self._recover_dispatch()
            again = self._recover_dispatch()
        self.assertEqual(first["accountability_dispatch"]["status"], "continued")
        self.assertEqual(again["accountability_dispatch"]["status"],
                         "already-dispatched")
        self.assertEqual(self.calls, [intent.RESPONSIBLE_ROLE, intent.REVIEWER_ROLE])
        consume.assert_called_once()
        start.assert_called_once()
        corrected = intent.load_engineering_contribution(Path(
            first["accountability_dispatch"]["corrected_contribution"]
        ))
        self.assertIn(b"return 'corrected'", corrected.source_files[0].payload)
        self.assertEqual(corrected.source_files[1], self.contribution.source_files[1])
        self.assertEqual(first["affected_audit_gate"], "not satisfied by recovery")
        self.assertEqual(first["independent_audit"], "not established")



if __name__ == "__main__":
    unittest.main()

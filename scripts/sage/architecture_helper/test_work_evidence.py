"""Negative tests for evidence association, not promotion or execution."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from llm_role_invocation import sha256_json
from work_evidence import (
    associate, check_rows, render_association, review_receipt, review_rows,
)


class WorkEvidenceTest(unittest.TestCase):
    """Exercise missing, unrelated, and tampered evidence safely."""

    def test_review_scope(self) -> None:
        """A prior receipt must not imply review of a changed candidate."""
        envelope = {"record_type": "sage-llm-role-invocation",
                    "role": "reviewer", "request": {"candidate_sha": "a" * 40}}
        result = {"findings": {"material_blockers": [{}]}}
        receipt = {"invocation_sha256": sha256_json(envelope),
                   "role_result_sha256": sha256_json(result)}
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            for name, value in (
                ("tls-review-input.json", envelope), ("tls-review.json", result),
                ("tls-review-receipt.json", receipt),
            ):
                (path / name).write_text(json.dumps(value), encoding="utf-8")
            row = review_receipt(path, "b" * 40)
            self.assertEqual(row["observation"], "hash_matched_receipt")
            self.assertEqual(row["candidate_binding"],
                             "exact_head_not_established")
            self.assertEqual(row["independent_qualification"], "not_established")
            (path / "tls-review.json").write_text("{}", encoding="utf-8")
            self.assertEqual(review_receipt(path, "a" * 40)["observation"],
                             "unavailable")
            (path / "tls-review.json").write_text('{"altered": true}',
                                                  encoding="utf-8")
            self.assertEqual(review_receipt(path, "a" * 40)["observation"],
                             "integrity_not_established")

    def test_native_reviews_and_checks(self) -> None:
        """Other-commit reviews/checks and skipped checks stay distinguishable."""
        revision = "a" * 40
        reviews = review_rows([{"id": 1, "user": {"login": "actor"},
                                "state": "APPROVED", "commit_id": "b" * 40,
                                "submitted_at": "2026-12-28T00:00:00Z"}],
                              revision)
        self.assertFalse(reviews["items"][0]["exact_head"])
        self.assertEqual(reviews["items"][0]["authority"], "not_verified")
        checks = check_rows({"total_count": 2, "check_runs": [
            {"id": 1, "head_sha": revision, "conclusion": "skipped"},
            {"id": 2, "head_sha": "b" * 40, "conclusion": "success"},
        ]}, revision)
        self.assertEqual(checks["observation"], "partial")
        self.assertEqual(checks["items"][0]["conclusion"], "skipped")

    def test_missing_association(self) -> None:
        """Missing observations do not block work or imply acceptance."""
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            with patch("work_evidence.get_json", return_value=None):
                data = associate(96, None, path, path / "missing.json")
            self.assertEqual(data["acceptance"], "not_implied")
            self.assertEqual(data["publication_authority"], "none")
            self.assertEqual(data["referee"], "not_established")
            self.assertEqual(render_association({}), "")
            page = render_association({"work_evidence": data})
            self.assertIn("PR #96", page)
            self.assertIn("not established", page)
            self.assertIn("not its implementation PR", page)


if __name__ == "__main__":
    unittest.main()

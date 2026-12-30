"""Qualify the actual readback contract with synthetic Project responses."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from typing import Any
from unittest.mock import Mock, patch

import sage_workbench_project_readback as readback
from workflow.projects_inspect import ProjectsInspectionError


def fixture_item(number: int) -> dict[str, Any]:
    """Build an adapter result with deliberately non-publishable extra fields.

    Args:
        number: Exact linked issue used by the synthetic test.
    """
    return {
        "repository": readback.REPOSITORY,
        "issue_number": number,
        "project_owner": readback.OWNER,
        "project_number": readback.PROJECT,
        "project_url": readback.PROJECT_URL,
        "project_listing_complete": True,
        "project_id": "PVT15",
        "item_id": f"PVTI{number}",
        "issue_id": f"I{number}",
        "issue_state": "CLOSED" if number == 44 else "OPEN",
        "issue_updated_at": "2026-11-07T05:18:02Z",
        "status": "In Progress" if number == 44 else "Todo",
        "status_updated_at": "2026-11-07T06:00:00Z",
        "body": "Private synthetic work contract",
        "assignees": ["private-fixture-user"],
        "arbitrary_field": "Never include this value",
    }


class WorkbenchReadbackTests(unittest.TestCase):
    """Exercise bounded output, trusted execution, and fail-closed behavior."""

    def setUp(self) -> None:
        """Provide a synthetic environment without a usable credential."""
        self.env = {
            "GITHUB_ACTIONS": "true",
            "GITHUB_EVENT_NAME": "workflow_dispatch",
            "GITHUB_REF": "refs/heads/main",
            "GITHUB_REPOSITORY": readback.REPOSITORY,
            "GITHUB_WORKFLOW": readback.WORKFLOW,
            "GITHUB_SHA": "a" * 40,
            "GITHUB_RUN_ID": "12345",
            "GITHUB_RUN_ATTEMPT": "1",
            "SAGE_PROJECTS_CREDENTIAL": "synthetic-fixture-token",
        }

    def valid_response(self, *args: Any) -> dict[str, Any]:
        """Return a matching result for the actual adapter call.

        Args:
            args: Arguments passed to the fixed public adapter.
        """
        return fixture_item(args[-1])

    @patch("sage_workbench_project_readback.inspect_issue_work_item")
    def test_scope_and_provenance(self, inspect: Mock) -> None:
        """Read exactly the four Issues using existing authority."""
        inspect.side_effect = self.valid_response
        receipt = readback.create_receipt(self.env)
        self.assertEqual(receipt["coverage"], {
            "requested": 4, "observed": 4, "state": "complete",
        })
        self.assertEqual([r["issue_number"] for r in receipt["rows"]],
                         list(readback.ISSUES))
        self.assertEqual([c.args for c in inspect.call_args_list], [
            (self.env["SAGE_PROJECTS_CREDENTIAL"], readback.OWNER,
             15, readback.REPOSITORY, n) for n in readback.ISSUES
        ])
        self.assertEqual(receipt["rows"][1]["issue_state"], "CLOSED")
        self.assertEqual(receipt["rows"][1]["project_status"], "In Progress")
        self.assertEqual(receipt["priority"], "not_retrieved")
        self.assertEqual(receipt["architect_decision"], "not_established")
        self.assertEqual(receipt["architect_acceptance"], "not_implied")
        self.assertEqual(receipt["publication_authority"], "none")

    @patch("sage_workbench_project_readback.inspect_issue_work_item")
    def test_scheduled_main(self, inspect: Mock) -> None:
        """Schedule retains the same protected main-only contract."""
        inspect.side_effect = self.valid_response
        env = {**self.env, 'GITHUB_EVENT_NAME': 'schedule'}
        self.assertEqual(readback.create_receipt(env)['coverage']['observed'], 4)
        inspect.reset_mock()
        with self.assertRaises(readback.ReadbackError):
            readback.create_receipt({**env, 'GITHUB_REF': 'refs/heads/untrusted'})
        inspect.assert_not_called()

    @patch("sage_workbench_project_readback.inspect_issue_work_item")
    def test_minimal_payload(self, inspect: Mock) -> None:
        """Exclude credentials, bodies, arbitrary metadata and assignees."""
        inspect.side_effect = self.valid_response
        serialized = json.dumps(readback.create_receipt(self.env))
        for value in ("synthetic-fixture-token", "Private synthetic",
                      "private-fixture-user", "Never include"):
            self.assertNotIn(value, serialized)

    @patch("sage_workbench_project_readback.inspect_issue_work_item")
    def test_untrusted_invocations_do_not_read(self, inspect: Mock) -> None:
        """Deny feature branches, PR events, missing identity or credential."""
        failures = {
            "GITHUB_REF": "refs/heads/feature/unreviewed",
            "GITHUB_EVENT_NAME": "pull_request",
            "GITHUB_REPOSITORY": "another/repo",
            "GITHUB_WORKFLOW": "Different workflow",
            "GITHUB_RUN_ATTEMPT": "",
            "GITHUB_SHA": "",
            "SAGE_PROJECTS_CREDENTIAL": "",
        }
        for key, value in failures.items():
            with self.subTest(key=key):
                with self.assertRaises(readback.ReadbackError):
                    readback.create_receipt({**self.env, key: value})
        inspect.assert_not_called()

    @patch("sage_workbench_project_readback.inspect_issue_work_item")
    def test_partial_is_not_completion(self, inspect: Mock) -> None:
        """Preserve unavailable rows without inferring status or emitting errors."""
        inspect.side_effect = [
            fixture_item(43), ProjectsInspectionError("synthetic-fixture-token"),
            fixture_item(45), fixture_item(46),
        ]
        result = readback.create_receipt(self.env)
        self.assertEqual(result["coverage"]["state"], "partial")
        self.assertEqual(result["coverage"]["observed"], 3)
        self.assertEqual(result["rows"][1]["observation"], "unavailable")
        self.assertNotIn("project_status", result["rows"][1])
        self.assertNotIn("synthetic-fixture-token", json.dumps(result))

    @patch("sage_workbench_project_readback.inspect_issue_work_item")
    def test_invalid_fields_are_unavailable(self, inspect: Mock) -> None:
        """Reject mismatched identity, timestamp, coverage, or unbounded text."""
        for overrides in (
            {"repository": "another/repo"}, {"issue_number": 44},
            {"project_url": "https://not-github.invalid"},
            {"project_listing_complete": False},
            {"status_updated_at": "someday"},
            {"status_updated_at": "2026-11-07T06:00:00"},
            {"item_id": None}, {"status": "x" * 121},
            {"status": "Done\nInjected"}, {"issue_state": None},
        ):
            with self.subTest(overrides=overrides):
                inspect.return_value = {**fixture_item(43), **overrides}
                result = readback.read_one("fixture", 43)
                self.assertEqual(result["observation"], "unavailable")
                self.assertNotIn("project_status", result)

    @patch("sage_workbench_project_readback.inspect_issue_work_item")
    def test_inconsistent_project_identity(self, inspect: Mock) -> None:
        """Reject observations spanning conflicting Project identities."""
        inspect.side_effect = [
            fixture_item(43), {**fixture_item(44), "project_id": "different"},
            fixture_item(45), fixture_item(46),
        ]
        result = readback.create_receipt(self.env)
        self.assertEqual(result["coverage"]["observed"], 0)
        self.assertEqual(result["coverage"]["state"], "unavailable")

    @patch("sage_workbench_project_readback.inspect_issue_work_item")
    def test_outside_allowlist(self, inspect: Mock) -> None:
        """Reject a caller attempting an additional issue lookup."""
        with self.assertRaises(readback.ReadbackError):
            readback.read_one("fixture", 47)
        inspect.assert_not_called()

    @patch("sage_workbench_project_readback.inspect_issue_work_item")
    def test_actual_cli_outputs(self, inspect: Mock) -> None:
        """Exercise the actual output path and nonzero partial result."""
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "readback.json"
            with patch.dict("os.environ", self.env, clear=True):
                with patch("sys.argv", ["readback", "--output", str(path)]):
                    inspect.side_effect = self.valid_response
                    self.assertEqual(readback.main(), 0)
                    self.assertEqual(json.loads(path.read_text())
                                     ["coverage"]["observed"], 4)
                    inspect.side_effect = ProjectsInspectionError("denied")
                    self.assertEqual(readback.main(), 2)
                    self.assertEqual(json.loads(path.read_text())
                                     ["coverage"]["observed"], 0)

    @patch("workflow.projects_inspect._post_graphql")
    def test_existing_adapter_runtime(self, graphql: Mock) -> None:
        """Exercise actual existing adapter with a complete bounded Project."""
        items = []
        for number in readback.ISSUES:
            items.append({
                "id": f"PVTI{number}", "type": "ISSUE",
                "fieldValueByName": {
                    "name": "Todo", "updatedAt": "2026-11-07T06:00:00Z",
                },
                "content": {
                    "id": f"I{number}", "number": number,
                    "url": f"https://github.com/{readback.REPOSITORY}/issues/{number}",
                    "repository": {"nameWithOwner": readback.REPOSITORY},
                    "body": "Private fixture", "state": "OPEN",
                    "title": "Fixture", "updatedAt": "2026-11-07T05:00:00Z",
                    "assignees": {"nodes": [], "pageInfo": {"hasNextPage": False}},
                },
            })
        graphql.return_value = {"user": {"login": readback.OWNER, "projectV2": {
            "id": "P15", "number": 15, "url": readback.PROJECT_URL,
            "fields": {"nodes": [], "pageInfo": {"hasNextPage": False}},
            "items": {"nodes": items, "pageInfo": {"hasNextPage": False}},
        }}}
        result = readback.create_receipt(self.env)
        self.assertEqual(result["coverage"]["observed"], 4)
        self.assertEqual(graphql.call_count, 4)
        self.assertNotIn("Private fixture", json.dumps(result))
        graphql.return_value["user"]["projectV2"]["items"]["pageInfo"][
            "hasNextPage"] = True
        result = readback.create_receipt(self.env)
        self.assertEqual(result["coverage"]["observed"], 0)


if __name__ == "__main__":
    unittest.main()

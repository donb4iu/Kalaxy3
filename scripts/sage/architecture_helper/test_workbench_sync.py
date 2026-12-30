"""Exercise automatic association and protected receipt boundaries."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from workbench_sync import (
    ISSUES, REPO, ROOT, linked_candidates, observe_links,
    private_project, render_sync,
)


class WorkbenchSyncTest(unittest.TestCase):
    """Test absence, stale heads and private evidence separation."""

    def test_bounded_links(self) -> None:
        """Do not invent associations from other repositories."""
        raw = {"pageInfo": {"hasNextPage": True}, "nodes": [{
            "number": 96, "headRefOid": "a" * 40,
            "closingIssuesReferences": {
                "pageInfo": {"hasNextPage": False}, "nodes": [
                    {"number": 45, "repository": {"nameWithOwner": REPO}},
                    {"number": 46, "repository": {"nameWithOwner": "other/repo"}},
                    {"number": 48, "repository": {"nameWithOwner": REPO}},
                ]}}]}
        result = linked_candidates(raw)
        self.assertEqual(result["observation"], "partial")
        self.assertEqual(result["items"][0]["issues"], [45])
        with patch("workbench_sync.graphql_links", return_value=raw):
            with patch("workbench_sync.native_pr",
                       return_value={"head_sha": "b" * 40}):
                item = observe_links("fixture")["items"][0]
        self.assertEqual(item["candidate_observation"],
                         "head_changed_or_unavailable")
        self.assertNotIn("candidate", item)

    def test_private_receipt(self) -> None:
        """Require exact run/source identity and retain only bounded fields."""
        run = {"observation": "run_metadata_observed", "run_id": 123,
               "run_attempt": 2, "status": "completed", "source_sha": "a" * 40,
               "run_url": f"{ROOT}/actions/runs/123"}
        receipt = {"record_type": "sage-workbench-project-readback-candidate",
                   "repository": REPO, "project_number": 15,
                   "publication_authority": "none", "run_id": "123",
                   "run_attempt": "2", "source_sha": "a" * 40,
                   "rows": [{"issue_number": i, "observation": "observed",
                             "issue_url": f"{ROOT}/issues/{i}",
                             "project_status": "Todo", "private": "DO NOT COPY"}
                            for i in ISSUES]}
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "project.json"
            path.write_text(json.dumps(receipt))
            result = private_project(path, run)
            self.assertEqual(result["rows"][0]["project_status"], "Todo")
            self.assertNotIn("DO NOT COPY", json.dumps(result))
            receipt["source_sha"] = "b" * 40
            path.write_text(json.dumps(receipt))
            self.assertEqual(private_project(path, run)["rows"], [])

    def test_public_no_private_data(self) -> None:
        """Public observation never manufactures status or acceptance."""
        data = {"workbench_sync": {
            "observed_at": "2026-12-29T00:00:00Z",
            "linked_prs": linked_candidates(None),
            "project_run": {"observation": "unavailable"},
        }}
        page = render_sync(data)
        self.assertIn("Protected Project fields not copied", page)
        self.assertIn("not an approval gate", page)
        self.assertEqual(render_sync({}), "")


if __name__ == "__main__":
    unittest.main()

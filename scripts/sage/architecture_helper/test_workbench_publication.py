"""Fixture qualification for the native publication handoff."""
import json
import tempfile
import unittest
from pathlib import Path

from workbench_publication import FILES, REPO, WORKFLOW, prepare, source_run


class PublicationTests(unittest.TestCase):
    """Check provenance and protected-data boundaries."""

    def setUp(self) -> None:
        """Create exact synthetic GitHub event and candidate fixtures."""
        self.event = {"repository": {"full_name": REPO}, "workflow_run": {
            "name": WORKFLOW, "id": 123, "run_attempt": 1,
            "head_sha": "a" * 40, "head_branch": "main",
            "head_repository": {"full_name": REPO},
            "conclusion": "success", "status": "completed"}}
        self.invocation = {
            "GITHUB_EVENT_NAME": "workflow_run", "GITHUB_REPOSITORY": REPO,
            "GITHUB_REF": "refs/heads/main", "GITHUB_SHA": "b" * 40,
            "GITHUB_RUN_ID": "456", "GITHUB_RUN_ATTEMPT": "1"}
        self.data = {"record_type": "architect-shared-git-observation",
                     "schema_version": "1.0", "repository": REPO,
                     "workbench_sync": {"linked_prs": {}}}
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        (self.root / FILES[0]).write_text("<html>fixture</html>")
        self.write_data()

    def write_data(self) -> None:
        """Write the current fixture observation."""
        (self.root / FILES[1]).write_text(json.dumps(self.data))

    def test_exact_handoff(self) -> None:
        """Record actual source identity and both content hashes."""
        result = prepare(self.root, self.event, self.invocation)
        self.assertEqual(result["source"]["run_id"], 123)
        self.assertEqual(set(result["files_sha256"]), set(FILES))
        self.assertEqual(result["cluster_deployment"], "not_performed")

    def test_nonmain_run(self) -> None:
        """Reject non-main source."""
        self.event["workflow_run"]["head_branch"] = "feature"
        with self.assertRaises(ValueError):
            source_run(self.event)

    def test_fork(self) -> None:
        """Reject another repository."""
        self.event["workflow_run"]["head_repository"]["full_name"] = "fork/repo"
        with self.assertRaises(ValueError):
            source_run(self.event)

    def test_failed_run(self) -> None:
        """Reject an unsuccessful source run."""
        self.event["workflow_run"]["conclusion"] = "failure"
        with self.assertRaises(ValueError):
            source_run(self.event)

    def test_protected_data(self) -> None:
        """Reject protected readback inside public handoff."""
        self.data["workbench_sync"]["private_project"] = {"rows": []}
        self.write_data()
        with self.assertRaises(ValueError):
            prepare(self.root, self.event, self.invocation)

    def test_extra_file(self) -> None:
        """Reject unanticipated payloads."""
        (self.root / "unexpected").touch()
        with self.assertRaises(ValueError):
            prepare(self.root, self.event, self.invocation)

    def test_dispatch_identity(self) -> None:
        """Refuse arbitrary invocation outside native workflow_run."""
        self.invocation["GITHUB_EVENT_NAME"] = "workflow_dispatch"
        with self.assertRaises(ValueError):
            prepare(self.root, self.event, self.invocation)


if __name__ == "__main__":
    unittest.main()

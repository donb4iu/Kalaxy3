"""Regression coverage for the governed evidence disclosure boundary."""

from __future__ import annotations

import importlib.util
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any
from unittest.mock import patch

from workflow.evidence_disclosure import (
    observe_publication_destination,
    require_publication_compatibility,
    require_routine_evidence_scope,
)
from workflow.github_inspect import GitHubInspector
from workflow.model import WorkflowError
from workflow import CommandRunner, GitRepository, JsonlEventLogger

ROOT = Path(__file__).resolve().parent
PUBLIC = {
    "repository": "donb4iu/Kalaxy3",
    "repository_id": 17,
    "visibility": "public",
}
RESPONSE = {
    "full_name": PUBLIC["repository"],
    "id": PUBLIC["repository_id"],
    "visibility": "public",
    "private": False,
}
REMOTE = "git@github.com:donb4iu/Kalaxy3.git"
V5_SHA256 = "5a52ddcb3250b6aa3c67fa77f2d06becce2f8b088767d73583eaa6fb25b51362"


def load_script(filename: str, name: str) -> Any:
    """Load a repository CLI for direct runtime-path tests.

    Args:
        filename: Script relative to the SAGE source directory.
        name: Isolated module identity for mocks.
    """
    spec = importlib.util.spec_from_file_location(name, ROOT / filename)
    if spec is None or spec.loader is None:
        raise RuntimeError("Cannot load repository script")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


class DisclosureTests(unittest.TestCase):
    """Exercise deterministic policy and the existing inspection adapter."""

    def test_provider_identity_and_visibility(self) -> None:
        """Require consistent exact provider identity and visibility."""
        inspector = GitHubInspector("donb4iu", "Kalaxy3")
        with patch.object(inspector, "_request_json", return_value=RESPONSE) as call:
            self.assertEqual(inspector.repository_visibility(), PUBLIC)
            call.assert_called_once_with("/repos/donb4iu/Kalaxy3")
        for change in (
            {"full_name": "other/Kalaxy3"},
            {"visibility": "private"},
            {"id": True},
            {"private": None},
        ):
            with patch.object(
                inspector, "_request_json", return_value={**RESPONSE, **change}
            ), self.assertRaises(WorkflowError):
                inspector.repository_visibility()

    def test_push_url_cannot_override_verified_fetch(self) -> None:
        """Reject mismatched, rewritten, unknown or multiple push targets."""
        with patch.object(
            GitHubInspector, "repository_visibility", return_value=dict(PUBLIC)
        ) as read:
            observed = observe_publication_destination([REMOTE], [REMOTE])
            self.assertEqual(observed["visibility"], "public")
            for destinations in (
                [],
                [REMOTE, REMOTE],
                ["git@github.com:other/Kalaxy3.git"],
                ["https://github.com/donb4iu/Kalaxy3.git/extra"],
            ):
                with self.assertRaises(WorkflowError):
                    observe_publication_destination([REMOTE], destinations)
            read.assert_called_once()

    def test_classifications(self) -> None:
        """Only explicit public data and a verified public target qualify."""
        require_publication_compatibility("public", PUBLIC)
        for classification in ("internal", "restricted", "", "unknown"):
            with self.assertRaisesRegex(WorkflowError, "not public"):
                require_publication_compatibility(classification, PUBLIC)
        for visibility in ("private", "internal", "unknown"):
            with self.assertRaises(WorkflowError):
                require_publication_compatibility(
                    "public", {**PUBLIC, "visibility": visibility}
                )

    def test_planning_observation(self) -> None:
        """A planning observation cannot grant public release authority."""
        module = load_script(
            "sage-evidence-orchestrator.py", "disclosure_orchestrator"
        )
        with patch.object(module, "run_git", return_value=REMOTE), patch.object(
            module, "observe_publication_destination", return_value=dict(PUBLIC)
        ):
            observed = module.planned_publication_destination()
        self.assertEqual(observed["visibility"], "public")
        self.assertFalse(observed["publication_authorized"])
        with patch.object(
            module, "run_git", side_effect=RuntimeError("missing remote")
        ):
            self.assertEqual(
                module.planned_publication_destination()["visibility"], "unknown"
            )

    def test_digest_bound_release(self) -> None:
        """A public label alone must not authorize Git mutation."""
        module = load_script("sage-publish.py", "disclosure_publisher")
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            record = root / "candidate.md"
            record.write_text("---\nclassification: public\n---\n")
            with patch.object(
                module, "publication_destination", return_value=dict(PUBLIC)
            ):
                for approval in (None, "b" * 64):
                    with self.assertRaisesRegex(module.SageError, "exact package"):
                        module.release_receipt(
                            record, root, "origin", "a" * 64, approval,
                            require_approval=True,
                        )
                receipt = module.release_receipt(
                    record, root, "origin", "a" * 64, "a" * 64,
                    require_approval=True,
                )
            self.assertEqual(receipt["package_sha256"], "a" * 64)

    @unittest.skipUnless(os.environ.get("SAGE_PR77_V5_PACKAGE"), "private V5 not supplied")
    def test_actual_pr77_v5_refuses_before_mutation(self) -> None:
        """Use the retained real package; no private fixture is committed."""
        module = load_script("sage-publish.py", "disclosure_pr77_publisher")
        package = Path(os.environ["SAGE_PR77_V5_PACKAGE"])
        self.assertEqual(module.sha256_file(package), V5_SHA256)
        manifest, _ = module.package_check(package, structural_only=True)
        self.assertEqual(manifest["evidence_id"], "SAGE-K3-OBS-20261211-001")
        with tempfile.TemporaryDirectory() as directory, patch.object(
            module, "ensure_repo_contract"
        ), patch.object(
            module, "publication_destination", return_value=dict(PUBLIC)
        ), patch.object(
            module, "ensure_clean_index"
        ) as index, patch.object(
            module, "copy_payload"
        ) as write, patch.object(
            module, "git"
        ) as git:
            repo = Path(directory)
            with self.assertRaisesRegex(module.SageError, "not public"):
                module.package_check(package, repo)
            with self.assertRaisesRegex(module.SageError, "not public"):
                module.publish(
                    package, repo, push=True, remote="origin",
                    approve_public_sha256=V5_SHA256,
                )
            index.assert_not_called()
            write.assert_not_called()
            git.assert_not_called()
            self.assertEqual(list(repo.iterdir()), [])


class RoutinePersistenceTests(unittest.TestCase):
    """Exercise the exact delegated Git mutation primitive in a local fixture."""

    def test_routine_feature_branch_cannot_persist_evidence(self) -> None:
        """Reject evidence before staging while ordinary code still proceeds."""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            repo = root / "repo"
            remote = root / "remote.git"
            self._git(root, "init", "--bare", str(remote))
            self._git(root, "init", "-b", "feature/test", str(repo))
            self._git(repo, "config", "user.name", "SAGE fixture")
            self._git(repo, "config", "user.email", "fixture@example.invalid")
            self._git(repo, "remote", "add", "origin", str(remote))
            (repo / "source.py").write_text("x = 1\n")
            self._git(repo, "add", "source.py")
            self._git(repo, "commit", "-m", "Baseline")
            self._git(repo, "push", "-u", "origin", "feature/test")
            runner = CommandRunner(
                JsonlEventLogger(root / "events.jsonl", "disclosure-test"),
                allowed_roots=(root,),
            )
            repository = GitRepository(repo, runner)
            baseline = repository.head()
            record = repo / "evidence.md"
            record.write_text("---\nevidence_id: SAGE-EXAMPLE\nclassification: internal\n---\n")
            with self.assertRaisesRegex(WorkflowError, "disclosure blocked"):
                repository.commit_and_push(
                    branch="feature/test", exact_paths=["evidence.md"],
                    message="Blocked", apply=True,
                )
            self.assertEqual(repository.head(), baseline)
            self.assertEqual(repository.staged_paths(), set())
            self.assertEqual(
                self._git(remote, "rev-parse", "refs/heads/feature/test"), baseline
            )
            record.unlink()
            (repo / "source.py").write_text("x = 2\n")
            result = repository.commit_and_push(
                branch="feature/test", exact_paths=["source.py"],
                message="Ordinary engineering", apply=True,
            )
            self.assertNotEqual(result, baseline)

    @staticmethod
    def _git(cwd: Path, *arguments: str) -> str:
        """Run Git only in an isolated test fixture.

        Args:
            cwd: Temporary fixture directory.
            arguments: Fixture Git command arguments.
        """
        return subprocess.run(
            ["git", *arguments], cwd=cwd, check=True,
            text=True, capture_output=True,
        ).stdout.strip()

    def test_artifacts_and_renamed_archives(self) -> None:
        """Detect canonical artifacts and SAGE packages outside their ZIP name."""
        import zipfile

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archive = root / "renamed.bin"
            with zipfile.ZipFile(archive, "w") as package:
                package.writestr("sage-package.json", "{}")
            for name in ("renamed.bin", "markdown/evidence-artifacts/id/log"):
                with self.assertRaises(WorkflowError):
                    require_routine_evidence_scope(root, [name])
            template = root / "markdown/templates/sage-evidence-record-template.md"
            template.parent.mkdir(parents=True)
            template.write_text(
                "---\nevidence_id: SAGE-K3-<DOMAIN>-<YYYYMMDD>-<NNN>\n---\n"
            )
            require_routine_evidence_scope(root, [str(template.relative_to(root))])


if __name__ == "__main__":
    unittest.main()

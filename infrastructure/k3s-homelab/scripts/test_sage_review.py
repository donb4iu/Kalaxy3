"""Exercise the separate reviewer identity and credential boundary."""
import importlib.util
import unittest
from pathlib import Path
from unittest.mock import patch

spec = importlib.util.spec_from_file_location(
    "review", Path(__file__).with_name("sage-review.py")
)
review = importlib.util.module_from_spec(spec)
spec.loader.exec_module(review)


class ReviewTests(unittest.TestCase):
    """Check isolation, exact secret schema, and removal after failure."""

    def test_identity(self) -> None:
        """Ensure the reviewer cannot inherit the MinIO reader identity."""
        pod = review.pod("fixture")
        self.assertEqual(pod["metadata"]["namespace"], "sage-review")
        self.assertEqual(pod["spec"]["serviceAccountName"], review.NAME)
        self.assertNotEqual(review.NAME, review.reader.NAME)
        self.assertIn("applications/data/sage/openwebui-review", review.READ)
        self.assertIn("applications/data/minio/root >/dev/null", review.READ)
        self.assertIn("exit 41", review.READ)

    def test_record(self) -> None:
        """Reject extra fields to prevent accidental broader secret transfer."""
        record = {"data": {"data": {"api_key": "fixture-key-123"}}}
        self.assertEqual(review.key_from_record(record), "fixture-key-123")
        record["data"]["data"]["extra"] = "fixture"
        with self.assertRaises(RuntimeError):
            review.key_from_record(record)

    def test_cleanup(self) -> None:
        """Remove the reader even when the scoped retrieval fails."""
        with patch.object(review.reader, "CA") as ca, patch.object(
            review.reader, "document", return_value={"data": {"ca.crt": "test"}}
        ), patch.object(review.reader, "kubectl",
                        side_effect=[b"", b"", RuntimeError("read"), b""]) as cli:
            ca.read_text.return_value = "test"
            with self.assertRaises(RuntimeError):
                review.retrieve()
            self.assertIn("delete", cli.call_args.args[0])

    def test_candidate_scope(self) -> None:
        """Use only the approved branch, base and exact changed paths."""
        base = "a" * 40
        with patch.object(review, "git", side_effect=[
            "feature/example\n", base + "\n", "file.py\x00", "exact diff",
        ]):
            self.assertEqual(
                review.candidate("feature/example", base, ["file.py"]),
                "exact diff",
            )

    def test_candidate_refusals(self) -> None:
        """Reject an unexpected branch, source commit, or changed scope."""
        base = "a" * 40
        for outputs in (
            ["feature/wrong\n"],
            ["feature/example\n", "b" * 40],
            ["feature/example\n", base, "extra.py\x00"],
        ):
            with self.subTest(outputs=outputs), patch.object(
                review, "git", side_effect=outputs
            ):
                with self.assertRaises(RuntimeError):
                    review.candidate("feature/example", base, ["file.py"])

    def test_candidate_invalid_path(self) -> None:
        """Reject traversal and repeated paths before reading a diff."""
        base = "a" * 40
        for paths in (["../x"], ["x", "x"], ["/tmp/x"]):
            with self.subTest(paths=paths), patch.object(
                review, "git", side_effect=["feature/example\n", base]
            ):
                with self.assertRaises(RuntimeError):
                    review.candidate("feature/example", base, paths)


if __name__ == "__main__":
    unittest.main()

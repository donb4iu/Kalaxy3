"""Offline regression checks for the credential reader boundary."""
import importlib.util
import unittest
from pathlib import Path
from unittest.mock import patch

spec = importlib.util.spec_from_file_location(
    "reader", Path(__file__).with_name("openbao-credential-reader.py")
)
reader = importlib.util.module_from_spec(spec)
spec.loader.exec_module(reader)


class ReaderTests(unittest.TestCase):
    """Check exact identity, scoped path, data contract and cleanup."""

    def test_pod_scope(self) -> None:
        """Require limited identity, image, token projection and expiration."""
        pod = reader.pod_manifest("fixture")["spec"]
        self.assertFalse(pod["automountServiceAccountToken"])
        self.assertEqual(pod["serviceAccountName"], reader.NAME)
        self.assertEqual(pod["activeDeadlineSeconds"], 300)
        self.assertIn("@sha256:", pod["containers"][0]["image"])
        self.assertTrue(pod["securityContext"]["runAsNonRoot"])
        self.assertEqual(pod["volumes"][0]["projected"]["sources"][0]
                         ["serviceAccountToken"]["audience"], reader.AUDIENCE)

    def test_stdin_contract(self) -> None:
        """Require fixed field names and reject unknown secret fields."""
        values = {"rootUser": "fixture", "rootPassword": "fixture-password"}
        self.assertEqual(
            reader.credential_variables({"data": {"data": values}}),
            {"minio_root_user": "fixture",
             "minio_root_password": "fixture-password"},
        )
        with self.assertRaises(RuntimeError):
            reader.credential_variables({"data": {"data": {
                **values, "unrelated": "fixture"
            }}})

    def test_cleanup_after_read_failure(self) -> None:
        """Remove the ephemeral pod even when the credential read fails."""
        with patch.object(reader, "CA") as ca, \
                patch.object(reader, "document",
                             return_value={"data": {"ca.crt": "fixture"}}), \
                patch.object(reader, "kubectl",
                             side_effect=[b"", b"", RuntimeError("read"), b""]) as cli:
            ca.read_text.return_value = "fixture"
            with self.assertRaises(RuntimeError):
                reader.retrieve()
            self.assertIn("delete", cli.call_args.args[0])

    def test_mismatch(self) -> None:
        """Reject a mismatch instead of rotating a deployed credential."""
        live = {"data": {"rootUser": "b2xk", "rootPassword": "b2xk"}}
        with patch.object(reader, "document", return_value=live):
            with self.assertRaises(RuntimeError):
                reader.verify_live({"minio_root_user": "new",
                                    "minio_root_password": "new"}, False)

    def test_absent_existing_workload(self) -> None:
        """Do not create new credentials if an existing workload lacks them."""
        with patch.object(reader, "document", side_effect=[{}, {"spec": {}}]):
            with self.assertRaises(RuntimeError):
                reader.verify_live({}, True)


if __name__ == "__main__":
    unittest.main()

"""Fixture tests for separate evidence reader contracts and SDK handoff."""
import importlib.util
import unittest
from pathlib import Path
from typing import Any

SPEC = importlib.util.spec_from_file_location(
    "access", Path(__file__).with_name("private-evidence-access.py"))
access = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(access)


class Denied(Exception):
    """Simulate an S3 authorization response without credentials."""

    def __init__(self, code: str) -> None:
        """Store only the fixture service error code."""
        self.response = {"Error": {"Code": code}}


class FakeS3:
    """Record a synthetic write request without making a network call."""

    def __init__(self, code: str) -> None:
        """Choose explicit denial, arbitrary failure, or unexpected success."""
        self.code = code
        self.request: Any = None

    def put_object(self, **kwargs: Any) -> None:
        """Capture the request and emulate the chosen result."""
        self.request = kwargs
        if self.code:
            raise Denied(self.code)


class TestAccess(unittest.TestCase):
    """Exercise role identity, policy, network and denial boundaries."""

    def test_role_contracts(self) -> None:
        """Require separate service accounts, namespaces and exact KV policy."""
        for role in access.ROLES:
            desired = access.desired(role)
            config = desired["openbao"]
            self.assertEqual(config["name"], access.role_name(role))
            self.assertEqual(config["role"]["bound_service_account_names"],
                             [access.role_name(role)])
            self.assertEqual(config["role"]["bound_service_account_namespaces"],
                             [access.namespace(role)])
            self.assertIn(access.secret_path(role), config["policy"])
            self.assertTrue(config["role"]["token_no_default_policy"])
            other = next(r for r in access.ROLES if r != role)
            self.assertNotIn(access.secret_path(other), config["policy"])
            self.assertNotIn("openwebui-review", config["policy"])

    def test_resources(self) -> None:
        """Preserve the shared isolation pattern without reusing Reviewer roles."""
        for role in access.ROLES:
            resources = access.desired(role)["resources"]
            sa = next(r for r in resources if r["kind"] == "ServiceAccount")
            self.assertEqual(sa["metadata"]["name"], access.role_name(role))
            self.assertEqual(sa["metadata"]["namespace"], access.namespace(role))
            self.assertFalse(sa["automountServiceAccountToken"])
            policies = [r for r in resources if r["kind"] == "NetworkPolicy"]
            self.assertEqual(len(policies), 2)
            for policy in policies:
                self.assertIn(access.role_name(role),
                              policy["metadata"]["name"])
                self.assertNotIn("sage-review", str(policy))

    def test_pod(self) -> None:
        """Bind an ephemeral projected token to the correct workload role."""
        manifest = access.pod("auditor", "fixture-pod")
        self.assertEqual(manifest["metadata"]["namespace"], "sage-evidence-auditor")
        self.assertEqual(manifest["spec"]["serviceAccountName"],
                         access.role_name("auditor"))
        self.assertFalse(manifest["spec"]["automountServiceAccountToken"])
        self.assertEqual(manifest["spec"]["activeDeadlineSeconds"], 300)

    def test_read_command(self) -> None:
        """Check forbidden reads and explicit status verification."""
        command = access.read_command("writer")
        for path in (access.secret_path("auditor"), "applications/data/minio/root",
                     "applications/data/sage/openwebui-review", "sys/auth"):
            self.assertIn(path, command)
        self.assertIn("Code: 403", command)
        self.assertTrue(command.endswith(access.secret_path("writer")))

    def test_profiles(self) -> None:
        """Keep credential values absent and use distinct role arguments."""
        text = access.profile_text()
        for role in access.ROLES:
            self.assertIn("[profile " + access.profile_name(role) + "]", text)
            self.assertIn("credential --role " + role, text)
        self.assertNotIn("aws_secret_access_key", text)

    def test_negative_put(self) -> None:
        """Require explicit denial and constrain the synthetic target."""
        for role in access.ROLES:
            client = FakeS3("AccessDenied")
            access.verify_denied_put(client, role, "fixture")
            key = client.request["Key"]
            self.assertEqual(client.request["IfNoneMatch"], "*")
            self.assertEqual(key.startswith("sage-private/packages/"),
                             role == "auditor")
        for code in ("", "InternalError", "NoSuchBucket"):
            with self.assertRaises(RuntimeError):
                access.verify_denied_put(FakeS3(code), "auditor", "fixture")


if __name__ == "__main__":
    unittest.main()

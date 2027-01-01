"""Fixture tests for creation-only role and custody reconciliation."""
import importlib.util
import json
import unittest
from pathlib import Path
from typing import Any, Dict

SPEC = importlib.util.spec_from_file_location(
    "identities", Path(__file__).with_name("private-evidence-identities.py"))
module = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(module)


class Vault:
    """Minimal in-memory KV v2 fixture."""

    def __init__(self) -> None:
        """Initialize a fresh empty fixture record."""
        self.value = None
        self.writes = 0

    def call(self, method: str, path: str, body: Any = None,
             **kwargs: Any) -> Any:
        """Emulate a KV read and a CAS-zero create."""
        if method == "GET":
            return (404, {}) if self.value is None else (
                200, {"data": {"data": self.value}})
        if body["options"] != {"cas": 0} or self.value is not None:
            raise AssertionError("Attempted replacement")
        self.value = body["data"]
        self.writes += 1
        return 200, {}


class Admin:
    """Minimal in-memory policy administration fixture."""

    def __init__(self) -> None:
        """Initialize an empty policy map."""
        self.policies: Dict[str, Any] = {}

    def policy_list(self) -> str:
        """Return current policy map as SDK JSON."""
        return json.dumps(self.policies)

    def policy_add(self, name: str, policy: Dict[str, Any]) -> None:
        """Create an absent policy and reject fixture overwrites."""
        if name in self.policies:
            raise AssertionError("Unexpected overwrite")
        self.policies[name] = policy

    def policy_info(self, name: str) -> str:
        """Return an exact fixture policy."""
        return json.dumps(self.policies[name])


class Tests(unittest.TestCase):
    """Exercise role scope and credential recovery failure behavior."""

    def test_custody_create_and_resume(self) -> None:
        """Generate a secret once, preserving its exact value on retry."""
        vault = Vault()
        self.assertTrue(module.custody_record(vault, "writer", False))
        initial = vault.value.copy()
        self.assertFalse(module.custody_record(vault, "writer", True))
        self.assertEqual(vault.value, initial)
        self.assertEqual(vault.writes, 1)

    def test_no_adoption(self) -> None:
        """Existing users without a custody record require reconciliation."""
        vault = Vault()
        with self.assertRaises(RuntimeError):
            module.custody_record(vault, "auditor", True)
        self.assertEqual(vault.writes, 0)

    def test_role_mismatch(self) -> None:
        """Prevent use of a writer credential for the Auditor."""
        vault = Vault()
        module.custody_record(vault, "writer", False)
        with self.assertRaises(RuntimeError):
            module.custody_record(vault, "auditor", False)

    def test_policy_create_and_drift(self) -> None:
        """Reuse a matching policy and refuse to replace policy drift."""
        admin = Admin()
        self.assertTrue(module.policy_reconcile(admin, "writer"))
        self.assertFalse(module.policy_reconcile(admin, "writer"))
        admin.policies[module.identity("writer")]["Statement"][0]["Action"] = ["s3:*"]
        with self.assertRaises(RuntimeError):
            module.policy_reconcile(admin, "writer")

    def test_role_scope(self) -> None:
        """Reject inherited or unrelated scopes and disabled accounts."""
        name = module.identity("auditor")
        base = {"status": "enabled", "policyName": name}
        self.assertTrue(module.user_scope(base, "auditor", False))
        for invalid in ({"memberOf": ["admins"]}, {"policyName": "readwrite"},
                        {"status": "disabled"}):
            with self.assertRaises(RuntimeError):
                module.user_scope({**base, **invalid}, "auditor", True)
        with self.assertRaises(RuntimeError):
            module.user_scope({"status": "enabled"}, "auditor", False)

    def test_distinct_roles(self) -> None:
        """Confirm no shared credential path or MinIO user identity."""
        self.assertNotEqual(module.kv_path("writer"), module.kv_path("auditor"))
        self.assertNotEqual(module.identity("writer"), module.identity("auditor"))


if __name__ == "__main__":
    unittest.main()

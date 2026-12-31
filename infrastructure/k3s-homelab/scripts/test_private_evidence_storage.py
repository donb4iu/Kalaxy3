"""Offline regressions for private evidence bucket provisioning."""

import importlib.util
import io
import json
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from unittest.mock import Mock

PATH = Path(__file__).with_name("private-evidence-storage.py")
SPEC = importlib.util.spec_from_file_location("private_storage", PATH)
STORAGE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(STORAGE)


class ServiceError(Exception):
    """Represent only a service error code without using the live SDK."""

    def __init__(self, code: str) -> None:
        """Initialize a fake service response."""
        super().__init__(code)
        self.response = {"Error": {"Code": code}}


class StorageTests(unittest.TestCase):
    """Exercise control-plane safety without networking or credentials."""

    def configured(self) -> Any:
        """Return a fake compliant bucket and no bucket policy."""
        client = Mock()
        client.get_bucket_policy.side_effect = ServiceError("NoSuchBucketPolicy")
        client.get_bucket_versioning.return_value = {"Status": "Enabled"}
        client.get_object_lock_configuration.return_value = {
            "ObjectLockConfiguration": {
                "ObjectLockEnabled": "Enabled",
                "Rule": {"DefaultRetention": STORAGE.RETENTION.copy()},
            },
        }
        return client

    def test_absent_bucket(self) -> None:
        """Create only an absent bucket with Object Lock on creation."""
        client = self.configured()
        client.head_bucket.side_effect = ServiceError("404")
        self.assertTrue(STORAGE.reconcile_bucket(client))
        client.create_bucket.assert_called_once_with(
            Bucket=STORAGE.BUCKET, ObjectLockEnabledForBucket=True,
        )
        client.put_object_lock_configuration.assert_called_once()

    def test_existing_bucket(self) -> None:
        """Never rewrite configuration for an already compliant bucket."""
        client = self.configured()
        self.assertFalse(STORAGE.reconcile_bucket(client))
        client.create_bucket.assert_not_called()
        client.put_object_lock_configuration.assert_not_called()

    def test_drift(self) -> None:
        """Refuse existing bucket retention drift and public policy."""
        for field in ("retention", "policy", "versioning"):
            with self.subTest(field=field):
                client = self.configured()
                if field == "retention":
                    lock = client.get_object_lock_configuration.return_value
                    lock["ObjectLockConfiguration"]["Rule"]["DefaultRetention"] = {
                        "Mode": "GOVERNANCE", "Days": 30,
                    }
                elif field == "policy":
                    client.get_bucket_policy.side_effect = None
                else:
                    client.get_bucket_versioning.return_value = {
                        "Status": "Suspended",
                    }
                with self.assertRaises(RuntimeError):
                    STORAGE.reconcile_bucket(client)
                client.put_object_lock_configuration.assert_not_called()

    def test_access_denied(self) -> None:
        """Do not interpret access denial as permission to create a bucket."""
        client = self.configured()
        client.head_bucket.side_effect = ServiceError("403")
        with self.assertRaises(ServiceError):
            STORAGE.reconcile_bucket(client)
        client.create_bucket.assert_not_called()

    def test_canary_conditional(self) -> None:
        """Require a conditional write and recover an existing exact version."""
        client = self.configured()
        client.head_object.side_effect = ServiceError("404")
        client.put_object.return_value = {"VersionId": "version-1"}
        self.assertEqual(STORAGE.canary_version(client), ("version-1", True))
        self.assertEqual(client.put_object.call_args.kwargs["IfNoneMatch"], "*")
        client.head_object.side_effect = None
        client.head_object.return_value = {"VersionId": "version-1"}
        self.assertEqual(STORAGE.canary_version(client), ("version-1", False))
        self.assertEqual(client.put_object.call_count, 1)

    def test_canary_refusal(self) -> None:
        """Prove anonymous refusal and reject anonymous read success."""
        client = self.configured()
        client.get_object.side_effect = lambda **_: {
            "VersionId": "v", "Body": io.BytesIO(STORAGE.CANARY),
        }
        client.get_object_retention.return_value = {
            "Retention": {
                "Mode": "GOVERNANCE",
                "RetainUntilDate": datetime.now(timezone.utc) + timedelta(days=1),
            },
        }
        anonymous = Mock()
        anonymous.get_object.side_effect = ServiceError("403")
        STORAGE.verify_canary(client, anonymous, "v")
        anonymous.get_object.side_effect = None
        anonymous.get_object.return_value = {"Body": io.BytesIO(STORAGE.CANARY)}
        with self.assertRaises(RuntimeError):
            STORAGE.verify_canary(client, anonymous, "v")

    def test_policy_scope(self) -> None:
        """Define distinct exact bucket roles without deletion or bypass."""
        directory = PATH.parents[1] / "playbooks/files"
        for role in ("writer", "auditor"):
            policy = json.loads(
                (directory / f"private-evidence-{role}-policy.json").read_text()
            )
            actions = {
                action for statement in policy["Statement"]
                for action in statement["Action"]
            }
            self.assertEqual("s3:PutObject" in actions, role == "writer")
            self.assertIn("s3:GetObjectVersion", actions)
            self.assertFalse(any("Delete" in a or "Bypass" in a for a in actions))
            self.assertNotIn("s3:*", actions)


if __name__ == "__main__":
    unittest.main()

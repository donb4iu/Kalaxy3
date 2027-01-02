"""Fixture-only execution lifecycle and existing telemetry regressions."""

import hashlib
import io
import json
import tempfile
import time
import unittest
from pathlib import Path
from typing import Any
from unittest.mock import patch

import inference_lifecycle as lifecycle
from inference_health import gpu_observation
from llm_role_invocation import invoke_ollama_json


def frame(content: str = "", thinking: str = "", done: bool = False,
          **extra: Any) -> bytes:
    """Construct one fixture NDJSON frame."""
    obj = {"model": "fixture", "done": done,
           "message": {"content": content, "thinking": thinking}, **extra}
    return (json.dumps(obj) + "\n").encode()


class Delayed(io.BytesIO):
    """Delay fixture delivery while the supervisor remains responsive."""

    def readline(self, size: int = -1) -> bytes:
        """Simulate legitimate prefill or inter-frame silence."""
        time.sleep(0.06)
        return super().readline(size)


class LifecycleTests(unittest.TestCase):
    """Exercise one attempt, progress, reconciliation and completion."""

    def test_stream(self) -> None:
        """Require exact raw digest, assembled result and metrics."""
        data = (frame(thinking="private-thought") +
                frame('{"ok":') + frame("true}") +
                frame(done=True, done_reason="stop", eval_count=8,
                      eval_duration=2_000_000_000))
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            result = lifecycle.invoke_stream(
                lambda: Delayed(data), "fixture", b"wire", "fixture",
                5, health=lambda: {"status": "reachable"},
                root=root, interval=0.02)
            self.assertEqual(json.loads(result["message"]["content"]),
                             {"ok": True})
            self.assertEqual(result["provider_response_sha256"],
                             hashlib.sha256(data).hexdigest())
            self.assertEqual(result["inference_metrics"]["tokens_per_second"],
                             4.0)
            journal = next(root.glob("*.jsonl")).read_text()
            self.assertIn('"state": "observing"', journal)
            self.assertIn('"state": "provider-completed"', journal)
            self.assertNotIn("private-thought", journal)
            self.assertNotIn('{"ok":', journal)
            self.assertEqual(list(root.glob("*.pending")), [])

    def test_uncertain_no_replay(self) -> None:
        """Retain unresolved marker and refuse a second exact submission."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            count = []
            def opener() -> io.BytesIO:
                """Count every attempted provider submission."""
                count.append(1)
                return io.BytesIO(frame("partial"))
            for _ in range(2):
                with self.assertRaises(lifecycle.InferenceUnknown):
                    lifecycle.invoke_stream(opener, "fixture", b"same",
                                            "fixture", 5, root=root)
            self.assertEqual(count, [1])
            self.assertEqual(len(list(root.glob("*.pending"))), 1)

    def test_bad_final(self) -> None:
        """Reject truncated, mismatched, and provider-reported errors."""
        for data in (b'{"model":"wrong","done":true}\n',
                     frame(error="private-provider-message")):
            with self.subTest(data=data), tempfile.TemporaryDirectory() as tmp:
                with self.assertRaises(lifecycle.InferenceUnknown):
                    lifecycle.invoke_stream(lambda: io.BytesIO(data), "fixture",
                                            b"wire", "fixture", 5,
                                            root=Path(tmp))

    def test_known_termination(self) -> None:
        """Do not describe a known non-normal provider stop as unknown."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            data = frame(done=True, done_reason="length")
            with self.assertRaises(lifecycle.ProviderEnded):
                lifecycle.invoke_stream(lambda: io.BytesIO(data), "fixture",
                                        b"wire", "fixture", 5, root=root)
            self.assertEqual(list(root.glob("*.pending")), [])
            journal = next(root.glob("*.jsonl")).read_text()
            self.assertIn("provider-ended-unaccepted", journal)

    def test_gpu(self) -> None:
        """Retain worker telemetry without attributing it to the request."""
        raw = json.dumps({"status": "success", "data": {"result": [
            {"metric": {"node": "amd64-03"}, "value": [12, "0.97"]},
            {"metric": {"node": "other"}, "value": [12, "0.1"]},
        ]}}).encode()
        result = gpu_observation(raw)
        self.assertEqual(result["samples"][0]["utilization_ratio"], 0.97)
        self.assertEqual(len(result["samples"]), 1)
        self.assertEqual(result["request_attribution"], "not-established")

    def test_role_adapter(self) -> None:
        """Verify the common role adapter uses streaming and exact wire digest."""
        data = frame('{"ok":true}', done=True, done_reason="stop")
        with tempfile.TemporaryDirectory() as tmp, patch.object(
            lifecycle, "STATE", Path(tmp)
        ), patch("llm_role_invocation.urllib.request.urlopen",
                 return_value=io.BytesIO(data)) as transport:
            result, receipt = invoke_ollama_json(
                envelope={"role": "fixture"}, system_instruction="fixture",
                endpoint="http://localhost:11434", model="fixture")
            self.assertEqual(result, {"ok": True})
            self.assertTrue(json.loads(transport.call_args.args[0].data)["stream"])
            self.assertEqual(receipt["provider_response_sha256"],
                             hashlib.sha256(data).hexdigest())
            self.assertIn("inference_attempt_id", receipt)


if __name__ == "__main__":
    unittest.main()

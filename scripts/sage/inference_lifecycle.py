"""Shared Ollama stream supervision and private execution evidence."""

from __future__ import annotations

import hashlib
import json
import os
import queue
import sys
import threading
import time
import uuid
from pathlib import Path
from typing import Any, Callable, Dict, IO, Mapping, Optional, Tuple
from datetime import datetime, timezone

STATE = Path.home() / ".local/state/kalaxy3/sage-inference-lifecycle"
MAX_FRAME = 4 * 1024 * 1024
MAX_BODY = 32 * 1024 * 1024
METRICS = ("total_duration", "load_duration", "prompt_eval_count",
           "prompt_eval_duration", "eval_count", "eval_duration")


class InferenceUnknown(RuntimeError):
    """Provider execution is unconfirmed; do not automatically replay."""


class ProviderEnded(RuntimeError):
    """Provider reported a final frame but not a successful normal stop."""


def deadline_seconds(default: int) -> int:
    """Resolve an explicitly bounded resource deadline, not a health test."""
    value = int(os.environ.get("SAGE_INFERENCE_DEADLINE_SECONDS", default))
    if not 1 <= value <= 86400:
        raise ValueError("Invalid inference resource deadline")
    return value


def utc() -> str:
    """Return the UTC observation time."""
    return datetime.now(timezone.utc).isoformat()


def write_line(path: Path, value: Mapping[str, Any]) -> None:
    """Append a sanitized event to an owner-only private journal."""
    fd = os.open(path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
    with os.fdopen(fd, "a", encoding="utf-8") as stream:
        stream.write(json.dumps(dict(value), sort_keys=True) + "\n")
        stream.flush()
        os.fsync(stream.fileno())


class Execution:
    """Track one local attempt, progress and unresolved duplicate identity."""

    def __init__(self, binding: str, payload: bytes, model: str,
                 root: Path) -> None:
        """Bind a unique attempt to the endpoint and exact wire request."""
        root.mkdir(mode=0o700, parents=True, exist_ok=True)
        if root.stat().st_mode & 0o077:
            raise PermissionError("Inference state directory is not private")
        self.identity = uuid.uuid4().hex
        self.model = model
        self.started = time.monotonic()
        self.request_sha256 = hashlib.sha256(payload).hexdigest()
        scope = hashlib.sha256(
            (binding + "\n" + self.request_sha256).encode()).hexdigest()
        self.marker = root / (scope + ".pending")
        self.journal = root / (self.identity + ".jsonl")
        self.progress: Dict[str, Any] = {
            "frames": 0, "content_chars": 0, "thinking_chars": 0,
            "last_progress_seconds": None,
        }
        self.lock = threading.Lock()
        try:
            fd = os.open(self.marker, os.O_WRONLY | os.O_CREAT | os.O_EXCL,
                         0o600)
        except FileExistsError as error:
            raise InferenceUnknown(
                "Prior exact request unresolved; inspect " +
                str(self.marker)) from error
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump({"attempt_id": self.identity, "journal": str(self.journal),
                       "wire_sha256": self.request_sha256}, stream)

    def update(self, content: str, thinking: str) -> None:
        """Record monotonic progress from a received provider frame."""
        with self.lock:
            self.progress["frames"] += 1
            self.progress["content_chars"] += len(content)
            self.progress["thinking_chars"] += len(thinking)
            if content or thinking:
                self.progress["last_progress_seconds"] = round(
                    time.monotonic() - self.started, 3)

    def event(self, state: str, **facts: Any) -> None:
        """Persist only metadata; never emit prompts, tokens or credentials."""
        with self.lock:
            progress = dict(self.progress)
        item = {"attempt_id": self.identity, "observed_at": utc(),
                "state": state, "model": self.model,
                "elapsed_seconds": round(time.monotonic() - self.started, 3),
                "wire_request_sha256": self.request_sha256,
                **progress, **facts}
        write_line(self.journal, item)
        print(json.dumps(item, sort_keys=True), file=sys.stderr, flush=True)

    def completed(self, metrics: Mapping[str, Any]) -> None:
        """Release the exact-request marker only on verified completion."""
        self.event("provider-completed", metrics=dict(metrics))
        self.marker.unlink()


def read_frame(stream: IO[bytes]) -> bytes:
    """Read one bounded NDJSON frame or report an incomplete stream."""
    line = stream.readline(MAX_FRAME + 1)
    if not line or len(line) > MAX_FRAME:
        raise InferenceUnknown("Missing or oversized provider frame")
    return line


def frame_fields(frame: Any, model: str) -> Tuple[str, str]:
    """Validate model attribution, provider errors and text field types."""
    if not isinstance(frame, dict) or frame.get("error"):
        raise InferenceUnknown("Provider error or invalid frame")
    if frame.get("model") != model or type(frame.get("done")) is not bool:
        raise InferenceUnknown("Provider frame identity or state mismatch")
    message = frame.get("message", {})
    if not isinstance(message, dict):
        raise InferenceUnknown("Invalid provider message")
    content = message.get("content", "")
    thinking = message.get("thinking", "")
    if not isinstance(content, str) or not isinstance(thinking, str):
        raise InferenceUnknown("Invalid provider text")
    return content, thinking


def consume(stream: IO[bytes], run: Execution,
            stop: threading.Event) -> Dict[str, Any]:
    """Assemble bounded content and require an explicit successful final frame."""
    digest = hashlib.sha256()
    chunks = []
    size = 0
    while not stop.is_set():
        line = read_frame(stream)
        digest.update(line)
        size += len(line)
        if size > MAX_BODY:
            raise InferenceUnknown("Provider stream exceeded bound")
        frame = json.loads(line)
        content, thinking = frame_fields(frame, run.model)
        run.update(content, thinking)
        chunks.append(content)
        if frame["done"]:
            if frame.get("done_reason") != "stop":
                raise ProviderEnded("Provider did not report normal stop")
            metrics = {key: frame[key] for key in METRICS
                       if type(frame.get(key)) is int and frame[key] >= 0}
            if metrics.get("eval_duration", 0) > 0 and "eval_count" in metrics:
                metrics["tokens_per_second"] = round(
                    metrics["eval_count"] * 1e9 / metrics["eval_duration"], 3)
            result = {"model": run.model, "done": True,
                      "done_reason": "stop",
                      "message": {"content": "".join(chunks)},
                      "provider_response_sha256": digest.hexdigest(),
                      "inference_metrics": metrics, **metrics}
            return result
    raise InferenceUnknown("Local supervision ended; provider state unknown")


def receive(open_stream: Callable[[], Any], run: Execution,
            stop: threading.Event, result: queue.Queue) -> None:
    """Read the provider in one worker without ever issuing a retry."""
    try:
        with open_stream() as stream:
            result.put((True, consume(stream, run, stop)))
    except Exception as error:
        result.put((False, type(error).__name__))


def probe(callback: Optional[Callable[[], Mapping[str, Any]]]) -> Dict[str, Any]:
    """Collect an optional already-bounded non-authoritative health observation."""
    if callback is None:
        return {"status": "not-configured"}
    try:
        return dict(callback())
    except Exception:
        return {"status": "unavailable"}


def supervise(open_stream: Callable[[], Any], run: Execution, limit: int,
              interval: float, health: Optional[Callable]) -> Dict[str, Any]:
    """Emit heartbeats while waiting, including periods without provider output."""
    result: queue.Queue = queue.Queue(maxsize=1)
    stop = threading.Event()
    worker = threading.Thread(target=receive,
                              args=(open_stream, run, stop, result), daemon=True)
    end = run.started + limit
    run.event("submitted", deadline_seconds=limit)
    worker.start()
    try:
        while True:
            remaining = end - time.monotonic()
            try:
                ok, value = result.get(
                    timeout=max(0, min(interval, remaining)))
            except queue.Empty:
                if remaining <= 0:
                    raise InferenceUnknown("Resource deadline reached")
                run.event("observing", health=probe(health),
                          request_progress="see-frame-and-character-counters")
                continue
            if not ok:
                if value == "ProviderEnded":
                    run.event("provider-ended-unaccepted",
                              automatic_replay=False)
                    run.marker.unlink()
                    raise ProviderEnded("Provider ended without normal stop")
                raise InferenceUnknown("Unconfirmed transport: " + value)
            run.completed(value["inference_metrics"])
            return value
    except ProviderEnded:
        raise
    except (Exception, KeyboardInterrupt) as error:
        run.event("execution-unknown", reason=type(error).__name__,
                  automatic_replay=False)
        raise InferenceUnknown(
            "Execution unconfirmed; inspect " + str(run.journal)) from error
    finally:
        stop.set()


def invoke_stream(open_stream: Callable[[], Any], binding: str,
                  payload: bytes, model: str, limit: int,
                  health: Optional[Callable] = None,
                  root: Optional[Path] = None,
                  interval: float = 30) -> Dict[str, Any]:
    """Run one attempt and attach the local attempt identity and metrics."""
    if not 1 <= limit <= 86400 or not 0 < interval <= 60:
        raise ValueError("Invalid inference supervision bounds")
    run = Execution(binding, payload, model, STATE if root is None else root)
    response = supervise(open_stream, run, limit, interval, health)
    response["inference_attempt_id"] = run.identity
    return response

import json
import logging
import queue
import threading
import time
import urllib.request


class HttpLogStreamHandler(logging.Handler):
    """Asynchronously streams log records in real time to the HTTP log ingestion endpoint."""

    def __init__(
        self,
        endpoint_url: str = "",
        ingestion_key: str = "",
        app_name: str = "testapp",
        batch_size: int = 50,
        flush_interval: float = 0.25,
        max_queue_size: int = 5000,
    ):
        super().__init__()
        self.endpoint_url = endpoint_url
        self.ingestion_key = ingestion_key
        self.app_name = app_name
        self.batch_size = batch_size
        self.flush_interval = flush_interval
        self._queue: queue.Queue[str] = queue.Queue(maxsize=max_queue_size)
        self._stop_event = threading.Event()
        self._worker_thread: threading.Thread | None = None
        self._ensure_worker_running()

    def _ensure_worker_running(self):
        if self._worker_thread is None or not self._worker_thread.is_alive():
            self._stop_event.clear()
            self._worker_thread = threading.Thread(
                target=self._worker_loop, name="HttpLogStreamHandlerWorker", daemon=True
            )
            self._worker_thread.start()

    def emit(self, record: logging.LogRecord):
        # Ignore logs produced by our own background HTTP dispatcher thread to prevent recursion
        if threading.current_thread().name == "HttpLogStreamHandlerWorker":
            return
        try:
            self._ensure_worker_running()
            msg = self.format(record)
            if record.exc_info and not record.exc_text:
                record.exc_text = (
                    self.formatter.formatException(record.exc_info)
                    if self.formatter
                    else str(record.exc_info[1])
                )
            if record.exc_text and record.exc_text not in msg:
                msg = f"{msg}\n{record.exc_text}"
            self._queue.put_nowait(msg)
        except queue.Full:
            # Drop older logs when buffer is full to prevent blocking application
            pass
        except Exception:
            self.handleError(record)

    def _send_batch(self, batch: list[str]):
        if not batch or not self.endpoint_url:
            return
        payload = json.dumps({"app_name": self.app_name, "logs": batch}).encode("utf-8")
        headers = {
            "Content-Type": "application/json",
        }
        if self.ingestion_key:
            headers["X-PatchOtter-Ingestion-Key"] = self.ingestion_key

        req = urllib.request.Request(
            self.endpoint_url,
            data=payload,
            headers=headers,
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=3.0) as resp:
                resp.read()
        except Exception:
            # Silently ignore network failures to avoid crashing or recursive logging
            pass

    def _worker_loop(self):
        while not self._stop_event.is_set():
            try:
                batch: list[str] = []
                deadline = time.time() + self.flush_interval
                while time.time() < deadline and len(batch) < self.batch_size:
                    try:
                        remaining = max(0.01, deadline - time.time())
                        item = self._queue.get(timeout=remaining)
                        batch.append(item)
                    except queue.Empty:
                        break

                if batch:
                    try:
                        self._send_batch(batch)
                    finally:
                        for _ in batch:
                            self._queue.task_done()
            except Exception:
                time.sleep(0.05)

    def flush(self):
        try:
            self._queue.join()
        except Exception:
            pass

    def close(self):
        self.flush()
        super().close()


import logging
import os
from pathlib import Path
import httpx
from common.log_stream import HttpLogStreamHandler


def configure():
    logger = logging.getLogger("ecomm")
    if logger.handlers:
        return logger
    logger.setLevel(logging.INFO)
    formatter = logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s")
    path = Path(os.environ.get("ECOMM_LOG_FILE", str(Path(__file__).parent / "app.log")))
    path.parent.mkdir(parents=True, exist_ok=True)
    handlers = [logging.StreamHandler(), logging.FileHandler(path, encoding="utf-8")]
    if os.environ.get("LOG_STREAM_URL"):
        handlers.append(HttpLogStreamHandler(endpoint_url=os.environ["LOG_STREAM_URL"], ingestion_key=os.environ.get("INGESTION_KEY", ""), app_name="ecomm"))
    for handler in handlers:
        handler.setFormatter(formatter)
        logger.addHandler(handler)
    return logger


logger = configure()


async def report(error_type, message, trace, request_id, path):
    endpoint = os.environ.get("ERROR_WEBHOOK_URL")
    if not endpoint:
        return
    try:
        async with httpx.AsyncClient(timeout=5) as client:
            response = await client.post(endpoint, headers={"X-PatchOtter-Ingestion-Key": os.environ.get("INGESTION_KEY", "")}, json={"error_type": error_type, "error_message": message, "traceback": trace, "app_name": "ecomm", "request_id": request_id, "path": path})
            response.raise_for_status()
    except Exception:
        logger.warning("Error delivery failed for request %s", request_id, exc_info=True)

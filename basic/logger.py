import atexit
import logging
import sys

from .settings import APP_NAME, INGESTION_KEY, LOG_FILE, LOG_STREAM_URL


from common.log_stream import HttpLogStreamHandler


class ApplicationLogger:
    """Configures and exposes the application's shared logger."""

    def __init__(self, name: str = "test_application"):
        self._logger = logging.getLogger(name)
        self._logger.setLevel(logging.DEBUG)
        self._http_handler: HttpLogStreamHandler | None = None
        self._configure()

    def _configure(self):
        if self._logger.handlers:
            return

        formatter = logging.Formatter("%(asctime)s - %(name)s - %(levelname)s - %(message)s")

        file_handler = logging.FileHandler(str(LOG_FILE))
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(formatter)
        self._logger.addHandler(file_handler)

        stream_handler = logging.StreamHandler(sys.stdout)
        stream_handler.setFormatter(formatter)
        self._logger.addHandler(stream_handler)

        if LOG_STREAM_URL:
            self._http_handler = HttpLogStreamHandler(
                endpoint_url=LOG_STREAM_URL,
                ingestion_key=INGESTION_KEY,
                app_name=APP_NAME,
            )
            self._http_handler.setLevel(logging.DEBUG)
            self._http_handler.setFormatter(formatter)
            self._logger.addHandler(self._http_handler)

            # Also stream framework logs to AutoCure
            for extra_logger_name in ("uvicorn", "uvicorn.access", "uvicorn.error", "fastapi"):
                extra_logger = logging.getLogger(extra_logger_name)
                extra_logger.addHandler(self._http_handler)

            atexit.register(self.flush)

    def flush(self):
        if self._http_handler:
            self._http_handler.flush()

    def debug(self, message, *args, **kwargs):
        self._logger.debug(message, *args, **kwargs)

    def info(self, message, *args, **kwargs):
        self._logger.info(message, *args, **kwargs)

    def warning(self, message, *args, **kwargs):
        self._logger.warning(message, *args, **kwargs)

    def error(self, message, *args, **kwargs):
        self._logger.error(message, *args, **kwargs)

    def exception(self, message, *args, **kwargs):
        self._logger.exception(message, *args, **kwargs)


logger = ApplicationLogger()
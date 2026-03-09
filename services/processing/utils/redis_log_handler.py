"""Redis logging handler for streaming scan logs to frontend via SSE."""

import logging


class RedisLogHandler(logging.Handler):
    """Custom handler that writes log records to a Redis list for real-time streaming."""

    def __init__(self, redis_client, scan_id, max_logs=1000):
        super().__init__()
        self.redis_client = redis_client
        self.scan_id = scan_id
        self.max_logs = max_logs
        self.redis_key = f"scan_logs:{scan_id}"

    def emit(self, record):
        try:
            log_entry = self.format(record)
            self.redis_client.rpush(self.redis_key, log_entry)
            self.redis_client.ltrim(self.redis_key, -self.max_logs, -1)
            self.redis_client.expire(self.redis_key, 86400)
        except Exception:
            pass

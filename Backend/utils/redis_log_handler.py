"""
Redis logging handler for streaming scan logs to frontend
"""
import logging
import redis
import json
from datetime import datetime

class RedisLogHandler(logging.Handler):
    """Custom logging handler that writes logs to Redis for streaming"""
    
    def __init__(self, redis_client, scan_id, max_logs=1000):
        super().__init__()
        self.redis_client = redis_client
        self.scan_id = scan_id
        self.max_logs = max_logs
        self.redis_key = f"scan_logs:{scan_id}"
        
    def emit(self, record):
        """Write log record to Redis list"""
        try:
            log_entry = self.format(record)
            
            # Store full log line with INFO: prefix
            self.redis_client.rpush(self.redis_key, log_entry)
            
            # Trim to max_logs to prevent memory issues
            self.redis_client.ltrim(self.redis_key, -self.max_logs, -1)
            
            # Set expiry (24 hours)
            self.redis_client.expire(self.redis_key, 86400)
            
        except Exception as e:
            # Don't fail the scan if logging fails
            print(f"Failed to write log to Redis: {e}")

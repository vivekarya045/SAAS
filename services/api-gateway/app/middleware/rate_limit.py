"""
Rate-limiting and request-validation middleware for the API Gateway.
"""

import time
import logging
from functools import wraps
from flask import request, jsonify, current_app
import redis
import os

logger = logging.getLogger(__name__)

_redis = None


def _get_redis():
    global _redis
    if _redis is None:
        _redis = redis.Redis.from_url(
            os.getenv("REDIS_URL", "redis://redis:6379/0"),
            decode_responses=True,
        )
    return _redis


def rate_limit(max_requests: int = 60, window_seconds: int = 60):
    """Decorator: sliding-window rate limiter backed by Redis."""

    def decorator(f):
        @wraps(f)
        def wrapper(*args, **kwargs):
            try:
                r = _get_redis()
                ip = request.remote_addr or "unknown"
                key = f"ratelimit:{request.endpoint}:{ip}"

                current = r.get(key)
                if current and int(current) >= max_requests:
                    return jsonify({"error": "Rate limit exceeded. Try again later."}), 429

                pipe = r.pipeline()
                pipe.incr(key)
                pipe.expire(key, window_seconds)
                pipe.execute()
            except Exception as e:
                logger.warning(f"Rate-limiter error (allowing request): {e}")

            return f(*args, **kwargs)

        return wrapper

    return decorator


def validate_domain(domain: str) -> str | None:
    """Sanitise and validate a domain string. Returns cleaned domain or None."""
    if not domain:
        return None
    domain = domain.strip().replace(",", ".").replace(" ", "")
    if not all(c.isalnum() or c in ".-" for c in domain):
        return None
    if not domain or len(domain) > 253:
        return None
    return domain

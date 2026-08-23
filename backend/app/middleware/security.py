import logging
import time
from collections import defaultdict, deque
from typing import Deque, Dict, Optional

from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

logger = logging.getLogger(__name__)

try:
    import redis
except Exception:  # pragma: no cover
    redis = None


class InMemoryRateLimiter:
    def __init__(self, requests_per_minute: int = 60):
        self.requests_per_minute = requests_per_minute
        self.buckets: Dict[str, Deque[float]] = defaultdict(deque)

    def allow(self, key: str) -> bool:
        now = time.time()
        window_start = now - 60

        bucket = self.buckets[key]
        while bucket and bucket[0] < window_start:
            bucket.popleft()

        if len(bucket) >= self.requests_per_minute:
            return False

        bucket.append(now)
        return True


class RedisRateLimiter:
    """Redis-backed sliding window rate limiter."""

    def __init__(self, redis_url: str, requests_per_minute: int = 60, fallback: Optional[InMemoryRateLimiter] = None):
        self.requests_per_minute = requests_per_minute
        self.fallback = fallback or InMemoryRateLimiter(requests_per_minute)
        self._client = None

        if redis is not None and redis_url:
            try:
                self._client = redis.Redis.from_url(redis_url, decode_responses=True)
                self._client.ping()
                logger.info("Redis rate limiter connected successfully.")
            except Exception as e:
                logger.warning("Failed to connect to Redis for rate limiting, using in-memory fallback: %s", e)
                self._client = None

    def allow(self, key: str) -> bool:
        if self._client is None:
            return self.fallback.allow(key)

        try:
            now = time.time()
            window_start = now - 60
            redis_key = f"ratelimit:{key}"

            pipe = self._client.pipeline()
            # Remove timestamps older than the window
            pipe.zremrangebyscore(redis_key, 0, window_start)
            # Count elements in the window
            pipe.zcard(redis_key)
            # Add current timestamp
            pipe.zadd(redis_key, {str(now): now})
            # Set key TTL to 60 seconds
            pipe.expire(redis_key, 60)
            results = pipe.execute()

            current_count = results[1]
            if current_count >= self.requests_per_minute:
                return False
            return True
        except Exception as e:
            logger.warning("Redis error during rate check, falling back to in-memory: %s", e)
            return self.fallback.allow(key)


def create_rate_limiter(requests_per_minute: int = 60, redis_url: str = ""):
    """Factory creating Redis rate limiter if configured, else InMemoryRateLimiter."""
    if redis_url:
        return RedisRateLimiter(redis_url=redis_url, requests_per_minute=requests_per_minute)
    return InMemoryRateLimiter(requests_per_minute=requests_per_minute)


class SecurityMiddleware(BaseHTTPMiddleware):
    AUTH_ENDPOINTS = {
        "/api/v1/auth/login",
        "/api/v1/auth/forgot-password",
        "/api/v1/auth/reset-password",
    }

    def __init__(
        self,
        app,
        limiter: InMemoryRateLimiter | RedisRateLimiter,
        auth_limiter: Optional[InMemoryRateLimiter | RedisRateLimiter] = None,
        max_body_size: int = 64 * 1024,
    ):
        super().__init__(app)
        self.limiter = limiter
        self.auth_limiter = auth_limiter or InMemoryRateLimiter(requests_per_minute=10)
        self.max_body_size = max_body_size

    async def dispatch(self, request: Request, call_next):
        # Resolve real client IP respecting X-Forwarded-For reverse proxy header
        forwarded_for = request.headers.get("x-forwarded-for")
        if forwarded_for:
            client_ip = forwarded_for.split(",")[0].strip()
        else:
            client_ip = request.client.host if request.client else "unknown"

        # Check tighter rate limiting on sensitive auth endpoints
        path = request.url.path
        if path in self.AUTH_ENDPOINTS:
            auth_key = f"auth:{client_ip}"
            if not self.auth_limiter.allow(auth_key):
                return JSONResponse(
                    status_code=429,
                    content={"detail": "Too many authentication attempts. Please try again in a minute."},
                )

        if not self.limiter.allow(client_ip):
            return JSONResponse(status_code=429, content={"detail": "Rate limit exceeded"})

        content_length = request.headers.get("content-length")
        if content_length and int(content_length) > self.max_body_size:
            return JSONResponse(status_code=413, content={"detail": "Request too large"})

        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        return response

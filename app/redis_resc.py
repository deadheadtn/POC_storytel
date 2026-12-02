"""Redis connection and RQ queue setup."""

import os

import redis
from rq import Queue

redis_password = os.getenv("REDIS_PASSWORD") or None

redis_conn = redis.Redis(
    host=os.getenv("REDIS_HOST", "127.0.0.1"),
    port=int(os.getenv("REDIS_PORT", "6379")),
    password=redis_password,
)

redis_queue = Queue(connection=redis_conn)

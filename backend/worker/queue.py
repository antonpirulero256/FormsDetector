from redis import Redis
from rq import Queue

from backend.app.config import settings


def get_queue() -> Queue:
    conn = Redis.from_url(settings.redis_url)
    return Queue("forms-detector", connection=conn)

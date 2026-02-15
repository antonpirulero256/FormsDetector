from redis import Redis
from rq import Connection, Worker

from backend.app.config import settings


if __name__ == "__main__":
    redis = Redis.from_url(settings.redis_url)
    with Connection(redis):
        worker = Worker(["forms-detector"])
        worker.work()

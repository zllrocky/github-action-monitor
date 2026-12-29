from contextlib import asynccontextmanager

import aio_pika
import redis.asyncio as redis
from fastapi import FastAPI
from app.routers.health import health_router
from app.routers.webhooks import webhooks_router
from app.core.db import engine
from app.core.config import get_settings, setup_logging
from app.queue.producer import declare_queue

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.engine = engine
    app.state.redis = redis.from_url(settings.REDIS_URL)
    app.state.rabbitmq = await aio_pika.connect_robust(settings.RABBITMQ_URL)
    await declare_queue(app.state.rabbitmq)

    yield

    await app.state.rabbitmq.close()
    await app.state.redis.aclose()
    await app.state.engine.dispose()


def create_app():
    setup_logging(settings.LOG_LEVEL)
    app = FastAPI(lifespan=lifespan)
    app.include_router(health_router)
    app.include_router(webhooks_router)
    return app

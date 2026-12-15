import asyncio
import logging

from fastapi import APIRouter, Request, Response, status
from sqlalchemy import text

logger = logging.getLogger(__name__)
health_router = APIRouter(prefix="/health", tags=["health"])

CHECK_TIMEOUT_SEC = 1.0


async def check_postgres(request: Request) -> str:
    engine = request.app.state.engine

    async def ping() -> None:
        async with engine.connect() as conn:
            await conn.execute(text('SELECT 1'))

    try:
        await asyncio.wait_for(ping(), timeout=CHECK_TIMEOUT_SEC)
        return 'ok'
    except Exception:
        logger.exception('health check failed: postgres')
        return 'error'


async def check_redis(request: Request) -> str:
    client = request.app.state.redis
    try:
        pong = await asyncio.wait_for(client.ping(), timeout=CHECK_TIMEOUT_SEC)
        return 'ok' if pong else 'error'
    except Exception:
        logger.exception('health check failed: redis')
        return 'error'


async def check_rabbitmq(request: Request) -> str:
    conn = request.app.state.rabbitmq

    async def ping() -> None:
        if conn.is_closed:
            raise RuntimeError('RabbitMQ connection is closed')
        async with conn.channel():
            pass

    try:
        await asyncio.wait_for(ping(), timeout=CHECK_TIMEOUT_SEC)
        return 'ok'
    except Exception:
        logger.exception('health check failed: rabbitmq')
        return 'error'


@health_router.get('/health')
async def get_health(request: Request, response: Response):
    postgres_status, redis_status, rabbitmq_status = await asyncio.gather(
        check_postgres(request),
        check_redis(request),
        check_rabbitmq(request),
    )

    dependencies = {
        'postgres': postgres_status,    
        'redis': redis_status,
        'rabbitmq': rabbitmq_status,
    }

    if any(val != 'ok' for val in dependencies.values()):
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return {'status': 'error', 'dependencies': dependencies}

    response.status_code = status.HTTP_200_OK
    return {'status': 'ok', 'dependencies': dependencies}

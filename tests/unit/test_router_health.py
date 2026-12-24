import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from fastapi import Response

from app.routers.health import check_postgres, check_rabbitmq, check_redis, get_health


@pytest.mark.asyncio
async def test_check_postgres_ok():
    request = AsyncMock()
    conn = AsyncMock()
    conn_ctx = AsyncMock()
    conn_ctx.__aenter__.return_value = conn
    request.app.state.engine.connect = MagicMock(return_value=conn_ctx)

    result = await check_postgres(request)

    assert result == 'ok'
    request.app.state.engine.connect.assert_called_once()
    conn_ctx.__aenter__.assert_awaited_once()
    conn.execute.assert_awaited_once()


@pytest.mark.asyncio
async def test_check_postgres_except():
    request = AsyncMock()
    request.app.state.engine.connect = MagicMock(
        side_effect=RuntimeError('Postgres down')
    )

    result = await check_postgres(request)

    assert result == 'error'
    request.app.state.engine.connect.assert_called_once()


@pytest.mark.asyncio
async def test_check_redis_ok():
    request = AsyncMock()
    request.app.state.redis.ping.return_value = True

    result = await check_redis(request)

    assert result == 'ok'
    request.app.state.redis.ping.assert_awaited_once()


@pytest.mark.asyncio
async def test_check_redis_error():
    request = AsyncMock()
    request.app.state.redis.ping.return_value = False

    result = await check_redis(request)

    assert result == 'error'
    request.app.state.redis.ping.assert_awaited_once()


@pytest.mark.asyncio
async def test_check_redis_except():
    request = AsyncMock()
    request.app.state.redis.ping.side_effect = RuntimeError('Redis down')

    result = await check_redis(request)

    assert result == 'error'
    request.app.state.redis.ping.assert_awaited_once()


@pytest.mark.asyncio
async def test_check_rabbitmq_ok():
    request = AsyncMock()
    request.app.state.rabbitmq.is_closed = False

    channel_ctx = AsyncMock()
    request.app.state.rabbitmq.channel = MagicMock(return_value=channel_ctx)

    result = await check_rabbitmq(request)

    assert result == 'ok'
    request.app.state.rabbitmq.channel.assert_called_once()
    channel_ctx.__aenter__.assert_awaited_once()


@pytest.mark.asyncio
async def test_check_rabbitmq_is_closed():
    request = AsyncMock()
    request.app.state.rabbitmq.is_closed = True

    result = await check_rabbitmq(request)

    assert result == 'error'
    request.app.state.rabbitmq.channel.assert_not_called()


@pytest.mark.asyncio
async def test_check_rabbitmq_except():
    request = AsyncMock()
    request.app.state.rabbitmq.is_closed = False
    request.app.state.rabbitmq.channel = MagicMock(
        side_effect=RuntimeError('RabbitMQ down')
    )

    result = await check_rabbitmq(request)

    assert result == 'error'
    request.app.state.rabbitmq.channel.assert_called_once()


@pytest.mark.parametrize(
    'postgres_status, redis_status, rabbitmq_status, http_expected, status_expected',
    [
        ('ok', 'ok', 'ok', 200, 'ok'),
        ('error', 'ok', 'ok', 503, 'error'),
        ('ok', 'error', 'ok', 503, 'error'),
        ('ok', 'ok', 'error', 503, 'error'),
    ]
)
@pytest.mark.asyncio
async def test_check_get_health(
        postgres_status,
        redis_status,
        rabbitmq_status,
        http_expected,
        status_expected
):
    with (
        patch(
            'app.routers.health.check_postgres',
            new=AsyncMock(return_value=postgres_status)
        ),
        patch(
            'app.routers.health.check_redis',
            new=AsyncMock(return_value=redis_status)
        ),
        patch(
            'app.routers.health.check_rabbitmq',
            new=AsyncMock(return_value=rabbitmq_status)
        )
    ):
        response = Response()
        request = AsyncMock()

        result = await get_health(request, response)

        assert response.status_code == http_expected
        assert result == {
            'status': status_expected,
            'dependencies': {
                'postgres': postgres_status,
                'redis': redis_status,
                'rabbitmq': rabbitmq_status,
            },
        }

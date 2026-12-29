import pytest
from fastapi.testclient import TestClient
from unittest.mock import AsyncMock

from app.main import create_app
from app.core.db import get_session


@pytest.fixture
def client():
    return TestClient(create_app())


@pytest.fixture
def unit_client():
    async def override_get_session():
        yield AsyncMock()
    app = create_app()
    app.dependency_overrides[get_session] = override_get_session
    return TestClient(app)

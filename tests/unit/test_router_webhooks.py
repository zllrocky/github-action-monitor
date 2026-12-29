from unittest.mock import AsyncMock, patch, ANY

import pytest
from pydantic import ValidationError
from fastapi.testclient import TestClient


@pytest.fixture
def signature_mock():
    with patch(
        'app.routers.webhooks.is_valid_signature',
        return_value=True,
    ) as mock:
        yield mock


@pytest.fixture
def process_webhook_mock():
    with patch(
        'app.routers.webhooks.process_github_webhook',
        AsyncMock(return_value=202),
    ) as mock:
        yield mock


def test_github_webhook_success(
        unit_client: TestClient,
        signature_mock,
        process_webhook_mock
):
    raw_body = b'{"a": 1}'
    response = unit_client.post(
        '/webhooks/github',
        headers={
            'X-GitHub-Event': 'workflow_run',
            'X-GitHub-Delivery': 'delivery-123',
            'X-Hub-Signature-256': 'sha256=test',
        },
        content=raw_body,
    )
    assert response.status_code == 202
    signature_mock.assert_called_once_with(raw_body, ANY, 'sha256=test')
    process_webhook_mock.assert_awaited_once_with(
        session=ANY,
        event_type='workflow_run',
        delivery_id='delivery-123',
        raw_payload={'a': 1},
    )


def test_github_webhook_invalid_signature(
        unit_client: TestClient,
        signature_mock,
        process_webhook_mock
):
    signature_mock.return_value = False
    response = unit_client.post(
        '/webhooks/github',
        json={'a': 1},
    )
    assert response.status_code == 401
    assert response.json() == {'detail': 'Invalid signature'}
    signature_mock.assert_called_once()
    process_webhook_mock.assert_not_awaited()


def test_github_webhook_ping(
        unit_client: TestClient,
        signature_mock,
        process_webhook_mock
):
    response = unit_client.post(
        '/webhooks/github',
        headers={'X-GitHub-Event': 'ping'},
        json={'a': 1},
    )
    assert response.status_code == 200
    signature_mock.assert_called_once()
    process_webhook_mock.assert_not_awaited()


def test_github_webhook_invalid_json(
        unit_client: TestClient,
        signature_mock,
        process_webhook_mock
):
    response = unit_client.post(
        '/webhooks/github',
        headers={'X-GitHub-Event': 'workflow_run'},
        content=b'{not-json',
    )
    assert response.status_code == 400
    assert response.json() == {'detail': 'Invalid JSON payload'}
    signature_mock.assert_called_once()
    process_webhook_mock.assert_not_awaited()


def test_github_webhook_invalid_json_not_dict(
        unit_client: TestClient,
        signature_mock,
        process_webhook_mock
):
    response = unit_client.post(
        '/webhooks/github',
        headers={'X-GitHub-Event': 'workflow_run'},
        json=[1, 2],
    )
    assert response.status_code == 400
    assert response.json() == {'detail': 'Invalid payload structure'}
    signature_mock.assert_called_once()
    process_webhook_mock.assert_not_awaited()


def test_github_webhook_not_github_delivery_id(
        unit_client: TestClient,
        signature_mock,
        process_webhook_mock,
):
    response = unit_client.post(
        '/webhooks/github',
        headers={'X-GitHub-Event': 'workflow_run'},
        json={'a': 1},
    )
    assert response.status_code == 400
    assert response.json() == {'detail': 'Missing delivery ID'}
    signature_mock.assert_called_once()
    process_webhook_mock.assert_not_awaited()


def test_github_webhook_validation_error(
        unit_client: TestClient,
        signature_mock,
        process_webhook_mock
):
    process_webhook_mock.side_effect = ValidationError.from_exception_data(
        'workflow_run', []
    )
    response = unit_client.post(
        '/webhooks/github',
        headers={
            'X-GitHub-Event': 'workflow_run',
            'X-GitHub-Delivery': 'delivery-123'
        },
        json={'a': 1},
    )
    assert response.status_code == 400
    assert response.json() == {'detail': 'Invalid workflow_run payload'}
    signature_mock.assert_called_once()
    process_webhook_mock.assert_awaited_once_with(
        session=ANY,
        event_type='workflow_run',
        delivery_id='delivery-123',
        raw_payload={'a': 1},
    )

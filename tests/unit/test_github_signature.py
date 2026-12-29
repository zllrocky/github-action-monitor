import hashlib
import hmac
import pytest

from app.security.github_signature import is_valid_signature


def hash_signature(raw_body: bytes, secret: str) -> str:
    mac = hmac.new(
        key=secret.encode('utf-8'),
        msg=raw_body,
        digestmod=hashlib.sha256,
    )
    signature_header = f'sha256={mac.hexdigest()}'

    return signature_header


def test_is_valid_signature():
    raw_body = b'{"test": "push"}'
    secret = 'test_secret'

    signature_header = hash_signature(raw_body, secret)

    result = is_valid_signature(raw_body, secret, signature_header)

    assert result is True


@pytest.mark.parametrize(
    'signature_header',
    [None, '', 'sha1=', 'sha256=fake_header']
)
def test_header(signature_header):
    result = is_valid_signature(b'{"test": "push"}', 'test_secret', signature_header)
    assert result is False


def test_secret_signature():
    raw_body = b'{"test": "True"}'
    secret = 'test_secret'
    signature_header = hash_signature(raw_body, secret)

    result = is_valid_signature(raw_body, 'secret', signature_header)

    assert result is False


def test_raw_body_signature():
    raw_body = b'{"test": "True"}'
    secret = 'test_secret'
    signature_header = hash_signature(raw_body, secret)

    result = is_valid_signature(b'{"test": "False"}', secret, signature_header)

    assert result is False

import hashlib
import hmac


def is_valid_signature(
        raw_body: bytes, secret: str,
        signature_header: str | None
) -> bool:
    if not signature_header or not signature_header.startswith('sha256='):
        return False

    mac = hmac.new(
        key=secret.encode('utf-8'),
        msg=raw_body,
        digestmod=hashlib.sha256,
    )
    expected_signature = f'sha256={mac.hexdigest()}'
    return hmac.compare_digest(
        expected_signature.encode('utf-8'),
        signature_header.encode('utf-8')
    )

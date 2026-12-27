import json
import logging

from fastapi import APIRouter, Request, Response, HTTPException, Depends, Header
from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.webhooks import process_github_webhook
from app.core.db import get_session
from app.core.config import get_settings
from app.security.github_signature import is_valid_signature

logger = logging.getLogger(__name__)
webhooks_router = APIRouter(prefix="/webhooks", tags=["webhooks"])
settings = get_settings()


@webhooks_router.post('/github')
async def github_webhook(
        request: Request,
        x_hub_signature_256: str | None = Header(default=None),
        x_github_event: str | None = Header(default=None),
        x_github_delivery: str | None = Header(default=None),
        session: AsyncSession = Depends(get_session),
) -> Response:

    raw_body = await request.body()
    if not is_valid_signature(
            raw_body, settings.GITHUB_WEBHOOK_SECRET, x_hub_signature_256
    ):
        logger.warning('Invalid signature for delivery_id=%s',
                       x_github_delivery)
        raise HTTPException(status_code=401, detail="Invalid signature")

    if x_github_event == 'ping':
        logger.info(
            'GitHub ping received: delivery_id=%s', x_github_delivery
        )
        return Response(status_code=200)

    try:
        payload = json.loads(raw_body)
    except json.JSONDecodeError:
        logger.warning(
            'Invalid JSON payload for delivery_id=%s', x_github_delivery
        )
        raise HTTPException(status_code=400, detail="Invalid JSON payload")

    if not isinstance(payload, dict):
        logger.warning('Invalid payload structure')
        raise HTTPException(status_code=400, detail="Invalid payload structure")

    if not x_github_delivery:
        logger.warning('Missing delivery_id')
        raise HTTPException(status_code=400,
                            detail="Missing delivery ID")

    logger.info('Webhook accepted: event=%s, delivery_id=%s', x_github_event,
                x_github_delivery)

    try:
        status_code = await process_github_webhook(
            session=session,
            event_type=x_github_event,
            delivery_id=x_github_delivery,
            raw_payload=payload,
        )
    except ValidationError:
        logger.info(
            'Invalid workflow_run payload for delivery_id=%s',
            x_github_delivery,
        )
        raise HTTPException(status_code=400, detail="Invalid workflow_run payload")

    return Response(status_code=status_code)

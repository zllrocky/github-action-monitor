import logging

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.deliveries import WebhookDelivery, WorkflowRun, WebhookDeliveryStatus
from app.schemas.webhooks import WorkflowRunPayload

logger = logging.getLogger(__name__)


async def process_github_webhook(
    session: AsyncSession,
    event_type: str | None,
    delivery_id: str,
    raw_payload: dict,
) -> int:
    is_target_event = (
        event_type == 'workflow_run'
        and raw_payload.get('action') == 'completed'
    )

    if not is_target_event:
        async with session.begin():
            existing = await session.scalar(
                select(WebhookDelivery).where(WebhookDelivery.delivery_id == delivery_id)
            )
            if not existing:
                session.add(
                    WebhookDelivery(
                        delivery_id=delivery_id,
                        payload=raw_payload,
                        status=WebhookDeliveryStatus.IGNORED,
                    )
                )
        logger.info(
            'Webhook ignored: event=%s, action=%s, delivery_id=%s',
            event_type,
            raw_payload.get('action'),
            delivery_id,
        )
        return 202

    parsed = WorkflowRunPayload.model_validate(raw_payload)

    async with session.begin():
        existing_delivery = await session.scalar(
            select(WebhookDelivery).where(WebhookDelivery.delivery_id == delivery_id)
        )
        if existing_delivery:
            logger.info(
                'Duplicate delivery skipped: delivery_id=%s',
                delivery_id
            )
            return 200

        delivery = WebhookDelivery(
            delivery_id=delivery_id,
            payload=raw_payload,
            status=WebhookDeliveryStatus.ACCEPTED,
        )
        workflow_run = WorkflowRun(
            repository=parsed.repository.full_name,
            run_number=parsed.workflow_run.run_number,
            workflow_name=parsed.workflow_run.name,
            branch=parsed.workflow_run.head_branch or 'unknown',
            commit_sha=parsed.workflow_run.head_sha,
            status=parsed.workflow_run.conclusion,
            http_url=parsed.workflow_run.html_url,
        )
        session.add_all([delivery, workflow_run])
    logger.info(
        'Workflow run saved: repo=%s, run_number=%s, delivery_id=%s',
        parsed.repository.full_name,
        parsed.workflow_run.run_number,
        delivery_id,
    )
    return 200
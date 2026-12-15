import logging

from sqlalchemy.ext.asyncio import AsyncSession

from app.dao.deliveries import insert_delivery, upsert_workflow_run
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

    is_inserted = await insert_delivery(session, delivery_id, raw_payload)
    if not is_inserted:
        return 200

    if not is_target_event:
        logger.info(
            'Webhook ignored: event=%s, action=%s, delivery_id=%s',
            event_type,
            raw_payload.get('action'),
            delivery_id,
        )
        return 200

    parsed = WorkflowRunPayload.model_validate(raw_payload)

    run = parsed.workflow_run

    await upsert_workflow_run(
        session,
        repository=parsed.repository.full_name,
        run_number=run.run_number,
        workflow_name=run.name,
        workflow_path=run.path,
        branch=run.head_branch,
        commit_sha=run.head_sha,
        status=run.conclusion,
        http_url=run.html_url,
    )
    logger.info(
        'workflow run saved repo=%s run_number=%s delivery_id=%s',
        parsed.repository.full_name,
        run.run_number,
        delivery_id,
    )
    return 202

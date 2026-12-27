from typing import Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.dialects.postgresql import insert

from app.models.deliveries import (
    WebhookDelivery,
    WebhookDeliveryStatus,
    WorkflowRun,
    WorkflowRunConclusion,
)


async def insert_delivery(
        session: AsyncSession,
        delivery_id: str,
        payload: dict[str, Any],
        status: WebhookDeliveryStatus,
) -> bool:
    query = (
        insert(WebhookDelivery)
        .values(delivery_id=delivery_id, payload=payload, status=status)
        .on_conflict_do_nothing(index_elements=["delivery_id"])
    ).returning(WebhookDelivery.id)

    result = await session.execute(query)
    return result.scalar_one_or_none() is not None


async def upsert_workflow_run(
        session: AsyncSession,
        repository: str,
        run_number: int,
        workflow_name: str,
        branch: str | None,
        commit_sha: str,
        status: WorkflowRunConclusion | None,
        http_url: str,
        workflow_path: str,
) -> None:
    stmt = insert(WorkflowRun).values(
        repository=repository,
        run_number=run_number,
        workflow_name=workflow_name,
        branch=branch,
        commit_sha=commit_sha,
        status=status,
        http_url=http_url,
        workflow_path=workflow_path,
    )
    query = stmt.on_conflict_do_update(
        index_elements=['repository', 'workflow_path', 'run_number'],
        set_={
            'workflow_name': stmt.excluded.workflow_name,
            'branch': stmt.excluded.branch,
            'commit_sha': stmt.excluded.commit_sha,
            'status': stmt.excluded.status,
            'http_url': stmt.excluded.http_url,
        },
    )
    await session.execute(query)

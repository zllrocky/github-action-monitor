from datetime import datetime
from enum import StrEnum
from typing import Any
from sqlalchemy import DateTime, func, UniqueConstraint, ForeignKey, String, Enum
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.dialects.postgresql import JSONB

from app.core.db import Base


class WorkflowRunConclusion(StrEnum):
    SUCCESS = 'success'
    FAILURE = 'failure'
    CANCELLED = 'cancelled'
    SKIPPED = 'skipped'
    TIMED_OUT = 'timed_out'
    NEUTRAL = 'neutral'
    ACTION_REQUIRED = 'action_required'
    STALE = 'stale'
    STARTUP_FAILURE = 'startup_failure'


class WebhookDeliveryStatus(StrEnum):
    ACCEPTED = 'accepted'
    IGNORED = 'ignored'
    QUEUED = 'queued'
    DONE = 'done'
    FAILED = 'failed'


class JiraLinkStatus(StrEnum):
    OPEN = 'open'
    CLOSED = 'closed'


class DeliveryStepStatus(StrEnum):
    PENDING = 'pending'
    SENT = 'sent'
    FAILED = 'failed'


class DeliveryChannel(StrEnum):
    TELEGRAM = "telegram"
    JIRA = "jira"


def pg_enum(enum_cls: type[StrEnum]) -> Enum:
    return Enum(
        enum_cls,
        native_enum=False,
        length=32,
        create_constraint=True,
        values_callable=lambda obj: [item.value for item in obj],
    )


def enum_column(enum_cls: type[StrEnum], default: StrEnum):
    return mapped_column(
        pg_enum(enum_cls),
        default=default,
        server_default=default.value,
    )


class WebhookDelivery(Base):
    __tablename__ = 'webhook_deliveries'

    id: Mapped[int] = mapped_column(primary_key=True)
    delivery_id: Mapped[str] = mapped_column(String(64), unique=True)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB)
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True),
                                                  server_default=func.now())

    status: Mapped[WebhookDeliveryStatus] = enum_column(
        WebhookDeliveryStatus,
        WebhookDeliveryStatus.ACCEPTED,
    )


class WorkflowRun(Base):
    __tablename__ = 'workflow_runs'

    id: Mapped[int] = mapped_column(primary_key=True)
    repository: Mapped[str] = mapped_column(String(255))
    run_number: Mapped[int]
    workflow_name: Mapped[str] = mapped_column(String(255))
    workflow_path: Mapped[str] = mapped_column(String(255))
    branch: Mapped[str | None] = mapped_column(String(255))
    commit_sha: Mapped[str] = mapped_column(String(64))
    status: Mapped[WorkflowRunConclusion | None] = mapped_column(
        pg_enum(WorkflowRunConclusion)
    )
    http_url: Mapped[str] = mapped_column(String(512))

    __table_args__ = (
        UniqueConstraint(
            'repository',
            'workflow_path',
            'run_number',
            name='unique_repo_run_number',
        ),
    )


class JiraLink(Base):
    __tablename__ = 'jira_links'

    id: Mapped[int] = mapped_column(primary_key=True)
    repository: Mapped[str] = mapped_column(String(255))
    workflow_name: Mapped[str] = mapped_column(String(255))
    commit_sha: Mapped[str] = mapped_column(String(64))
    __table_args__ = (UniqueConstraint('repository',
                                       'workflow_name',
                                       'commit_sha',
                                       name='unique_repo_flowname_sha'),
                      )
    key_jira: Mapped[str] = mapped_column(String(32))
    status: Mapped[JiraLinkStatus] = enum_column(
        JiraLinkStatus,
        JiraLinkStatus.OPEN
    )


class DeliveryStep(Base):
    __tablename__ = 'delivery_steps'

    id: Mapped[int] = mapped_column(primary_key=True)
    workflow_run_id: Mapped[int] = mapped_column(
        ForeignKey('workflow_runs.id', ondelete='CASCADE'),
    )
    channel: Mapped[DeliveryChannel] = mapped_column(pg_enum(DeliveryChannel))
    __table_args__ = (UniqueConstraint('workflow_run_id',
                                       'channel',
                                       name='unique_launch_channel'),
                      )
    status: Mapped[DeliveryStepStatus] = enum_column(
        DeliveryStepStatus,
        DeliveryStepStatus.PENDING)
    attempt_counter: Mapped[int] = mapped_column(
        default=0,
        server_default='0',
    )
    last_error_txt: Mapped[str | None]

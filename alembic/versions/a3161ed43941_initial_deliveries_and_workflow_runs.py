"""initial deliveries and workflow_runs

Revision ID: a3161ed43941
Revises:
Create Date: 2026-12-15 10:22:11.101364

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = 'a3161ed43941'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        'jira_links',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('repository', sa.String(length=255), nullable=False),
        sa.Column('workflow_name', sa.String(length=255), nullable=False),
        sa.Column('commit_sha', sa.String(length=64), nullable=False),
        sa.Column('key_jira', sa.String(length=32), nullable=False),
        sa.Column(
            'status',
            sa.Enum(
                'open',
                'closed',
                name='jiralinkstatus',
                native_enum=False,
                create_constraint=True,
                length=32,
            ),
            server_default='open',
            nullable=False,
        ),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint(
            'repository',
            'workflow_name',
            'commit_sha',
            name='unique_repo_flowname_sha',
        ),
    )
    op.create_table(
        'webhook_deliveries',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('delivery_id', sa.String(length=64), nullable=False),
        sa.Column(
            'payload',
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
        ),
        sa.Column(
            'received_at',
            sa.DateTime(timezone=True),
            server_default=sa.text('now()'),
            nullable=False,
        ),
        sa.Column(
            'status',
            sa.Enum(
                'accepted',
                'ignored',
                'queued',
                'done',
                'failed',
                name='webhookdeliverystatus',
                native_enum=False,
                create_constraint=True,
                length=32,
            ),
            server_default='accepted',
            nullable=False,
        ),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('delivery_id'),
    )
    op.create_table(
        'workflow_runs',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('repository', sa.String(length=255), nullable=False),
        sa.Column('run_number', sa.Integer(), nullable=False),
        sa.Column('workflow_name', sa.String(length=255), nullable=False),
        sa.Column('workflow_path', sa.String(length=255), nullable=False),
        sa.Column('branch', sa.String(length=255), nullable=True),
        sa.Column('commit_sha', sa.String(length=64), nullable=False),
        sa.Column(
            'status',
            sa.Enum(
                'success',
                'failure',
                'cancelled',
                'skipped',
                'timed_out',
                'neutral',
                'action_required',
                'stale',
                'startup_failure',
                name='workflowrunconclusion',
                native_enum=False,
                create_constraint=True,
                length=32,
            ),
            nullable=True,
        ),
        sa.Column('http_url', sa.String(length=512), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint(
            'repository',
            'workflow_path',
            'run_number',
            name='unique_repo_run_number',
        ),
    )
    op.create_table(
        'delivery_steps',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('workflow_run_id', sa.Integer(), nullable=False),
        sa.Column(
            'channel',
            sa.Enum(
                'telegram',
                'jira',
                name='deliverychannel',
                native_enum=False,
                create_constraint=True,
                length=32,
            ),
            nullable=False,
        ),
        sa.Column(
            'status',
            sa.Enum(
                'pending',
                'sent',
                'failed',
                name='deliverystepstatus',
                native_enum=False,
                create_constraint=True,
                length=32,
            ),
            server_default='pending',
            nullable=False,
        ),
        sa.Column(
            'attempt_counter',
            sa.Integer(),
            server_default='0',
            nullable=False,
        ),
        sa.Column('last_error_txt', sa.String(), nullable=True),
        sa.ForeignKeyConstraint(
            ['workflow_run_id'],
            ['workflow_runs.id'],
            ondelete='CASCADE',
        ),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint(
            'workflow_run_id',
            'channel',
            name='unique_launch_channel',
        ),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table('delivery_steps')
    op.drop_table('workflow_runs')
    op.drop_table('webhook_deliveries')
    op.drop_table('jira_links')

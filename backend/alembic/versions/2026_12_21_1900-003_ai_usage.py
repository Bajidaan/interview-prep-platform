"""AI usage: one row per job given to the AI, for usage limits

Revision ID: 003
Revises: 002
Create Date: 2026-12-21 19:00:00

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '003'
down_revision: str | None = '002'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        'ai_usage',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('job', sa.String(length=20), nullable=False),
        sa.Column('failed', sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='SET NULL'),
    )
    op.create_index('ix_ai_usage_job_created', 'ai_usage', ['job', 'created_at'])
    op.create_index('ix_ai_usage_user_created', 'ai_usage', ['user_id', 'created_at'])


def downgrade() -> None:
    op.drop_table('ai_usage')

"""Tailored questions: job description on interviews, owner interview on questions

Revision ID: 002
Revises: 001
Create Date: 2026-12-21 16:00:00

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '002'
down_revision: Union[str, None] = '001'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('interviews', sa.Column('job_description', sa.Text(), nullable=True))
    op.add_column('questions', sa.Column('interview_id', postgresql.UUID(as_uuid=True), nullable=True))
    op.create_index('ix_questions_interview_id', 'questions', ['interview_id'])
    op.create_foreign_key(
        'fk_questions_interview_id', 'questions', 'interviews',
        ['interview_id'], ['id'], ondelete='CASCADE',
    )


def downgrade() -> None:
    # Tailored questions are private, so they must not become part of the shared bank
    op.execute(
        "DELETE FROM responses WHERE question_id IN "
        "(SELECT id FROM questions WHERE interview_id IS NOT NULL)"
    )
    op.execute("DELETE FROM questions WHERE interview_id IS NOT NULL")
    op.drop_constraint('fk_questions_interview_id', 'questions', type_='foreignkey')
    op.drop_index('ix_questions_interview_id', table_name='questions')
    op.drop_column('questions', 'interview_id')
    op.drop_column('interviews', 'job_description')

"""add holidays table

Revision ID: c9d8e7f6a5b4
Revises: a1b2c3d4e5f6
Create Date: 2026-09-17

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = 'c9d8e7f6a5b4'
down_revision: Union[str, None] = 'a1b2c3d4e5f6'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS attendance")
    op.create_table(
        'holidays',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('date', sa.Date(), nullable=False, index=True),
        sa.Column('title', sa.String(length=100), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('program_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('program.programs.id', ondelete='SET NULL'), nullable=True, index=True),
        sa.Column('is_recurring', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('created_date', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('modified_date', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('modified_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('is_active', sa.Boolean(), server_default='true', nullable=False),
        sa.Column('is_deleted', sa.Boolean(), server_default='false', nullable=False),
        sa.Column('deleted_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('deleted_date', sa.DateTime(timezone=True), nullable=True),
        schema='attendance'
    )
    # Indexes for date/program_id are auto-created via column index=True; no manual create_index needed
    # Unique per date+program scope (null program = institute-wide)
    # We enforce via unique index on (date, COALESCE(program_id,'00000000-0000-0000-0000-000000000000')) - simpler: create unique index with coalesce
    op.execute("""
        CREATE UNIQUE INDEX uq_holiday_date_program ON attendance.holidays (date, COALESCE(program_id, '00000000-0000-0000-0000-000000000000'))
        WHERE is_deleted = false;
    """)


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS attendance.uq_holiday_date_program;")
    op.drop_table('holidays', schema='attendance')

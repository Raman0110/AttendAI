"""add leave_requests and is_excused

Revision ID: 9f8a1b2c3d4e
Revises: d6049284c30d
Create Date: 2026-09-06

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = '9f8a1b2c3d4e'
down_revision: Union[str, None] = 'd6049284c30d'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

def upgrade() -> None:
    # Ensure schema attendance exists (for leave_requests)
    op.execute("CREATE SCHEMA IF NOT EXISTS attendance")
    # Add is_excused to attendance_records
    op.add_column('attendance_records', sa.Column('is_excused', sa.Boolean(), nullable=False, server_default='false'), schema='attendance')
    # Create leave_requests table
    op.create_table(
        'leave_requests',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('student_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('auth.users.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('program_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('program.programs.id', ondelete='CASCADE'), nullable=False),
        sa.Column('semester_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('semester.semesters.id', ondelete='CASCADE'), nullable=False),
        sa.Column('subject_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('program.subjects.id', ondelete='CASCADE'), nullable=False),
        sa.Column('start_date', sa.Date(), nullable=False),
        sa.Column('end_date', sa.Date(), nullable=False),
        sa.Column('leave_type', sa.String(20), nullable=False),
        sa.Column('reason', sa.Text(), nullable=True),
        sa.Column('status', sa.String(20), nullable=False, server_default='pending'),
        sa.Column('reviewed_by', postgresql.UUID(as_uuid=True), sa.ForeignKey('auth.users.id', ondelete='SET NULL'), nullable=True),
        sa.Column('reviewed_at', sa.Date(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'),
        schema='attendance'
    )
    op.create_check_constraint('ck_leave_dates', 'leave_requests', 'start_date <= end_date', schema='attendance')
    op.create_index('ix_leave_student', 'leave_requests', ['student_id'], schema='attendance')
    op.create_index('ix_leave_status', 'leave_requests', ['status'], schema='attendance')

def downgrade() -> None:
    op.drop_table('leave_requests', schema='attendance')
    op.drop_column('attendance_records', 'is_excused', schema='attendance')

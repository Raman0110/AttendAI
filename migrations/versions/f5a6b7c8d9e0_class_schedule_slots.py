"""weekly class schedule slots

Revision ID: f5a6b7c8d9e0
Revises: e4f5a6b7c8d9
Create Date: 2026-09-20

Recurring weekly timetable (Mon-Sun time slots), admin-managed.
Teachers/students get read views of their own classes.
No backfill: timetable is new data going forward.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision: str = 'f5a6b7c8d9e0'
down_revision: Union[str, None] = 'e4f5a6b7c8d9'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS attendance")
    op.create_table(
        'class_schedule_slots',
        sa.Column('program_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('semester_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('subject_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('teacher_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('day_of_week', sa.Integer(), nullable=False),
        sa.Column('start_time', sa.Time(), nullable=False),
        sa.Column('end_time', sa.Time(), nullable=False),
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('created_date', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('modified_date', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('modified_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('is_active', sa.Boolean(), server_default='true', nullable=False),
        sa.Column('is_deleted', sa.Boolean(), server_default='false', nullable=False),
        sa.Column('deleted_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('deleted_date', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['program_id'], ['program.programs.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['semester_id'], ['semester.semesters.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['subject_id'], ['program.subjects.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['teacher_id'], ['auth.users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.CheckConstraint('day_of_week >= 0 AND day_of_week <= 6', name='ck_slot_day_range'),
        sa.CheckConstraint('start_time < end_time', name='ck_slot_time_order'),
        schema='attendance',
    )
    op.create_index('ix_attendance_slots_id', 'class_schedule_slots', ['id'], unique=False, schema='attendance')
    op.create_index('ix_attendance_slots_program_id', 'class_schedule_slots', ['program_id'], unique=False, schema='attendance')
    op.create_index('ix_attendance_slots_teacher_id', 'class_schedule_slots', ['teacher_id'], unique=False, schema='attendance')
    op.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS uq_slot_start_active "
        "ON attendance.class_schedule_slots (program_id, semester_id, day_of_week, start_time) "
        "WHERE is_deleted = false"
    )


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS attendance.uq_slot_start_active")
    op.drop_index('ix_attendance_slots_teacher_id', table_name='class_schedule_slots', schema='attendance')
    op.drop_index('ix_attendance_slots_program_id', table_name='class_schedule_slots', schema='attendance')
    op.drop_index('ix_attendance_slots_id', table_name='class_schedule_slots', schema='attendance')
    op.drop_table('class_schedule_slots', schema='attendance')

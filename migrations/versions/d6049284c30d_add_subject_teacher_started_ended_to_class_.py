"""add_subject_id_teacher_id_started_at_ended_at_to_class_sessions

Revision ID: d6049284c30d
Revises: 47a1932ddc80
Create Date: 2026-07-11 01:25:00.000000

"""
from typing import Sequence, Union
from datetime import datetime

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = 'd6049284c30d'
down_revision: Union[str, None] = '47a1932ddc80'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Add columns as nullable first
    op.add_column('class_sessions', sa.Column('subject_id', postgresql.UUID(as_uuid=True), nullable=True), schema='attendance')
    op.add_column('class_sessions', sa.Column('teacher_id', postgresql.UUID(as_uuid=True), nullable=True), schema='attendance')
    op.add_column('class_sessions', sa.Column('started_at', sa.DateTime(), nullable=True), schema='attendance')
    op.add_column('class_sessions', sa.Column('ended_at', sa.DateTime(), nullable=True), schema='attendance')

    # Backfill existing rows with default references (best-effort; skip if lookup tables empty to avoid NULL violations on fresh DB)
    op.execute("""
        UPDATE attendance.class_sessions
        SET subject_id = (SELECT id FROM program.subjects LIMIT 1),
            teacher_id = (SELECT id FROM auth.users LIMIT 1),
            started_at = created_at
        WHERE (SELECT COUNT(*) FROM program.subjects) > 0
          AND (SELECT COUNT(*) FROM auth.users) > 0
    """)
    op.execute("""
        UPDATE attendance.class_sessions
        SET started_at = created_at
        WHERE started_at IS NULL AND created_at IS NOT NULL
    """)

    # Only enforce NOT NULL if backfill succeeded; otherwise keep nullable to avoid failing on fresh/empty DB
    # Use DO block to conditionally alter
    op.execute("""
        DO $$
        BEGIN
            IF NOT EXISTS (SELECT 1 FROM attendance.class_sessions WHERE subject_id IS NULL) THEN
                ALTER TABLE attendance.class_sessions ALTER COLUMN subject_id SET NOT NULL;
            END IF;
            IF NOT EXISTS (SELECT 1 FROM attendance.class_sessions WHERE teacher_id IS NULL) THEN
                ALTER TABLE attendance.class_sessions ALTER COLUMN teacher_id SET NOT NULL;
            END IF;
            IF NOT EXISTS (SELECT 1 FROM attendance.class_sessions WHERE started_at IS NULL) THEN
                ALTER TABLE attendance.class_sessions ALTER COLUMN started_at SET NOT NULL;
            END IF;
        END $$;
    """)

    # Drop old unique constraint
    op.drop_constraint('uq_class_session_date', 'class_sessions', schema='attendance')

    # Add new unique constraint
    op.create_unique_constraint('uq_class_session_date', 'class_sessions', ['program_id', 'semester_id', 'subject_id', 'date'], schema='attendance')

    # Add foreign keys
    op.create_foreign_key('fk_class_session_subject', 'class_sessions', 'subjects', ['subject_id'], ['id'], source_schema='attendance', referent_schema='program', ondelete='CASCADE')
    op.create_foreign_key('fk_class_session_teacher', 'class_sessions', 'users', ['teacher_id'], ['id'], source_schema='attendance', referent_schema='auth', ondelete='CASCADE')

    # Create indexes
    op.create_index(op.f('ix_attendance_class_sessions_subject_id'), 'class_sessions', ['subject_id'], unique=False, schema='attendance')
    op.create_index(op.f('ix_attendance_class_sessions_teacher_id'), 'class_sessions', ['teacher_id'], unique=False, schema='attendance')


def downgrade() -> None:
    # Drop indexes
    op.drop_index(op.f('ix_attendance_class_sessions_teacher_id'), table_name='class_sessions', schema='attendance')
    op.drop_index(op.f('ix_attendance_class_sessions_subject_id'), table_name='class_sessions', schema='attendance')

    # Drop foreign keys
    op.drop_constraint('fk_class_session_teacher', 'class_sessions', schema='attendance')
    op.drop_constraint('fk_class_session_subject', 'class_sessions', schema='attendance')

    # Drop new unique constraint
    op.drop_constraint('uq_class_session_date', 'class_sessions', schema='attendance')

    # Restore old unique constraint
    op.create_unique_constraint('uq_class_session_date', 'class_sessions', ['program_id', 'semester_id', 'date'], schema='attendance')

    # Drop columns
    op.drop_column('class_sessions', 'ended_at', schema='attendance')
    op.drop_column('class_sessions', 'started_at', schema='attendance')
    op.drop_column('class_sessions', 'teacher_id', schema='attendance')
    op.drop_column('class_sessions', 'subject_id', schema='attendance')

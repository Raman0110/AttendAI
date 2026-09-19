"""add_subjects_table_and_subject_id_columns

Revision ID: 47a1932ddc80
Revises: 4c0da685671c
Create Date: 2026-07-10 00:58:55.083010

"""
from typing import Sequence, Union
from uuid import uuid4

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '47a1932ddc80'
down_revision: Union[str, None] = '4c0da685671c'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


LEGACY_SUBJECT_ID = str(uuid4())


def upgrade() -> None:
    # 1. Create program.subjects table
    op.create_table('subjects',
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('code', sa.String(length=20), nullable=False),
        sa.Column('description', sa.String(length=255), nullable=True),
        sa.Column('duration', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), server_default='false', nullable=False),
        sa.PrimaryKeyConstraint('id'),
        schema='program'
    )
    op.create_index(op.f('ix_program_subjects_code'), 'subjects', ['code'], unique=True, schema='program')
    op.create_index(op.f('ix_program_subjects_id'), 'subjects', ['id'], unique=False, schema='program')
    op.create_index(op.f('ix_program_subjects_name'), 'subjects', ['name'], unique=True, schema='program')

    # 2. Insert LEGACY subject for backfilling
    op.execute(
        f"INSERT INTO program.subjects (id, name, code, description, duration, created_at, updated_at, is_deleted) "
        f"VALUES ('{LEGACY_SUBJECT_ID}', 'General', 'LEGACY', 'Default subject for legacy records', 0, now(), now(), false)"
    )

    # 3. Add subject_id to attendance_records (nullable first)
    op.add_column('attendance_records', sa.Column('subject_id', sa.UUID(), nullable=True), schema='attendance')

    # 4. Backfill existing records
    op.execute(
        f"UPDATE attendance.attendance_records SET subject_id = '{LEGACY_SUBJECT_ID}' WHERE subject_id IS NULL"
    )

    # 5. Make subject_id NOT NULL
    op.alter_column('attendance_records', 'subject_id', nullable=False, schema='attendance')

    # 6. Drop old unique constraint, add new one
    op.drop_constraint('uq_attendance_user_date', 'attendance_records', schema='attendance', type_='unique')
    op.create_index(op.f('ix_attendance_attendance_records_subject_id'), 'attendance_records', ['subject_id'], unique=False, schema='attendance')
    op.create_unique_constraint('uq_attendance_user_date_subject', 'attendance_records', ['user_id', 'date', 'subject_id'], schema='attendance')
    op.create_foreign_key(None, 'attendance_records', 'subjects', ['subject_id'], ['id'], source_schema='attendance', referent_schema='program', ondelete='CASCADE')

    # 7. Add subject_id to teacher_assignments (nullable first)
    op.add_column('teacher_assignments', sa.Column('subject_id', sa.UUID(), nullable=True), schema='auth')

    # 8. Backfill existing records
    op.execute(
        f"UPDATE auth.teacher_assignments SET subject_id = '{LEGACY_SUBJECT_ID}' WHERE subject_id IS NULL"
    )

    # 9. Make subject_id NOT NULL
    op.alter_column('teacher_assignments', 'subject_id', nullable=False, schema='auth')

    # 10. Drop old unique constraint, add new one
    op.drop_constraint('uq_teacher_program_semester', 'teacher_assignments', schema='auth', type_='unique')
    op.create_index(op.f('ix_auth_teacher_assignments_subject_id'), 'teacher_assignments', ['subject_id'], unique=False, schema='auth')
    op.create_unique_constraint('uq_teacher_program_semester_subject', 'teacher_assignments', ['teacher_id', 'program_id', 'semester_id', 'subject_id'], schema='auth')
    op.create_foreign_key(None, 'teacher_assignments', 'subjects', ['subject_id'], ['id'], source_schema='auth', referent_schema='program')


def downgrade() -> None:
    # teacher_assignments
    op.drop_constraint(None, 'teacher_assignments', schema='auth', type_='foreignkey')
    op.drop_constraint('uq_teacher_program_semester_subject', 'teacher_assignments', schema='auth', type_='unique')
    op.drop_index(op.f('ix_auth_teacher_assignments_subject_id'), table_name='teacher_assignments', schema='auth')
    op.create_unique_constraint('uq_teacher_program_semester', 'teacher_assignments', ['teacher_id', 'program_id', 'semester_id'], schema='auth')
    op.drop_column('teacher_assignments', 'subject_id', schema='auth')

    # attendance_records
    op.drop_constraint(None, 'attendance_records', schema='attendance', type_='foreignkey')
    op.drop_constraint('uq_attendance_user_date_subject', 'attendance_records', schema='attendance', type_='unique')
    op.drop_index(op.f('ix_attendance_attendance_records_subject_id'), table_name='attendance_records', schema='attendance')
    op.create_unique_constraint('uq_attendance_user_date', 'attendance_records', ['user_id', 'date'], schema='attendance')
    op.drop_column('attendance_records', 'subject_id', schema='attendance')

    # subjects table
    op.drop_index(op.f('ix_program_subjects_name'), table_name='subjects', schema='program')
    op.drop_index(op.f('ix_program_subjects_id'), table_name='subjects', schema='program')
    op.drop_index(op.f('ix_program_subjects_code'), table_name='subjects', schema='program')
    op.drop_table('subjects', schema='program')

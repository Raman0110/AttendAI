"""program_semester_subjects curriculum mapping + backfill

Revision ID: d3e4f5a6b7c8
Revises: c2d3e4f5a6b7
Create Date: 2026-09-20

Curriculum hierarchy: program -> semesters -> subjects.
Same subject reusable across programs/semesters (many-to-many).

Backfills mapping from distinct active triples already used in
teacher_assignments and class_sessions so current data keeps working.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision: str = 'd3e4f5a6b7c8'
down_revision: Union[str, None] = 'c2d3e4f5a6b7'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS program")
    op.create_table(
        'program_semester_subjects',
        sa.Column('program_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('semester_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('subject_id', postgresql.UUID(as_uuid=True), nullable=False),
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
        sa.PrimaryKeyConstraint('id'),
        schema='program',
    )
    op.create_index('ix_program_pss_id', 'program_semester_subjects', ['id'], unique=False, schema='program')
    op.create_index('ix_program_pss_program_id', 'program_semester_subjects', ['program_id'], unique=False, schema='program')
    op.create_index('ix_program_pss_semester_id', 'program_semester_subjects', ['semester_id'], unique=False, schema='program')
    op.create_index('ix_program_pss_subject_id', 'program_semester_subjects', ['subject_id'], unique=False, schema='program')
    op.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS uq_pss_triple_active "
        "ON program.program_semester_subjects (program_id, semester_id, subject_id) "
        "WHERE is_deleted = false"
    )
    # Backfill from existing active usage so current assignments/sessions stay valid
    op.execute(
        """
        INSERT INTO program.program_semester_subjects
            (id, program_id, semester_id, subject_id, is_active, is_deleted)
        SELECT gen_random_uuid(), program_id, semester_id, subject_id, true, false
        FROM (
            SELECT program_id, semester_id, subject_id
            FROM auth.teacher_assignments WHERE is_deleted = false
            UNION
            SELECT program_id, semester_id, subject_id
            FROM attendance.class_sessions WHERE is_deleted = false
        ) AS used
        ON CONFLICT DO NOTHING
        """
    )


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS program.uq_pss_triple_active")
    op.drop_index('ix_program_pss_subject_id', table_name='program_semester_subjects', schema='program')
    op.drop_index('ix_program_pss_semester_id', table_name='program_semester_subjects', schema='program')
    op.drop_index('ix_program_pss_program_id', table_name='program_semester_subjects', schema='program')
    op.drop_index('ix_program_pss_id', table_name='program_semester_subjects', schema='program')
    op.drop_table('program_semester_subjects', schema='program')

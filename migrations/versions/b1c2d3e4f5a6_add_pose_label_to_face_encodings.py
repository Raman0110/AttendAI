"""add pose_label to face_encodings

Revision ID: b1c2d3e4f5a6
Revises: f9a8b7c6d5e4
Create Date: 2026-09-19
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = 'b1c2d3e4f5a6'
down_revision: Union[str, None] = 'f9a8b7c6d5e4'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('face_encodings', sa.Column('pose_label', sa.String(length=20), nullable=True), schema='face_encoding')
    op.create_index(op.f('ix_face_encoding_face_encodings_pose_label'), 'face_encodings', ['pose_label'], unique=False, schema='face_encoding')
    # Partial unique index to enforce one of each pose per user where not deleted
    op.execute("""
        CREATE UNIQUE INDEX IF NOT EXISTS uq_user_pose
        ON face_encoding.face_encodings (user_id, pose_label)
        WHERE is_deleted = false AND pose_label IS NOT NULL
    """)


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS face_encoding.uq_user_pose")
    op.drop_index(op.f('ix_face_encoding_face_encodings_pose_label'), table_name='face_encodings', schema='face_encoding')
    op.drop_column('face_encodings', 'pose_label', schema='face_encoding')

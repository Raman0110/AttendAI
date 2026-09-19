"""add audit_logs table

Revision ID: e3f4a5b6c7d8
Revises: d1e2f3a4b5c6
Create Date: 2026-09-17

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = 'e3f4a5b6c7d8'
down_revision: Union[str, None] = 'd1e2f3a4b5c6'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS audit")
    op.create_table(
        'audit_logs',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('actor_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('auth.users.id', ondelete='SET NULL'), nullable=True, index=True),
        sa.Column('actor_name', sa.String(length=100), nullable=True),
        sa.Column('action', sa.String(length=30), nullable=False, index=True),
        sa.Column('entity_type', sa.String(length=50), nullable=False, index=True),
        sa.Column('entity_id', postgresql.UUID(as_uuid=True), nullable=True, index=True),
        sa.Column('before', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('after', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('ip', sa.String(length=45), nullable=True),
        sa.Column('user_agent', sa.String(length=300), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False, index=True),
        schema='audit'
    )
    op.create_index('ix_audit_actor', 'audit_logs', ['actor_id'], schema='audit')
    op.create_index('ix_audit_action', 'audit_logs', ['action'], schema='audit')
    op.create_index('ix_audit_entity', 'audit_logs', ['entity_type'], schema='audit')
    op.create_index('ix_audit_created', 'audit_logs', ['created_at'], schema='audit')


def downgrade() -> None:
    op.drop_table('audit_logs', schema='audit')
    op.execute("DROP SCHEMA IF EXISTS audit CASCADE")

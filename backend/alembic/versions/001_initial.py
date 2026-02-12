"""initial

Revision ID: 001
Revises:
Create Date: 2025-01-01
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = '001'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'peers',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('name', sa.String(100), nullable=False),
        sa.Column('email', sa.String(255), nullable=True),
        sa.Column('public_key', sa.String(255), nullable=False),
        sa.Column('private_key', sa.String(255), nullable=False),
        sa.Column('preshared_key', sa.String(255), nullable=True),
        sa.Column('ip_address', sa.String(50), nullable=False),
        sa.Column('enabled', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('speed_limit_mbps', sa.Float(), nullable=True),
        sa.Column('monthly_quota_gb', sa.Float(), nullable=True),
        sa.Column('total_upload', sa.BigInteger(), nullable=False, server_default='0'),
        sa.Column('total_download', sa.BigInteger(), nullable=False, server_default='0'),
        sa.Column('current_month_upload', sa.BigInteger(), nullable=False, server_default='0'),
        sa.Column('current_month_download', sa.BigInteger(), nullable=False, server_default='0'),
        sa.Column('last_handshake', sa.DateTime(), nullable=True),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('name'),
        sa.UniqueConstraint('public_key'),
        sa.UniqueConstraint('ip_address'),
    )

    op.create_table(
        'traffic_logs',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('peer_id', sa.Integer(), nullable=False),
        sa.Column('upload_bytes', sa.BigInteger(), nullable=False, server_default='0'),
        sa.Column('download_bytes', sa.BigInteger(), nullable=False, server_default='0'),
        sa.Column('recorded_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_traffic_logs_peer_id', 'traffic_logs', ['peer_id'])
    op.create_index('ix_traffic_logs_recorded_at', 'traffic_logs', ['recorded_at'])

    op.create_table(
        'server_settings',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('key', sa.String(100), nullable=False),
        sa.Column('value', sa.Text(), nullable=True),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('key'),
    )


def downgrade() -> None:
    op.drop_table('server_settings')
    op.drop_index('ix_traffic_logs_recorded_at', 'traffic_logs')
    op.drop_index('ix_traffic_logs_peer_id', 'traffic_logs')
    op.drop_table('traffic_logs')
    op.drop_table('peers')

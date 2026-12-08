"""add_owner_id_to_properties_and_tenants

Revision ID: 602c28e93c08
Revises: f770fc35216f
Create Date: 2026-12-09 01:20:11.875581

"""
from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '602c28e93c08'
down_revision: Union[str, None] = 'f770fc35216f'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table('properties') as batch_op:
        batch_op.add_column(sa.Column('owner_id', sa.Integer(), nullable=True))
        batch_op.create_index('ix_properties_owner_id', ['owner_id'], unique=False)
        batch_op.create_foreign_key('fk_properties_owner_id_users', 'users', ['owner_id'], ['id'], ondelete='CASCADE')

    with op.batch_alter_table('tenants') as batch_op:
        batch_op.add_column(sa.Column('owner_id', sa.Integer(), nullable=True))
        batch_op.create_index('ix_tenants_owner_id', ['owner_id'], unique=False)
        batch_op.create_foreign_key('fk_tenants_owner_id_users', 'users', ['owner_id'], ['id'], ondelete='CASCADE')


def downgrade() -> None:
    with op.batch_alter_table('tenants') as batch_op:
        batch_op.drop_constraint('fk_tenants_owner_id_users', type_='foreignkey')
        batch_op.drop_index('ix_tenants_owner_id')
        batch_op.drop_column('owner_id')

    with op.batch_alter_table('properties') as batch_op:
        batch_op.drop_constraint('fk_properties_owner_id_users', type_='foreignkey')
        batch_op.drop_index('ix_properties_owner_id')
        batch_op.drop_column('owner_id')

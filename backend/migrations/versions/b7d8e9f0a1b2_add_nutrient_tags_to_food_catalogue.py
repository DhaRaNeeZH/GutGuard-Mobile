"""add_nutrient_tags_to_food_catalogue

Revision ID: b7d8e9f0a1b2
Revises: 415ea324902b
Create Date: 2026-12-25 13:45:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'b7d8e9f0a1b2'
down_revision = '415ea324902b'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('food_catalogue', schema=None) as batch_op:
        batch_op.add_column(sa.Column('nutrient_tags', sa.String(length=100), nullable=True))


def downgrade():
    with op.batch_alter_table('food_catalogue', schema=None) as batch_op:
        batch_op.drop_column('nutrient_tags')

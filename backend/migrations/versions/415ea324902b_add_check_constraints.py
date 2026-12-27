"""add_check_constraints

Revision ID: 415ea324902b
Revises: 1af716d0fa94
Create Date: 2026-11-04 11:24:56.772372

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '415ea324902b'
down_revision = '1af716d0fa94'
branch_labels = None
depends_on = None


def upgrade():
    is_mysql = op.get_bind().dialect.name == 'mysql'

    with op.batch_alter_table('meal_items', schema=None) as batch_op:
        # MySQL 8.x forbids CHECK constraints referencing columns used in FK
        # referential actions (ON DELETE SET NULL). Mutual exclusivity is
        # enforced by MealItem before_insert/before_update ORM listeners.
        if not is_mysql:
            batch_op.create_check_constraint(
                'chk_meal_item_food_source',
                'NOT (food_id IS NOT NULL AND custom_food_id IS NOT NULL)'
            )
        batch_op.create_check_constraint(
            'chk_meal_item_quantity_positive',
            'quantity > 0'
        )

    with op.batch_alter_table('meals', schema=None) as batch_op:
        batch_op.create_check_constraint(
            'chk_meal_hunger_range',
            'hunger_before IS NULL OR (hunger_before >= 1 AND hunger_before <= 5)'
        )
        batch_op.create_check_constraint(
            'chk_meal_fullness_range',
            'fullness_after IS NULL OR (fullness_after >= 1 AND fullness_after <= 5)'
        )

    with op.batch_alter_table('water_logs', schema=None) as batch_op:
        batch_op.create_check_constraint(
            'chk_water_quantity_positive',
            'quantity > 0'
        )

    with op.batch_alter_table('stress_entries', schema=None) as batch_op:
        batch_op.create_check_constraint(
            'chk_stress_level_range',
            'level >= 1 AND level <= 5'
        )

    with op.batch_alter_table('symptom_logs', schema=None) as batch_op:
        batch_op.create_check_constraint(
            'chk_symptom_severity_range',
            'severity IS NULL OR (severity >= 1 AND severity <= 5)'
        )


def downgrade():
    with op.batch_alter_table('symptom_logs', schema=None) as batch_op:
        batch_op.drop_constraint('chk_symptom_severity_range', type_='check')

    with op.batch_alter_table('stress_entries', schema=None) as batch_op:
        batch_op.drop_constraint('chk_stress_level_range', type_='check')

    with op.batch_alter_table('water_logs', schema=None) as batch_op:
        batch_op.drop_constraint('chk_water_quantity_positive', type_='check')

    with op.batch_alter_table('meals', schema=None) as batch_op:
        batch_op.drop_constraint('chk_meal_fullness_range', type_='check')
        batch_op.drop_constraint('chk_meal_hunger_range', type_='check')

    is_mysql = op.get_bind().dialect.name == 'mysql'
    with op.batch_alter_table('meal_items', schema=None) as batch_op:
        batch_op.drop_constraint('chk_meal_item_quantity_positive', type_='check')
        if not is_mysql:
            batch_op.drop_constraint('chk_meal_item_food_source', type_='check')

"""Alimentos y ejercicios propios por usuario + limpieza de filas huérfanas

Revision ID: a1f0c0ffee01
Revises: be4c7e4d6be4
Create Date: 2026-11-30

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'a1f0c0ffee01'
down_revision: Union[str, Sequence[str], None] = 'be4c7e4d6be4'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# Filas que quedaron huérfanas porque SQLite no aplicaba ON DELETE CASCADE.
# El orden importa: primero los hijos más profundos.
CLEANUP = [
    "DELETE FROM meal_slots WHERE diet_template_id NOT IN (SELECT id FROM diet_templates)",
    "DELETE FROM meal_items WHERE meal_id NOT IN (SELECT id FROM meals)",
    "DELETE FROM meal_items WHERE food_id NOT IN (SELECT id FROM foods)",
    "DELETE FROM meals WHERE daily_log_id NOT IN (SELECT id FROM daily_logs)",
    "DELETE FROM workout_sets WHERE workout_session_id NOT IN (SELECT id FROM workout_sessions)",
    "DELETE FROM workout_sets WHERE exercise_id NOT IN (SELECT id FROM exercises)",
    "DELETE FROM routine_exercises WHERE routine_id NOT IN (SELECT id FROM routines)",
    "DELETE FROM routine_exercises WHERE exercise_id NOT IN (SELECT id FROM exercises)",
    "UPDATE workout_sessions SET routine_id = NULL WHERE routine_id IS NOT NULL AND routine_id NOT IN (SELECT id FROM routines)",
]


def upgrade() -> None:
    for stmt in CLEANUP:
        op.execute(stmt)

    for table in ("foods", "exercises"):
        with op.batch_alter_table(table) as batch:
            batch.drop_index(f"ix_{table}_name")
            batch.add_column(sa.Column("owner_id", sa.String(length=36), nullable=True))
            batch.create_index(f"ix_{table}_name", ["name"], unique=False)
            batch.create_index(f"ix_{table}_owner_id", ["owner_id"], unique=False)
            batch.create_foreign_key(f"fk_{table}_owner_id_users", "users", ["owner_id"], ["id"], ondelete="CASCADE")


def downgrade() -> None:
    for table in ("foods", "exercises"):
        with op.batch_alter_table(table) as batch:
            batch.drop_constraint(f"fk_{table}_owner_id_users", type_="foreignkey")
            batch.drop_index(f"ix_{table}_owner_id")
            batch.drop_index(f"ix_{table}_name")
            batch.drop_column("owner_id")
            batch.create_index(f"ix_{table}_name", ["name"], unique=True)

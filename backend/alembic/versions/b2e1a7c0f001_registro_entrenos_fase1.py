"""Fase 1: registro de entrenos real

Rango de reps objetivo por ejercicio de rutina, dropsets, peso por lado, medias repes,
notas por ejercicio en cada sesión y fechas estimadas (marcas importadas).

Revision ID: b2e1a7c0f001
Revises: a1f0c0ffee01
Create Date: 2026-11-30

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'b2e1a7c0f001'
down_revision: Union[str, Sequence[str], None] = 'a1f0c0ffee01'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Rutinas: target_reps (un número) -> rango min-max
    with op.batch_alter_table('routine_exercises') as batch:
        batch.add_column(sa.Column('target_reps_min', sa.Integer(), nullable=False, server_default='8'))
        batch.add_column(sa.Column('target_reps_max', sa.Integer(), nullable=False, server_default='12'))
        batch.add_column(sa.Column('weight_increment', sa.Float(), nullable=True))
        batch.add_column(sa.Column('notes', sa.String(length=1000), nullable=True))
    op.execute("UPDATE routine_exercises SET target_reps_min = target_reps, target_reps_max = target_reps")
    with op.batch_alter_table('routine_exercises') as batch:
        batch.drop_column('target_reps')

    with op.batch_alter_table('workout_sessions') as batch:
        batch.add_column(sa.Column('date_is_estimated', sa.Boolean(), nullable=False, server_default=sa.false()))
        batch.add_column(sa.Column('source', sa.String(length=100), nullable=True))
        batch.alter_column('notes', existing_type=sa.String(length=1000), type_=sa.String(length=2000))

    with op.batch_alter_table('workout_sets') as batch:
        batch.add_column(sa.Column('position', sa.Integer(), nullable=False, server_default='0'))
        batch.add_column(sa.Column('drop_index', sa.Integer(), nullable=False, server_default='0'))
        batch.add_column(sa.Column('per_side', sa.Boolean(), nullable=False, server_default=sa.false()))
        batch.add_column(sa.Column('to_failure', sa.Boolean(), nullable=False, server_default=sa.false()))
        batch.alter_column('reps', existing_type=sa.Integer(), type_=sa.Float(), nullable=True)
        batch.alter_column('rpe', existing_type=sa.Integer(), type_=sa.Float(), existing_nullable=True)
    # Conservar el orden de las series ya registradas
    op.execute("UPDATE workout_sets SET position = set_number")

    op.create_table(
        'workout_exercise_notes',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('workout_session_id', sa.String(length=36), nullable=False),
        sa.Column('exercise_id', sa.String(length=36), nullable=False),
        sa.Column('note', sa.String(length=1000), nullable=False),
        sa.ForeignKeyConstraint(['workout_session_id'], ['workout_sessions.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['exercise_id'], ['exercises.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_workout_exercise_notes_workout_session_id', 'workout_exercise_notes', ['workout_session_id'])


def downgrade() -> None:
    op.drop_index('ix_workout_exercise_notes_workout_session_id', table_name='workout_exercise_notes')
    op.drop_table('workout_exercise_notes')
    # Las bajadas de dropsets y las reps sin anotar no caben en el esquema anterior
    op.execute("DELETE FROM workout_sets WHERE drop_index > 0 OR reps IS NULL")
    with op.batch_alter_table('workout_sets') as batch:
        batch.alter_column('rpe', existing_type=sa.Float(), type_=sa.Integer(), existing_nullable=True)
        batch.alter_column('reps', existing_type=sa.Float(), type_=sa.Integer(), nullable=False)
        batch.drop_column('to_failure')
        batch.drop_column('per_side')
        batch.drop_column('drop_index')
        batch.drop_column('position')
    with op.batch_alter_table('workout_sessions') as batch:
        batch.alter_column('notes', existing_type=sa.String(length=2000), type_=sa.String(length=1000))
        batch.drop_column('source')
        batch.drop_column('date_is_estimated')
    with op.batch_alter_table('routine_exercises') as batch:
        batch.add_column(sa.Column('target_reps', sa.Integer(), nullable=False, server_default='10'))
    op.execute("UPDATE routine_exercises SET target_reps = target_reps_max")
    with op.batch_alter_table('routine_exercises') as batch:
        batch.drop_column('notes')
        batch.drop_column('weight_increment')
        batch.drop_column('target_reps_max')
        batch.drop_column('target_reps_min')

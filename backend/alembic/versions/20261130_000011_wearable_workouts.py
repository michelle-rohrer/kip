"""Keep each device session instead of one sum per day.

``wearable_daily.workout_minutes`` is a total. It answers "how much did she
move that day" and nothing else: a 90 minute team training followed by a 40
minute gym slot reached the player as a single 130 minute session labelled
volleyball. She could neither log the two separately nor see that a second
one existed. The sessions get their own table; the daily total stays, derived
from the same rows so the two cannot disagree.

Revision ID: 20261130_000011
Revises: 20261104_000010
Create Date: 2026-11-30
"""

from __future__ import annotations

import sqlalchemy as sa

from alembic import op

revision = "20261130_000011"
down_revision = "20261104_000010"
branch_labels = None
depends_on = None

WEARABLE_PROVIDERS = ("whoop", "oura", "apple_health")


def _provider_column_type(bind: sa.engine.Connection):
    """The provider column, reusing the enum type migration 000006 created.

    Same reasoning as there: on Postgres a plain ``sa.Enum`` in a
    ``create_table`` tries to ``CREATE TYPE`` again and fails with "type
    already exists". SQLite has no enum types and renders a VARCHAR with a
    CHECK constraint either way.
    """
    if bind.dialect.name == "postgresql":
        from sqlalchemy.dialects import postgresql

        return postgresql.ENUM(*WEARABLE_PROVIDERS, name="wearable_provider", create_type=False)
    return sa.Enum(*WEARABLE_PROVIDERS, name="wearable_provider")


def upgrade() -> None:
    bind = op.get_bind()
    op.create_table(
        "wearable_workouts",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("player_id", sa.Integer(), nullable=False),
        sa.Column("date", sa.Date(), nullable=False),
        sa.Column("provider", _provider_column_type(bind), nullable=False),
        sa.Column("external_id", sa.String(length=128), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("ended_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("minutes", sa.Float(), nullable=True),
        sa.Column("sport", sa.String(length=64), nullable=True),
        sa.Column("strain", sa.Float(), nullable=True),
        sa.Column("raw", sa.JSON(), nullable=True),
        sa.Column("synced_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["player_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "player_id",
            "provider",
            "external_id",
            name="uq_wearable_workouts_player_provider_external",
        ),
    )
    op.create_index(op.f("ix_wearable_workouts_id"), "wearable_workouts", ["id"], unique=False)
    op.create_index(
        op.f("ix_wearable_workouts_player_id"), "wearable_workouts", ["player_id"], unique=False
    )
    op.create_index(op.f("ix_wearable_workouts_date"), "wearable_workouts", ["date"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_wearable_workouts_date"), table_name="wearable_workouts")
    op.drop_index(op.f("ix_wearable_workouts_player_id"), table_name="wearable_workouts")
    op.drop_index(op.f("ix_wearable_workouts_id"), table_name="wearable_workouts")
    op.drop_table("wearable_workouts")

"""create ai candidate questions

Revision ID: d4f6a1c8b902
Revises: 7b9c2f41a6d0
Create Date: 2026-07-18
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "d4f6a1c8b902"
down_revision: Union[str, None] = "7b9c2f41a6d0"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "ai_candidate_questions",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("generation_batch_id", sa.String(length=36), nullable=False),
        sa.Column("knowledge_point_id", sa.String(length=64), nullable=False),
        sa.Column("question_type", sa.String(length=24), nullable=False),
        sa.Column("difficulty", sa.String(length=16), nullable=False),
        sa.Column("stem", sa.Text(), nullable=False),
        sa.Column("options", sa.JSON(), nullable=True),
        sa.Column("standard_answer", sa.Text(), nullable=False),
        sa.Column("explanation", sa.Text(), nullable=False),
        sa.Column("scoring_criteria", sa.JSON(), nullable=True),
        sa.Column("key_steps", sa.JSON(), nullable=False),
        sa.Column("common_mistakes", sa.JSON(), nullable=False),
        sa.Column("total_score", sa.Float(), nullable=False),
        sa.Column("validation_status", sa.String(length=16), nullable=False),
        sa.Column("quality_score", sa.Integer(), nullable=False),
        sa.Column("validation_issues", sa.JSON(), nullable=False),
        sa.Column("candidate_status", sa.String(length=24), nullable=False),
        sa.Column("reviewer_id", sa.String(length=80), nullable=True),
        sa.Column("review_comment", sa.Text(), nullable=True),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("published_question_id", sa.String(length=36), nullable=True),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("content_hash", sa.String(length=64), nullable=True),
        sa.Column("prompt_version", sa.String(length=80), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("question_type IN ('choice','fill','calculation','solution')", name="ck_ai_candidate_type"),
        sa.CheckConstraint("difficulty IN ('easy','medium','hard')", name="ck_ai_candidate_difficulty"),
        sa.CheckConstraint("validation_status IN ('pending','valid','invalid')", name="ck_ai_candidate_validation"),
        sa.CheckConstraint("quality_score BETWEEN 0 AND 100", name="ck_ai_candidate_quality"),
        sa.CheckConstraint("candidate_status IN ('generated','validating','validated','review_pending','approved','published','rejected','archived')", name="ck_ai_candidate_status"),
        sa.CheckConstraint("total_score > 0", name="ck_ai_candidate_score"),
        sa.ForeignKeyConstraint(["generation_batch_id"], ["ai_generation_batches.id"]),
        sa.ForeignKeyConstraint(["knowledge_point_id"], ["knowledge_points.id"]),
        sa.ForeignKeyConstraint(["published_question_id"], ["questions.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("published_question_id"),
    )
    op.create_index("ix_ai_candidate_questions_generation_batch_id", "ai_candidate_questions", ["generation_batch_id"])
    op.create_index("ix_ai_candidate_questions_knowledge_point_id", "ai_candidate_questions", ["knowledge_point_id"])
    op.create_index("ix_ai_candidate_questions_candidate_status", "ai_candidate_questions", ["candidate_status"])
    op.create_index("ix_ai_candidate_questions_content_hash", "ai_candidate_questions", ["content_hash"])


def downgrade() -> None:
    for column in ("content_hash", "candidate_status", "knowledge_point_id", "generation_batch_id"):
        op.drop_index(f"ix_ai_candidate_questions_{column}", table_name="ai_candidate_questions")
    op.drop_table("ai_candidate_questions")

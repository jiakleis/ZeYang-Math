"""create ai infrastructure

Revision ID: 7b9c2f41a6d0
Revises: 425306e600c6
Create Date: 2026-07-18
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "7b9c2f41a6d0"
down_revision: Union[str, None] = "425306e600c6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "ai_generation_batches",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("student_id", sa.String(length=36), nullable=True),
        sa.Column("practice_id", sa.String(length=36), nullable=True),
        sa.Column("operation", sa.String(length=40), nullable=False),
        sa.Column("provider", sa.String(length=40), nullable=False),
        sa.Column("model", sa.String(length=100), nullable=False),
        sa.Column("prompt_version", sa.String(length=80), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("requested_count", sa.Integer(), nullable=False),
        sa.Column("generated_count", sa.Integer(), nullable=False),
        sa.Column("valid_count", sa.Integer(), nullable=False),
        sa.Column("invalid_count", sa.Integer(), nullable=False),
        sa.Column("failure_code", sa.String(length=80), nullable=True),
        sa.Column("failure_message", sa.Text(), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("status IN ('created','running','succeeded','partiallySucceeded','failed','cancelled')", name="ck_ai_batch_status"),
        sa.CheckConstraint("requested_count >= 0 AND generated_count >= 0 AND valid_count >= 0 AND invalid_count >= 0", name="ck_ai_batch_counts"),
        sa.ForeignKeyConstraint(["practice_id"], ["practice_sessions.id"]),
        sa.ForeignKeyConstraint(["student_id"], ["students.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    for column in ("operation", "practice_id", "status", "student_id"):
        op.create_index(f"ix_ai_generation_batches_{column}", "ai_generation_batches", [column], unique=False)

    op.create_table(
        "ai_logs",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("trace_id", sa.String(length=36), nullable=False),
        sa.Column("generation_batch_id", sa.String(length=36), nullable=True),
        sa.Column("operation", sa.String(length=40), nullable=False),
        sa.Column("provider", sa.String(length=40), nullable=False),
        sa.Column("model", sa.String(length=100), nullable=False),
        sa.Column("prompt_version", sa.String(length=80), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("attempt", sa.Integer(), nullable=False),
        sa.Column("latency_ms", sa.Integer(), nullable=True),
        sa.Column("input_tokens", sa.Integer(), nullable=True),
        sa.Column("output_tokens", sa.Integer(), nullable=True),
        sa.Column("total_tokens", sa.Integer(), nullable=True),
        sa.Column("requested_count", sa.Integer(), nullable=True),
        sa.Column("returned_count", sa.Integer(), nullable=True),
        sa.Column("valid_count", sa.Integer(), nullable=True),
        sa.Column("invalid_count", sa.Integer(), nullable=True),
        sa.Column("error_code", sa.String(length=80), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("request_hash", sa.String(length=64), nullable=True),
        sa.Column("response_hash", sa.String(length=64), nullable=True),
        sa.Column("provider_request_id", sa.String(length=120), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("attempt >= 1", name="ck_ai_log_attempt"),
        sa.CheckConstraint("latency_ms IS NULL OR latency_ms >= 0", name="ck_ai_log_latency"),
        sa.CheckConstraint("input_tokens IS NULL OR input_tokens >= 0", name="ck_ai_log_input_tokens"),
        sa.CheckConstraint("output_tokens IS NULL OR output_tokens >= 0", name="ck_ai_log_output_tokens"),
        sa.CheckConstraint("total_tokens IS NULL OR total_tokens >= 0", name="ck_ai_log_total_tokens"),
        sa.CheckConstraint("status IN ('started','succeeded','partiallySucceeded','failed','timeout','validationFailed')", name="ck_ai_log_status"),
        sa.ForeignKeyConstraint(["generation_batch_id"], ["ai_generation_batches.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    for column in ("generation_batch_id", "operation", "status", "trace_id"):
        op.create_index(f"ix_ai_logs_{column}", "ai_logs", [column], unique=False)


def downgrade() -> None:
    for column in ("trace_id", "status", "operation", "generation_batch_id"):
        op.drop_index(f"ix_ai_logs_{column}", table_name="ai_logs")
    op.drop_table("ai_logs")
    for column in ("student_id", "status", "practice_id", "operation"):
        op.drop_index(f"ix_ai_generation_batches_{column}", table_name="ai_generation_batches")
    op.drop_table("ai_generation_batches")

"""Add year to classes and allow the same class name across years.

Revision ID: 72f1c3a9d604
Revises: 5ac91f0742de
Create Date: 2026-11-18 16:45:00.000000

"""
from alembic import op
import sqlalchemy as sa


revision = "72f1c3a9d604"
down_revision = "5ac91f0742de"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("classes") as batch_op:
        batch_op.add_column(sa.Column("year", sa.Integer(), nullable=True))
        batch_op.drop_constraint("uq_classes_course_name", type_="unique")
        batch_op.create_unique_constraint(
            "uq_classes_course_name_year", ["course_id", "name", "year"]
        )

    op.execute("UPDATE classes SET year = 2026 WHERE year IS NULL")

    with op.batch_alter_table("classes") as batch_op:
        batch_op.alter_column(
            "year", existing_type=sa.Integer(), nullable=False
        )


def downgrade():
    with op.batch_alter_table("classes") as batch_op:
        batch_op.drop_constraint("uq_classes_course_name_year", type_="unique")
        batch_op.create_unique_constraint(
            "uq_classes_course_name", ["course_id", "name"]
        )
        batch_op.drop_column("year")

"""Scope academic catalogs to their creator.

Revision ID: 4f0e2c7a91bd
Revises: 301ec1a9f070
Create Date: 2026-12-18 16:33:00.000000

"""
import os

from alembic import op
import sqlalchemy as sa


revision = "4f0e2c7a91bd"
down_revision = "301ec1a9f070"
branch_labels = None
depends_on = None


def upgrade():
    connection = op.get_bind()
    existing_courses = connection.execute(
        sa.text("SELECT count(*) FROM courses")
    ).scalar()
    owner_id = None
    if existing_courses:
        owner_email = os.getenv("LEGACY_CATALOG_OWNER_EMAIL", "").strip().lower()
        if not owner_email:
            raise RuntimeError(
                "Defina LEGACY_CATALOG_OWNER_EMAIL com o e-mail de um docente "
                "existente para atribuir os cadastros acadêmicos legados."
            )

        owner_id = connection.execute(
            sa.text("SELECT id FROM users WHERE lower(email) = :email"),
            {"email": owner_email},
        ).scalar()
        if owner_id is None:
            raise RuntimeError(
                "LEGACY_CATALOG_OWNER_EMAIL não corresponde a um docente cadastrado."
            )

    op.add_column(
        "courses",
        sa.Column("owner_id", sa.Integer(), nullable=True),
    )
    if owner_id is not None:
        connection.execute(
            sa.text("UPDATE courses SET owner_id = :owner_id"),
            {"owner_id": owner_id},
        )

    unique_constraints = sa.inspect(connection).get_unique_constraints("courses")
    legacy_unique_name = next(
        (
            constraint["name"] or "uq_courses_name"
            for constraint in unique_constraints
            if constraint["column_names"] == ["name"]
        ),
        None,
    )
    naming_convention = {"uq": "uq_%(table_name)s_%(column_0_name)s"}
    with op.batch_alter_table(
        "courses", naming_convention=naming_convention
    ) as batch_op:
        if legacy_unique_name:
            batch_op.drop_constraint(legacy_unique_name, type_="unique")
        batch_op.alter_column(
            "owner_id",
            existing_type=sa.Integer(),
            nullable=False,
        )
        batch_op.create_foreign_key(
            "fk_courses_owner_id_users",
            "users",
            ["owner_id"],
            ["id"],
            ondelete="RESTRICT",
        )
        batch_op.create_unique_constraint(
            "uq_courses_owner_name",
            ["owner_id", "name"],
        )


def downgrade():
    naming_convention = {"uq": "uq_%(table_name)s_%(column_0_name)s"}
    with op.batch_alter_table(
        "courses", naming_convention=naming_convention
    ) as batch_op:
        batch_op.drop_constraint("uq_courses_owner_name", type_="unique")
        batch_op.drop_constraint("fk_courses_owner_id_users", type_="foreignkey")
        batch_op.drop_column("owner_id")
        batch_op.create_unique_constraint("uq_courses_name", ["name"])

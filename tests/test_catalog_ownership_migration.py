import importlib.util
from pathlib import Path

import sqlalchemy as sa
from alembic.migration import MigrationContext
from alembic.operations import Operations


MIGRATION_PATH = (
    Path(__file__).parents[1]
    / "migrations"
    / "versions"
    / "4f0e2c7a91bd_scope_academic_catalogs_to_creator.py"
)
SPEC = importlib.util.spec_from_file_location(
    "catalog_ownership_migration",
    MIGRATION_PATH,
)
MIGRATION = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MIGRATION)


def _create_legacy_schema(connection, with_data):
    connection.execute(
        sa.text(
            "CREATE TABLE users (id INTEGER PRIMARY KEY, email VARCHAR(254) NOT NULL)"
        )
    )
    connection.execute(
        sa.text(
            "CREATE TABLE courses ("
            "id INTEGER PRIMARY KEY, "
            "name VARCHAR(160) NOT NULL UNIQUE)"
        )
    )
    connection.execute(
        sa.text(
            "CREATE TABLE curricular_units ("
            "id INTEGER PRIMARY KEY, "
            "course_id INTEGER NOT NULL REFERENCES courses(id))"
        )
    )
    if with_data:
        connection.execute(
            sa.text(
                "INSERT INTO users (id, email) VALUES "
                "(1, 'owner@example.test'), (2, 'other@example.test')"
            )
        )
        connection.execute(
            sa.text(
                "INSERT INTO courses (id, name) VALUES "
                "(1, 'Curso legado'), (2, 'Outro curso legado')"
            )
        )
        connection.execute(
            sa.text("INSERT INTO curricular_units (id, course_id) VALUES (10, 1)")
        )


def _upgrade(connection):
    context = MigrationContext.configure(connection)
    with Operations.context(context):
        MIGRATION.upgrade()


def test_legacy_catalogs_are_assigned_to_configured_teacher(tmp_path, monkeypatch):
    engine = sa.create_engine(
        sa.engine.URL.create(
            "sqlite",
            database=str(tmp_path / "legacy.sqlite"),
        )
    )
    try:
        with engine.begin() as connection:
            _create_legacy_schema(connection, with_data=True)
            monkeypatch.setenv(
                "LEGACY_CATALOG_OWNER_EMAIL",
                " OWNER@example.test ",
            )

            _upgrade(connection)

            courses = connection.execute(
                sa.text("SELECT id, owner_id FROM courses ORDER BY id")
            ).all()
            assert courses == [(1, 1), (2, 1)]
            assert connection.execute(
                sa.text("SELECT course_id FROM curricular_units WHERE id = 10")
            ).scalar() == 1

            constraints = sa.inspect(connection).get_unique_constraints("courses")
            assert any(
                set(constraint["column_names"]) == {"owner_id", "name"}
                for constraint in constraints
            )
            assert not any(
                constraint["column_names"] == ["name"]
                for constraint in constraints
            )

            connection.execute(
                sa.text(
                    "INSERT INTO courses (id, name, owner_id) "
                    "VALUES (3, 'Curso legado', 2)"
                )
            )
    finally:
        engine.dispose()


def test_empty_catalog_migration_does_not_need_a_legacy_owner(
    tmp_path, monkeypatch
):
    engine = sa.create_engine(
        sa.engine.URL.create(
            "sqlite",
            database=str(tmp_path / "empty.sqlite"),
        )
    )
    try:
        with engine.begin() as connection:
            _create_legacy_schema(connection, with_data=False)
            monkeypatch.delenv("LEGACY_CATALOG_OWNER_EMAIL", raising=False)

            _upgrade(connection)

            courses = sa.inspect(connection).get_columns("courses")
            owner_column = next(column for column in courses if column["name"] == "owner_id")
            assert owner_column["nullable"] is False
            assert connection.execute(
                sa.text("SELECT count(*) FROM courses")
            ).scalar() == 0
    finally:
        engine.dispose()

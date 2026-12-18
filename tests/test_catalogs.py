from decimal import Decimal

import pytest

from app.extensions import db
from app.models import ClassGroup, Course, CurricularUnit, User


@pytest.fixture
def authenticated_client(client, app):
    with app.app_context():
        teacher = User(name="Docente Teste", email="catalogos@senai.br")
        teacher.set_password("Senha-segura-123")
        db.session.add(teacher)
        db.session.commit()
        teacher_id = teacher.id

    with client.session_transaction() as session:
        session["_user_id"] = str(teacher_id)
        session["_fresh"] = True

    return client


def create_course(name="Curso de Teste"):
    owner_id = db.session.scalar(db.select(User.id).order_by(User.id))
    course = Course(name=name, owner_id=owner_id)
    db.session.add(course)
    db.session.commit()
    return course


@pytest.mark.parametrize(
    "path",
    [
        "/cadastros/cursos",
        "/cadastros/unidades-curriculares",
        "/cadastros/turmas",
    ],
)
def test_catalog_pages_require_authentication(client, path):
    response = client.get(path)

    assert response.status_code == 302
    assert "/auth/login" in response.headers["Location"]


def test_course_page_renders_and_creates_course(authenticated_client):
    response = authenticated_client.get("/cadastros/cursos")

    assert response.status_code == 200
    assert b"Novo cadastro" in response.data

    response = authenticated_client.post(
        "/cadastros/cursos", data={"name": "  Curso de Sistemas  "}
    )

    assert response.status_code == 302
    with authenticated_client.application.app_context():
        course = db.session.scalar(
            db.select(Course).where(Course.name == "Curso de Sistemas")
        )
        assert course is not None


def test_curricular_unit_requires_course_and_positive_workload(
    authenticated_client, app
):
    with app.app_context():
        course = create_course()
        course_id = course.id

    response = authenticated_client.post(
        "/cadastros/unidades-curriculares",
        data={
            "name": "Programação",
            "course_id": str(course_id),
            "workload_hours": "0",
        },
    )
    assert response.status_code == 200
    assert b'<span class="field-error">' in response.data
    with app.app_context():
        assert db.session.scalar(db.select(CurricularUnit.id)) is None

    response = authenticated_client.post(
        "/cadastros/unidades-curriculares",
        data={
            "name": "Programação",
            "course_id": str(course_id),
            "workload_hours": "80",
        },
    )
    assert response.status_code == 302

    with app.app_context():
        unit = db.session.scalar(
            db.select(CurricularUnit).where(CurricularUnit.name == "Programação")
        )
        assert unit is not None
        assert unit.course_id == course_id
        assert unit.workload_hours == 80
        assert unit.max_absence_hours == Decimal("20.00")

    response = authenticated_client.get("/cadastros/unidades-curriculares")
    assert b'id="max_absence_hours"' in response.data
    assert b'readonly' in response.data
    assert b"20 h" in response.data


def test_class_is_linked_to_course_and_course_cannot_be_deleted(
    authenticated_client, app
):
    response = authenticated_client.get("/cadastros/turmas")
    assert response.status_code == 200
    assert b'id="year"' in response.data

    with app.app_context():
        course = create_course()
        course_id = course.id

    response = authenticated_client.post(
        "/cadastros/turmas",
        data={"name": "1DSA", "year": "2026", "course_id": str(course_id)},
    )
    assert response.status_code == 302

    with app.app_context():
        class_group = db.session.scalar(
            db.select(ClassGroup).where(ClassGroup.name == "1DSA")
        )
        assert class_group is not None
        assert class_group.course_id == course_id
        assert class_group.year == 2026

    response = authenticated_client.post(
        "/cadastros/turmas",
        data={"name": "1DSA", "year": "2027", "course_id": str(course_id)},
    )
    assert response.status_code == 302
    with app.app_context():
        classes = db.session.scalars(
            db.select(ClassGroup).where(ClassGroup.name == "1DSA")
        ).all()
        assert {class_group.year for class_group in classes} == {2026, 2027}

    response = authenticated_client.post(f"/cadastros/cursos/{course_id}/excluir")

    assert response.status_code == 302
    with app.app_context():
        assert db.session.get(Course, course_id) is not None


def test_duplicate_course_is_reported_without_creating_duplicate(
    authenticated_client, app
):
    with app.app_context():
        create_course("Curso Duplicado")

    response = authenticated_client.post(
        "/cadastros/cursos", data={"name": "Curso Duplicado"}
    )

    assert response.status_code == 200
    assert b"J\xc3\xa1 existe um curso com esse nome." in response.data
    with app.app_context():
        assert db.session.query(Course).filter_by(name="Curso Duplicado").count() == 1


def test_catalogs_support_edit_and_delete(authenticated_client, app):
    with app.app_context():
        course = create_course("Curso Original")
        course_id = course.id

    response = authenticated_client.post(
        f"/cadastros/cursos/{course_id}/editar",
        data={"name": "Curso Atualizado"},
    )
    assert response.status_code == 302

    with app.app_context():
        unit = CurricularUnit(
            name="Unidade Original", course_id=course_id, workload_hours=40
        )
        class_group = ClassGroup(name="Turma Original", course_id=course_id)
        db.session.add_all([unit, class_group])
        db.session.commit()
        unit_id = unit.id
        class_id = class_group.id
        assert unit.max_absence_hours == Decimal("10.00")

    response = authenticated_client.post(
        f"/cadastros/unidades-curriculares/{unit_id}/editar",
        data={
            "name": "Unidade Atualizada",
            "course_id": str(course_id),
            "workload_hours": "60",
        },
    )
    assert response.status_code == 302

    with app.app_context():
        unit = db.session.get(CurricularUnit, unit_id)
        assert unit.workload_hours == 60
        assert unit.max_absence_hours == Decimal("15.00")

    response = authenticated_client.post(
        f"/cadastros/turmas/{class_id}/editar",
        data={
            "name": "Turma Atualizada",
            "year": "2027",
            "course_id": str(course_id),
        },
    )
    assert response.status_code == 302
    with app.app_context():
        class_group = db.session.get(ClassGroup, class_id)
        assert class_group.name == "Turma Atualizada"
        assert class_group.year == 2027

    for path in (
        "/cadastros/cursos",
        "/cadastros/unidades-curriculares",
        "/cadastros/turmas",
    ):
        response = authenticated_client.get(path)
        assert response.status_code == 200
        assert b"Editar" in response.data

    response = authenticated_client.post(
        f"/cadastros/unidades-curriculares/{unit_id}/excluir"
    )
    assert response.status_code == 302
    response = authenticated_client.post(f"/cadastros/turmas/{class_id}/excluir")
    assert response.status_code == 302

    with app.app_context():
        assert db.session.get(CurricularUnit, unit_id) is None
        assert db.session.get(ClassGroup, class_id) is None
        assert db.session.get(Course, course_id).name == "Curso Atualizado"


def test_catalogs_are_scoped_to_the_course_owner(authenticated_client, app):
    with app.app_context():
        own_course = create_course("Curso do docente")
        other_teacher = User(
            name="Outro Docente",
            email="outro@senai.br",
        )
        other_teacher.set_password("Senha-segura-123")
        db.session.add(other_teacher)
        db.session.flush()
        other_course = Course(
            name="Curso do docente",
            owner_id=other_teacher.id,
        )
        private_course = Course(
            name="Curso de outro docente",
            owner_id=other_teacher.id,
        )
        other_unit = CurricularUnit(
            name="Unidade privada",
            course=private_course,
            workload_hours=40,
        )
        other_class = ClassGroup(name="Turma privada", course=private_course)
        db.session.add_all([other_course, private_course, other_unit, other_class])
        db.session.commit()
        other_course_id = other_course.id
        other_unit_id = other_unit.id
        other_class_id = other_class.id
        own_course_id = own_course.id

    for path, visible_name, hidden_name in (
        ("/cadastros/cursos", b"Curso do docente", b"Curso de outro docente"),
        (
            "/cadastros/unidades-curriculares",
            b"Unidades curriculares",
            b"Unidade privada",
        ),
        ("/cadastros/turmas", b"Turmas", b"Turma privada"),
    ):
        response = authenticated_client.get(path)
        assert response.status_code == 200
        assert visible_name in response.data
        assert hidden_name not in response.data
        if path == "/cadastros/cursos":
            assert response.data.count(b"<td>Curso do docente</td>") == 1

    for path in (
        f"/cadastros/cursos/{other_course_id}/editar",
        f"/cadastros/unidades-curriculares/{other_unit_id}/editar",
        f"/cadastros/turmas/{other_class_id}/editar",
    ):
        assert authenticated_client.get(path).status_code == 404
    for path in (
        f"/cadastros/cursos/{other_course_id}/excluir",
        f"/cadastros/unidades-curriculares/{other_unit_id}/excluir",
        f"/cadastros/turmas/{other_class_id}/excluir",
    ):
        assert authenticated_client.post(path).status_code == 404

    response = authenticated_client.post(
        "/cadastros/turmas",
        data={
            "name": "Turma não autorizada",
            "year": "2026",
            "course_id": str(other_course_id),
        },
    )
    assert response.status_code == 200
    with app.app_context():
        assert db.session.scalar(
            db.select(ClassGroup.id).where(
                ClassGroup.name == "Turma não autorizada",
                ClassGroup.course_id == own_course_id,
            )
        ) is None

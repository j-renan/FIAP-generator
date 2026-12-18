import pytest

from app import create_app
from app.extensions import db
from app.models import User


@pytest.fixture
def authenticated_client():
    app = create_app(
        {
            "TESTING": True,
            "SECRET_KEY": "test-secret-key",
            "SQLALCHEMY_DATABASE_URI": "sqlite://",
            "SQLALCHEMY_ENGINE_OPTIONS": {},
            "WTF_CSRF_ENABLED": False,
        }
    )

    with app.app_context():
        db.create_all()
        teacher = User(name="Docente Teste", email="docente@senai.br")
        teacher.set_password("Senha-atual-123")
        db.session.add(teacher)
        db.session.commit()
        teacher_id = teacher.id

    client = app.test_client()
    with client.session_transaction() as session:
        session["_user_id"] = str(teacher_id)
        session["_fresh"] = True

    yield app, client, teacher_id

    with app.app_context():
        db.session.remove()
        db.drop_all()


def test_password_settings_requires_authentication():
    app = create_app({"SECRET_KEY": "test-secret-key"})

    response = app.test_client().get("/auth/settings/password")

    assert response.status_code == 302
    assert "/auth/login" in response.headers["Location"]


def test_account_settings_icon_links_to_password_form(authenticated_client):
    _, client, _ = authenticated_client

    response = client.get("/dashboard")

    assert response.status_code == 200
    assert b'aria-label="Configura\xc3\xa7\xc3\xb5es da conta"' in response.data
    assert b'href="/auth/settings/password"' in response.data


def test_wrong_current_password_does_not_change_password(authenticated_client):
    app, client, teacher_id = authenticated_client
    original_hash = None

    with app.app_context():
        original_hash = db.session.get(User, teacher_id).password_hash

    response = client.post(
        "/auth/settings/password",
        data={
            "current_password": "senha-incorreta",
            "new_password": "Senha-nova-123",
            "confirm_password": "Senha-nova-123",
        },
    )

    assert response.status_code == 200
    assert b"A senha atual est\xc3\xa1 incorreta." in response.data
    with app.app_context():
        teacher = db.session.get(User, teacher_id)
        assert teacher.password_hash == original_hash
        assert teacher.check_password("Senha-atual-123")


def test_password_change_requires_matching_new_passwords(authenticated_client):
    app, client, teacher_id = authenticated_client

    response = client.post(
        "/auth/settings/password",
        data={
            "current_password": "Senha-atual-123",
            "new_password": "Senha-nova-123",
            "confirm_password": "Outra-senha-123",
        },
    )

    assert response.status_code == 200
    assert b"As senhas n\xc3\xa3o conferem." in response.data
    with app.app_context():
        teacher = db.session.get(User, teacher_id)
        assert teacher.check_password("Senha-atual-123")


def test_password_change_updates_current_user_password(authenticated_client):
    app, client, teacher_id = authenticated_client

    response = client.post(
        "/auth/settings/password",
        data={
            "current_password": "Senha-atual-123",
            "new_password": "Senha-nova-123",
            "confirm_password": "Senha-nova-123",
        },
    )

    assert response.status_code == 302
    assert response.headers["Location"] == "/dashboard"
    with app.app_context():
        teacher = db.session.get(User, teacher_id)
        assert teacher.check_password("Senha-nova-123")
        assert not teacher.check_password("Senha-atual-123")

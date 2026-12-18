import os
import tempfile

from app import create_app


def test_vercel_instance_path_uses_writable_temp_directory(monkeypatch, tmp_path):
    monkeypatch.setenv("VERCEL", "1")
    monkeypatch.setattr(tempfile, "gettempdir", lambda: str(tmp_path))

    app = create_app({"SECRET_KEY": "test-secret-key"})

    assert app.instance_path == os.path.join(str(tmp_path), "fiap-generator")
    assert os.path.isdir(app.instance_path)

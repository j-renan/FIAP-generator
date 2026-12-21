
import os

from sqlalchemy.engine import URL


db_host = os.getenv("DB_HOST", "localhost")
local_hosts = {"localhost", "127.0.0.1", "::1"}
default_sslmode = "disable" if db_host.lower() in local_hosts else "require"
sslmode = os.getenv("PGSSLMODE", default_sslmode)

if sslmode == "disable":
    default_channel_binding = "disable"
elif sslmode == "require":
    default_channel_binding = "require"
else:
    default_channel_binding = "prefer"

channel_binding = os.getenv("PGCHANNELBINDING", default_channel_binding)


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY")
    MAX_CONTENT_LENGTH = 5 * 1024 * 1024

    SQLALCHEMY_DATABASE_URI = URL.create(
        "postgresql+psycopg",
        username=os.getenv("DB_USER", "postgres"),
        password=os.getenv("DB_PASSWORD", "1234"),
        host=db_host,
        port=int(os.getenv("DB_PORT", "5432")),
        database=os.getenv("DB_NAME", "fiap_generator")
    )

    SQLALCHEMY_ENGINE_OPTIONS = {
        "connect_args": {
            "sslmode": sslmode,
            "channel_binding": channel_binding,
        }
    }

    SQLALCHEMY_TRACK_MODIFICATIONS = False

    WTF_CSRF_ENABLED = True

    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = (
        os.getenv("SESSION_COOKIE_SECURE", "false").lower() == "true"
    )

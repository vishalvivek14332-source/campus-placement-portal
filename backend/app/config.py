"""
Application configuration.

Loads values from environment variables (populated via python-dotenv
from the .env file in local development). Each environment
(development / testing / production) gets its own config class so the
app factory can select the right one via FLASK_ENV / APP_SETTINGS.
"""

import os
from datetime import timedelta

from dotenv import load_dotenv

# Load .env file (no-op if it doesn't exist, e.g. in production
# where real env vars are injected by the host/container platform)
load_dotenv()


def _bool(value, default=False):
    if value is None:
        return default
    return str(value).strip().lower() in {"1", "true", "yes", "on"}


class BaseConfig:
    """Shared configuration for all environments."""

    # ---- Core Flask ----
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-key-change-me")
    JSON_SORT_KEYS = False

    # ---- SQLAlchemy ----
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_pre_ping": True,   # avoids "MySQL server has gone away" errors
        "pool_recycle": 280,
    }

    @staticmethod
    def _build_db_uri():
        explicit_url = os.getenv("DATABASE_URL")
        if explicit_url:
            return explicit_url

        user = os.getenv("DB_USER", "root")
        password = os.getenv("DB_PASSWORD", "")
        host = os.getenv("DB_HOST", "localhost")
        port = os.getenv("DB_PORT", "3306")
        name = os.getenv("DB_NAME", "campus_placement_db")

        mysql_uri = f"mysql+pymysql://{user}:{password}@{host}:{port}/{name}"
        # Fallback to SQLite file if MySQL is not running locally
        try:
            import pymysql
            conn = pymysql.connect(host=host, port=int(port), user=user, password=password, connect_timeout=1)
            conn.close()
            return mysql_uri
        except Exception:
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            db_path = os.path.join(base_dir, "campus_placement.db").replace("\\", "/")
            return f"sqlite:///{db_path}"

    SQLALCHEMY_DATABASE_URI = None  # set per-subclass below

    # ---- JWT ----
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "dev-jwt-secret-change-me")
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(
        minutes=int(os.getenv("JWT_ACCESS_TOKEN_EXPIRES_MINUTES", 60))
    )
    JWT_REFRESH_TOKEN_EXPIRES = timedelta(
        days=int(os.getenv("JWT_REFRESH_TOKEN_EXPIRES_DAYS", 30))
    )
    JWT_TOKEN_LOCATION = ["headers"]
    JWT_HEADER_NAME = "Authorization"
    JWT_HEADER_TYPE = "Bearer"

    # ---- CORS ----
    CORS_ORIGINS = os.getenv(
        "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
    ).split(",")

    # ---- Pagination ----
    DEFAULT_PAGE_SIZE = int(os.getenv("DEFAULT_PAGE_SIZE", 20))


class DevelopmentConfig(BaseConfig):
    DEBUG = True
    SQLALCHEMY_DATABASE_URI = BaseConfig._build_db_uri()
    SQLALCHEMY_ECHO = _bool(os.getenv("SQLALCHEMY_ECHO"), default=False)


from sqlalchemy.pool import StaticPool

class TestingConfig(BaseConfig):
    DEBUG = True
    TESTING = True
    # Isolated in-memory DB for tests using StaticPool so connection remains open across tests
    SQLALCHEMY_DATABASE_URI = os.getenv(
        "TEST_DATABASE_URL",
        "sqlite://",
    )
    SQLALCHEMY_ENGINE_OPTIONS = {
        "connect_args": {"check_same_thread": False},
        "poolclass": StaticPool,
    }
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(minutes=5)


class ProductionConfig(BaseConfig):
    DEBUG = False
    SQLALCHEMY_DATABASE_URI = BaseConfig._build_db_uri()


config_by_name = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}


def get_config():
    env_name = os.getenv("FLASK_ENV", "development")
    return config_by_name.get(env_name, DevelopmentConfig)

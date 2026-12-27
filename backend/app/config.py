"""GutGuard Mobile — Application Configuration.

Reads settings from environment variables (.env file).
Provides database URI for MySQL (utf8mb4) with SQLite test fallback.
"""
import os
from datetime import timedelta
from pathlib import Path
from urllib.parse import quote_plus
from dotenv import load_dotenv

# Path to environment file (checks backend/.env first, then project root .env)
BASE_DIR = Path(__file__).resolve().parent.parent.parent
BACKEND_DIR = Path(__file__).resolve().parent.parent
if (BACKEND_DIR / ".env").exists():
    load_dotenv(BACKEND_DIR / ".env", override=True)
elif (BASE_DIR / ".env").exists():
    load_dotenv(BASE_DIR / ".env", override=True)


class Config:
    """Base configuration."""
    SECRET_KEY = os.getenv("SECRET_KEY", "gutguard-default-dev-secret-key-32c")

    # JWT Settings (dev-only fallback is >=32 bytes for HS256; override via .env in production)
    JWT_SECRET_KEY = os.getenv(
        "JWT_SECRET_KEY",
        "gutguard-dev-only-jwt-secret-key-min-32-bytes!",
    )
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(
        minutes=int(os.getenv("JWT_ACCESS_TOKEN_EXPIRES_MINUTES", "60"))
    )
    JWT_REFRESH_TOKEN_EXPIRES = timedelta(
        days=int(os.getenv("JWT_REFRESH_TOKEN_EXPIRES_DAYS", "30"))
    )

    # Database Settings
    DB_HOST = os.getenv("DB_HOST", "127.0.0.1")
    DB_PORT = os.getenv("DB_PORT", "3306")
    DB_NAME = os.getenv("DB_NAME", "gutguard")
    DB_USER = os.getenv("DB_USER", "root")
    DB_PASSWORD = os.getenv("DB_PASSWORD", "")
    USE_SQLITE = os.getenv("USE_SQLITE", "false").lower() in ("true", "1", "yes")

    # Construct Database URI
    _custom_url = os.getenv("DATABASE_URL")
    if _custom_url:
        SQLALCHEMY_DATABASE_URI = _custom_url
    elif USE_SQLITE:
        _db_path = BASE_DIR / "backend" / "gutguard_dev.db"
        SQLALCHEMY_DATABASE_URI = f"sqlite:///{_db_path}"
    else:
        _encoded_user = quote_plus(DB_USER)
        _encoded_pass = quote_plus(DB_PASSWORD)
        SQLALCHEMY_DATABASE_URI = (
            f"mysql+pymysql://{_encoded_user}:{_encoded_pass}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
            "?charset=utf8mb4"
        )

    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Engine connection options
    if "sqlite" in SQLALCHEMY_DATABASE_URI:
        SQLALCHEMY_ENGINE_OPTIONS = {}
    else:
        SQLALCHEMY_ENGINE_OPTIONS = {
            "pool_size": 10,
            "pool_recycle": 3600,
            "pool_pre_ping": True,
            "pool_timeout": 10,
        }

    # Development Server Networking
    HOST = os.getenv("HOST", "0.0.0.0")
    PORT = int(os.getenv("PORT", "5000"))


class DevelopmentConfig(Config):
    DEBUG = True
    SQLALCHEMY_ECHO = False


class TestingConfig(Config):
    TESTING = True

    @property
    def SQLALCHEMY_DATABASE_URI(self):
        # Read dynamically so test fixtures can set MYSQL_TEST_URL after import
        return os.getenv("MYSQL_TEST_URL") or "sqlite:///:memory:"

    @property
    def SQLALCHEMY_ENGINE_OPTIONS(self):
        if os.getenv("MYSQL_TEST_URL"):
            return {
                "pool_pre_ping": True,
                "pool_recycle": 3600,
            }
        return {}


class ProductionConfig(Config):
    DEBUG = False


config_by_name = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
    "default": DevelopmentConfig,
}


def get_config(config_name=None):
    if config_name is not None:
        if isinstance(config_name, str) and config_name in config_by_name:
            cfg = config_by_name[config_name]
            return cfg() if cfg is TestingConfig else cfg
        if isinstance(config_name, type) and issubclass(config_name, Config):
            return config_name() if config_name is TestingConfig else config_name
        if isinstance(config_name, Config):
            return config_name
    env_name = os.getenv("FLASK_ENV", "development")
    cfg = config_by_name.get(env_name, DevelopmentConfig)
    return cfg() if cfg is TestingConfig else cfg

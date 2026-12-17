import os
from pathlib import Path

from dotenv import dotenv_values
from sqlalchemy import URL, create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

# Переменные окружения имеют приоритет над локальными настройками.
_env_file = Path(__file__).with_name(".env")
_settings = dotenv_values(_env_file, encoding="utf-8-sig", interpolate=False)


def _setting(name, default=None):
    return os.environ.get(name, _settings.get(name, default))


def _database_url():
    password = _setting("DB_PASSWORD")
    if not password:
        raise RuntimeError(
            "Не задан DB_PASSWORD. Скопируйте .env.example в .env рядом с "
            "database.py и укажите пароль PostgreSQL или задайте DB_PASSWORD "
            "в переменных окружения."
        )
    return URL.create(
        "postgresql+psycopg2",
        username=_setting("DB_USER", "postgres"),
        password=password,
        host=_setting("DB_HOST", "localhost"),
        port=int(_setting("DB_PORT", "5432")),
        database=_setting("DB_NAME", "lims"),
    )


DATABASE_URL = _database_url()
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

"""Application configuration supporting zero-config SQLite and MySQL."""

import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


class Config:
    """Base configuration for AI-Based Study Assistant."""

    SECRET_KEY = os.getenv("SECRET_KEY", "ai-study-assistant-dev-secret-key-change-in-prod")

    # Supports MySQL via: mysql+pymysql://user:password@localhost:3306/study_assistant
    # Defaults to local SQLite so the application runs immediately out of the box.
    _default_sqlite = f"sqlite:///{(BASE_DIR / 'study_assistant.db').as_posix()}"
    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL", _default_sqlite)
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    JSON_SORT_KEYS = False

"""Configuration shared by independently created applications."""
import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    ZHARF_API_KEY = os.getenv("ZHARF_API_KEY")
    ZHARF_MODEL = os.getenv("ZHARF_MODEL", "claude-haiku-5.5")
    AI_API_KEY = os.getenv("AI_API_KEY")
    AI_MODEL = os.getenv("AI_MODEL", "gpt-4o-mini")
    DISCOUNT_CODE = os.getenv("DISCOUNT_CODE")
    PUBLIC_OFFER_UNTIL = int(os.getenv("PUBLIC_OFFER_UNTIL") or 0)
    SECRET_KEY = os.environ.get('SECRET_KEY')
    SQLALCHEMY_TRACK_MODIFICATIONS = False


class TestingConfig(Config):
    TESTING = True
    SECRET_KEY = 'testing-only-key'
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'


class ProductionConfig(Config):
    SESSION_COOKIE_SECURE = True
    MAX_CONTENT_LENGTH = 65536
    PRODUCTION = True

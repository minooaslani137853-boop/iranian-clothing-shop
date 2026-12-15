"""Configuration shared by independently created applications."""
import os


class Config:
    AI_API_KEY = os.getenv("AI_API_KEY")
    AI_MODEL = os.getenv("AI_MODEL", "gpt-4o-mini")
    DISCOUNT_CODE = os.getenv("DISCOUNT_CODE")
    SECRET_KEY = os.environ.get('SECRET_KEY')
    SQLALCHEMY_TRACK_MODIFICATIONS = False


class TestingConfig(Config):
    TESTING = True
    SECRET_KEY = 'testing-only-key'
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'

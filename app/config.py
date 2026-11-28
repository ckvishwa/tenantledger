import os


class Config:
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL")
    REDIS_URL = os.environ.get("REDIS_URL", "redis://localhost:6379/0")

    JWT_PRIVATE_KEY = os.environ.get("JWT_PRIVATE_KEY")
    JWT_KEY_ID = os.environ.get("JWT_KEY_ID", "k1")
    JWT_TTL_SECONDS = 3600

    UPLOAD_DIR = os.environ.get("UPLOAD_DIR", "/srv/uploads")
    MAX_CONTENT_LENGTH = 5 * 1024 * 1024

    PAYMENT_API_KEY = os.environ.get("PAYMENT_API_KEY", "sk_test_4eC39HqLyjWDarjtT1zdp7dc")

    WEBHOOK_TOLERANCE_SECONDS = 300

    SESSION_COOKIE_HTTPONLY = False
    SESSION_COOKIE_SECURE = False
    SESSION_COOKIE_SAMESITE = "Lax"

import os
import secrets

import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from werkzeug.security import generate_password_hash

from app import create_app
from app.extensions import db
from app.models import Tenant, User

ADMIN_EMAIL = "admin@acme.example"
ADMIN_PASSWORD = secrets.token_urlsafe(12)


@pytest.fixture(scope="session")
def private_key_pem():
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    return key.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption(),
    ).decode()


@pytest.fixture
def app(tmp_path, private_key_pem):
    app = create_app({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite://",
        "REDIS_URL": os.environ.get("REDIS_URL", "redis://localhost:6379/15"),
        "JWT_PRIVATE_KEY": private_key_pem,
        "UPLOAD_DIR": str(tmp_path),
    })
    with app.app_context():
        db.create_all()
        tenant = Tenant(name="Acme Test Ltd", inbound_secret=secrets.token_hex(32))
        db.session.add(User(
            tenant=tenant,
            email=ADMIN_EMAIL,
            password_hash=generate_password_hash(ADMIN_PASSWORD),
            role="admin",
        ))
        db.session.commit()
    yield app


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def auth_headers(client):
    response = client.post("/auth/login", json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD})
    return {"Authorization": f"Bearer {response.get_json()['token']}"}

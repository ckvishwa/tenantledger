import secrets

from flask import Blueprint, abort, current_app, jsonify, make_response
from werkzeug.security import check_password_hash, generate_password_hash

from ..auth.tokens import issue_token
from ..extensions import db
from ..models import User
from .common import json_body

bp = Blueprint("auth", __name__, url_prefix="/auth")

# Checked when the email is unknown, so a miss costs the same as a wrong password.
_UNKNOWN_USER_HASH = generate_password_hash(secrets.token_urlsafe(16))


@bp.post("/login")
def login():
    data = json_body()
    email = str(data.get("email", "")).strip().lower()
    password = str(data.get("password", ""))

    user = db.session.scalar(db.select(User).where(User.email == email))
    password_ok = check_password_hash(user.password_hash if user else _UNKNOWN_USER_HASH, password)
    if user is None or not password_ok:
        abort(401, "invalid email or password")

    token = issue_token(user)
    response = make_response(jsonify(token=token, token_type="Bearer"))
    response.set_cookie(
        "session",
        token,
        httponly=current_app.config["SESSION_COOKIE_HTTPONLY"],
        secure=current_app.config["SESSION_COOKIE_SECURE"],
        samesite=current_app.config["SESSION_COOKIE_SAMESITE"],
    )
    return response

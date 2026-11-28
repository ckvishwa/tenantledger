from functools import wraps

import jwt
from flask import abort, g, request

from ..extensions import db
from ..models import User
from .tokens import decode_token


def login_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        scheme, _, token = request.headers.get("Authorization", "").partition(" ")
        if scheme.lower() != "bearer" or not token:
            abort(401)
        try:
            claims = decode_token(token)
        except jwt.InvalidTokenError:
            abort(401)

        user = db.session.get(User, int(claims["sub"]))
        if user is None or user.tenant_id != claims.get("tid"):
            abort(401)
        g.user = user
        return view(*args, **kwargs)

    return wrapper


def require_admin():
    if g.user.role != "admin":
        abort(403)

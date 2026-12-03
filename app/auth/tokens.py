import time

import jwt
from flask import current_app

from .jwt_keys import load_key_for_kid, signing_key

ALGORITHM = "RS256"
ISSUER = "tenantledger"


def issue_token(user):
    now = int(time.time())
    claims = {
        "iss": ISSUER,
        "sub": str(user.id),
        "tid": user.tenant_id,
        "iat": now,
        "exp": now + current_app.config["JWT_TTL_SECONDS"],
    }
    headers = {"kid": current_app.config["JWT_KEY_ID"]}
    return jwt.encode(claims, signing_key(), algorithm=ALGORITHM, headers=headers)


def decode_token(token):
    header = jwt.get_unverified_header(token)
    key = load_key_for_kid(header.get("kid"))
    return jwt.decode(
        token,
        key,
        algorithms=[header.get("alg", ALGORITHM)],
        issuer=ISSUER,
        options={"require": ["exp", "iat", "sub", "iss"]},
    )

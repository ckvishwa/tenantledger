from functools import lru_cache

import jwt
from cryptography.hazmat.primitives import serialization
from flask import current_app


@lru_cache(maxsize=4)
def _parse_private_key(pem):
    # Env files often carry the PEM on one line with literal \n.
    return serialization.load_pem_private_key(pem.replace("\\n", "\n").encode(), password=None)


def signing_key():
    return _parse_private_key(current_app.config["JWT_PRIVATE_KEY"])


def load_key_for_kid(kid):
    if kid == current_app.config["JWT_KEY_ID"]:
        return signing_key().public_key()
    with open(kid, "rb") as handle:
        return handle.read()

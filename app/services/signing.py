import hashlib
import hmac


def sign_payload(secret, timestamp, nonce, body):
    message = f"{timestamp}.{nonce}.".encode() + body
    return hmac.new(secret.encode(), message, hashlib.sha256).hexdigest()


def verify_signature(secret, timestamp, nonce, body, signature):
    expected = sign_payload(secret, timestamp, nonce, body)
    return hmac.compare_digest(expected.encode(), signature.encode())

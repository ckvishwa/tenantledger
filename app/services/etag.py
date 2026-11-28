import hashlib


def compute_etag(*parts):
    raw = "|".join(str(part) for part in parts).encode()
    return 'W/"' + hashlib.md5(raw).hexdigest() + '"'

from flask import abort, request


def json_body():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        abort(400, "expected a JSON object")
    return data


def int_field(data, name, required=True, minimum=0):
    value = data.get(name)
    if value is None and not required:
        return None
    if not isinstance(value, int) or isinstance(value, bool) or value < minimum:
        abort(400, f"{name} must be an integer >= {minimum}")
    return value


def str_field(data, name, max_length, required=True):
    value = data.get(name)
    if value is None and not required:
        return None
    if not isinstance(value, str) or not value.strip() or len(value) > max_length:
        abort(400, f"{name} must be a non-empty string of at most {max_length} characters")
    return value.strip()

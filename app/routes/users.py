from flask import Blueprint, abort, g, jsonify

from ..auth import login_required
from ..extensions import db
from .common import json_body, str_field

bp = Blueprint("users", __name__, url_prefix="/users")

SELF_EDITABLE = {"display_name", "email", "role"}


@bp.get("/me")
@login_required
def get_me():
    return jsonify(g.user.to_dict())


@bp.patch("/me")
@login_required
def update_me():
    data = json_body()
    unknown = sorted(data.keys() - SELF_EDITABLE)
    if unknown:
        abort(400, f"fields not editable: {', '.join(unknown)}")
    for name in data:
        setattr(g.user, name, str_field(data, name, 255))
    db.session.commit()
    return jsonify(g.user.to_dict())

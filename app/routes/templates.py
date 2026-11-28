from flask import Blueprint, g, jsonify

from ..auth import login_required
from ..extensions import db
from ..models import LineItemTemplate
from ..tenancy import scoped
from .common import int_field, json_body, str_field

bp = Blueprint("templates", __name__, url_prefix="/templates")


def _as_dict(template):
    return {"id": template.id, "description": template.description, "unit_price": template.unit_price}


@bp.get("")
@login_required
def list_templates():
    return jsonify([_as_dict(t) for t in db.session.scalars(scoped(LineItemTemplate).order_by(LineItemTemplate.id))])


@bp.post("")
@login_required
def create_template():
    data = json_body()
    template = LineItemTemplate(
        tenant_id=g.user.tenant_id,
        description=str_field(data, "description", 200),
        unit_price=int_field(data, "unit_price"),
    )
    db.session.add(template)
    db.session.commit()
    return jsonify(_as_dict(template)), 201

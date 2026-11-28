import secrets

from flask import Blueprint, abort, g, jsonify

from ..auth import login_required, require_admin
from ..extensions import db
from ..models import Webhook
from ..services.webhooks import UnsafeURL, validate_webhook_url
from ..tenancy import get_owned, scoped
from .common import json_body, str_field

bp = Blueprint("webhooks", __name__, url_prefix="/webhooks")


@bp.post("")
@login_required
def register_webhook():
    require_admin()
    url = str_field(json_body(), "url", 500)
    try:
        validate_webhook_url(url)
    except UnsafeURL as exc:
        abort(400, str(exc))

    hook = Webhook(tenant_id=g.user.tenant_id, url=url, secret=secrets.token_hex(32))
    db.session.add(hook)
    db.session.commit()
    # The signing secret is shown once, at registration.
    return jsonify(id=hook.id, url=hook.url, secret=hook.secret), 201


@bp.get("")
@login_required
def list_webhooks():
    hooks = db.session.scalars(scoped(Webhook).order_by(Webhook.id))
    return jsonify([{"id": h.id, "url": h.url, "created_at": h.created_at.isoformat()} for h in hooks])


@bp.delete("/<int:webhook_id>")
@login_required
def delete_webhook(webhook_id):
    require_admin()
    db.session.delete(get_owned(Webhook, webhook_id))
    db.session.commit()
    return "", 204

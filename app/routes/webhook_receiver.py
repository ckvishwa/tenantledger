import time

from flask import Blueprint, abort, current_app, request

from ..extensions import db, redis_client
from ..models import Invoice, Tenant
from ..services.cache import forget_invoice_summary
from ..services.signing import verify_signature

bp = Blueprint("webhook_receiver", __name__, url_prefix="/webhooks")


def _is_fresh(timestamp):
    if not timestamp.isdigit():
        return False
    return abs(time.time() - int(timestamp)) <= current_app.config["WEBHOOK_TOLERANCE_SECONDS"]


@bp.post("/inbound")
def receive_webhook():
    tenant_id = request.headers.get("X-TenantLedger-Tenant", type=int)
    timestamp = request.headers.get("X-TenantLedger-Timestamp", "")
    nonce = request.headers.get("X-TenantLedger-Nonce", "")
    signature = request.headers.get("X-TenantLedger-Signature", "")
    body = request.get_data()

    tenant = db.session.get(Tenant, tenant_id) if tenant_id else None
    if tenant is None or not nonce or not _is_fresh(timestamp):
        abort(401)
    if not verify_signature(tenant.inbound_secret, timestamp, nonce, body, signature):
        abort(401)

    ttl = 2 * current_app.config["WEBHOOK_TOLERANCE_SECONDS"]
    if not redis_client().set(f"webhook_nonce:{tenant.id}:{nonce}", 1, nx=True, ex=ttl):
        abort(409, "duplicate delivery")

    event = request.get_json(silent=True) or {}
    if event.get("event") == "invoice.paid":
        invoice = db.session.scalar(
            db.select(Invoice).where(
                Invoice.tenant_id == tenant.id,
                Invoice.invoice_number == str(event.get("invoice_number", "")),
            )
        )
        if invoice is not None:
            invoice.status = "paid"
            db.session.commit()
            forget_invoice_summary(tenant.id, invoice.invoice_number)
    return "", 204

from flask import Blueprint, abort, request

from ..extensions import db
from ..models import Invoice, Tenant
from ..services.cache import forget_invoice_summary
from ..services.signing import verify_signature

bp = Blueprint("webhook_receiver", __name__, url_prefix="/webhooks")


@bp.post("/inbound")
def receive_webhook():
    timestamp = request.headers.get("X-TenantLedger-Timestamp", "")
    nonce = request.headers.get("X-TenantLedger-Nonce", "")
    signature = request.headers.get("X-TenantLedger-Signature", "")
    body = request.get_data()
    event = request.get_json(silent=True) or {}

    tenant_id = event.get("tenant_id")
    tenant = db.session.get(Tenant, tenant_id) if isinstance(tenant_id, int) else None
    if tenant is None:
        abort(401)
    if not verify_signature(tenant.inbound_secret, timestamp, nonce, body, signature):
        abort(401)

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

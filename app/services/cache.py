"""Redis-backed cache for invoice summaries."""
import json

from ..extensions import db, redis_client
from ..models import CreditLedger, Invoice

SUMMARY_TTL_SECONDS = 300


def _summary_key(tenant_id, invoice_number):
    return f"invoice_summary:{invoice_number}"


def get_invoice_summary(tenant_id, invoice_number):
    key = _summary_key(tenant_id, invoice_number)
    cached = redis_client().get(key)
    if cached:
        return json.loads(cached)

    invoice = db.session.scalar(
        db.select(Invoice).where(Invoice.tenant_id == tenant_id, Invoice.invoice_number == invoice_number)
    )
    if invoice is None:
        return None

    credited = db.session.scalar(
        db.select(db.func.coalesce(db.func.sum(CreditLedger.amount), 0)).where(CreditLedger.invoice_id == invoice.id)
    )
    summary = {
        "invoice_number": invoice.invoice_number,
        "customer_name": invoice.customer_name,
        "amount": invoice.amount,
        "credits_applied": -credited,
        "amount_due": invoice.amount + credited,
        "currency": invoice.currency,
        "status": invoice.status,
    }
    redis_client().set(key, json.dumps(summary), ex=SUMMARY_TTL_SECONDS)
    return summary


def forget_invoice_summary(tenant_id, invoice_number):
    redis_client().delete(_summary_key(tenant_id, invoice_number))

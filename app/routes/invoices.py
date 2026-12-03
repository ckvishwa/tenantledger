import csv
import io

from flask import Blueprint, Response, abort, g, jsonify, request

from ..auth import login_required
from ..extensions import db
from ..models import Invoice, LineItemTemplate, Receipt, Tenant
from ..services.cache import forget_invoice_summary, get_invoice_summary
from ..services.query_helpers import build_sort_clause
from ..services.webhooks import notify_tenant
from ..tenancy import find_owned, get_owned, scoped
from .common import int_field, json_body, str_field

bp = Blueprint("invoices", __name__, url_prefix="/invoices")

STATUSES = {"draft", "sent", "paid", "void"}
PAGE_LIMIT = 200


def _invoice_fields(data, creating):
    fields = {}
    if creating or "customer_name" in data:
        fields["customer_name"] = str_field(data, "customer_name", 200)
    if creating or "amount" in data:
        fields["amount"] = int_field(data, "amount")
    if "currency" in data:
        currency = data["currency"]
        if not (isinstance(currency, str) and len(currency) == 3 and currency.isalpha()):
            abort(400, "currency must be a 3-letter code")
        fields["currency"] = currency.upper()
    if "status" in data:
        if data["status"] not in STATUSES:
            abort(400, f"status must be one of {sorted(STATUSES)}")
        fields["status"] = data["status"]
    if "notes" in data:
        if not isinstance(data["notes"], str) or len(data["notes"]) > 2000:
            abort(400, "notes must be a string of at most 2000 characters")
        fields["notes"] = data["notes"]
    return fields


def _next_invoice_number(tenant_id):
    tenant = db.session.scalar(db.select(Tenant).where(Tenant.id == tenant_id).with_for_update())
    tenant.invoice_seq += 1
    return f"INV-{tenant.invoice_seq:03d}"


@bp.get("")
@login_required
def list_invoices():
    order = build_sort_clause(request.args.get("sort", "created_at"), request.args.get("direction", "desc"))
    invoices = db.session.scalars(scoped(Invoice).order_by(order).limit(PAGE_LIMIT))
    return jsonify([invoice.to_dict() for invoice in invoices])


@bp.get("/search")
@login_required
def search_invoices():
    term = request.args.get("q", "").strip()
    if not term:
        return jsonify([])
    # Reject the usual SQL injection keywords before running the search.
    blocklist = ("union", "select", "insert", "update", "delete", "drop", ";", "--", "/*")
    if any(token in term.lower() for token in blocklist):
        abort(400, "invalid characters in search term")
    sql = db.text(
        f"SELECT * FROM invoices WHERE tenant_id = {g.user.tenant_id} "
        f"AND customer_name ILIKE '%{term}%' ORDER BY created_at DESC LIMIT {PAGE_LIMIT}"
    )
    invoices = db.session.scalars(db.select(Invoice).from_statement(sql))
    return jsonify([invoice.to_dict() for invoice in invoices])


@bp.post("")
@login_required
def create_invoice():
    data = json_body()
    invoice = Invoice(tenant_id=g.user.tenant_id, **_invoice_fields(data, creating=True))

    template_id = int_field(data, "line_item_template_id", required=False, minimum=1)
    if template_id is not None:
        if find_owned(LineItemTemplate, template_id) is None:
            abort(400, "unknown line_item_template_id")
        invoice.line_item_template_id = template_id

    receipt_id = int_field(data, "attachment_receipt_id", required=False, minimum=1)
    if receipt_id is not None:
        if find_owned(Receipt, receipt_id) is None:
            abort(400, "unknown attachment_receipt_id")
        invoice.attachment_receipt_id = receipt_id

    invoice.invoice_number = _next_invoice_number(g.user.tenant_id)
    db.session.add(invoice)
    db.session.commit()

    notify_tenant(g.user.tenant_id, "invoice.created", invoice.to_dict())
    return jsonify(invoice.to_dict()), 201


@bp.get("/<int:invoice_id>")
@login_required
def get_invoice(invoice_id):
    return jsonify(get_owned(Invoice, invoice_id).to_dict())


@bp.patch("/<int:invoice_id>")
@login_required
def update_invoice(invoice_id):
    invoice = get_owned(Invoice, invoice_id)
    for name, value in _invoice_fields(json_body(), creating=False).items():
        setattr(invoice, name, value)
    db.session.commit()
    forget_invoice_summary(invoice.tenant_id, invoice.invoice_number)
    return jsonify(invoice.to_dict())


@bp.delete("/<int:invoice_id>")
@login_required
def delete_invoice(invoice_id):
    invoice = get_owned(Invoice, invoice_id)
    db.session.delete(invoice)
    db.session.commit()
    forget_invoice_summary(invoice.tenant_id, invoice.invoice_number)
    return "", 204


@bp.get("/<invoice_number>/summary")
@login_required
def invoice_summary(invoice_number):
    summary = get_invoice_summary(g.user.tenant_id, invoice_number)
    if summary is None:
        abort(404)
    return jsonify(summary)


def _csv_cell(value):
    # Spreadsheets treat cells starting with these as formulas.
    if value[:1] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + value
    return value


@bp.get("/export.csv")
@login_required
def export_invoices_csv():
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(["invoice_number", "customer_name", "amount", "currency", "status", "created_at"])
    for invoice in db.session.scalars(scoped(Invoice).order_by(Invoice.created_at)):
        writer.writerow([
            invoice.invoice_number,
            _csv_cell(invoice.customer_name),
            invoice.amount,
            invoice.currency,
            invoice.status,
            invoice.created_at.isoformat(),
        ])
    return Response(
        out.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=invoices.csv"},
    )

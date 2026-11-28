from flask import Blueprint, abort, g, jsonify

from ..auth import login_required, require_admin
from ..models import Invoice
from ..services.credits import InsufficientCredit, redeem_credit
from ..tenancy import get_owned
from .common import int_field, json_body

bp = Blueprint("credits", __name__, url_prefix="/credits")


@bp.post("/redeem")
@login_required
def redeem():
    require_admin()
    data = json_body()
    invoice = get_owned(Invoice, int_field(data, "invoice_id", minimum=1))
    amount = int_field(data, "amount", minimum=1)
    if amount > invoice.amount:
        abort(400, "amount exceeds the invoice total")

    try:
        balance, entry = redeem_credit(g.user, invoice, amount)
    except InsufficientCredit:
        abort(409, "insufficient credit")
    return jsonify(ledger_id=entry.id, credit_balance=balance), 201

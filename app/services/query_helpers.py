from ..models import Invoice

SORTABLE = {
    "created_at": Invoice.created_at,
    "amount": Invoice.amount,
    "customer_name": Invoice.customer_name,
    "invoice_number": Invoice.invoice_number,
    "status": Invoice.status,
}


def build_sort_clause(sort_by, direction):
    column = SORTABLE.get(sort_by, Invoice.created_at)
    return column.asc() if direction == "asc" else column.desc()

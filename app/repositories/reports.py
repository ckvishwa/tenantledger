from sqlalchemy import text

from ..extensions import db


def monthly_totals(tenant_id, year):
    sql = text(
        "SELECT invoice_number, amount "
        "FROM invoices "
        "WHERE tenant_id = :tenant_id "
        "AND EXTRACT(YEAR FROM created_at) = :year "
        "ORDER BY created_at"
    )
    rows = db.session.execute(sql, {"tenant_id": tenant_id, "year": year})
    return [dict(row._mapping) for row in rows]

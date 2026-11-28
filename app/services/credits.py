from ..extensions import db
from ..models import CreditLedger, Tenant


class InsufficientCredit(Exception):
    pass


def redeem_credit(user, invoice, amount):
    tenant = db.session.scalar(
        db.select(Tenant)
        .where(Tenant.id == user.tenant_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if tenant.credit_balance < amount:
        db.session.rollback()
        raise InsufficientCredit()

    tenant.credit_balance -= amount
    entry = CreditLedger(tenant_id=tenant.id, invoice_id=invoice.id, amount=-amount, created_by=user.id)
    db.session.add(entry)
    db.session.commit()
    return tenant.credit_balance, entry

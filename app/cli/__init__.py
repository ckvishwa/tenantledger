import secrets

import click
from werkzeug.security import generate_password_hash

from ..extensions import db
from ..models import Tenant, User


def register_commands(app):
    @app.cli.command("init-db")
    def init_db():
        db.create_all()
        click.echo("schema ready")

    @app.cli.command("create-tenant")
    @click.argument("name")
    @click.argument("admin_email")
    @click.password_option()
    def create_tenant(name, admin_email, password):
        tenant = Tenant(name=name, inbound_secret=secrets.token_hex(32))
        admin = User(
            tenant=tenant,
            email=admin_email.strip().lower(),
            password_hash=generate_password_hash(password),
            role="admin",
        )
        db.session.add(admin)
        db.session.commit()
        click.echo(f"tenant {tenant.id} created with admin {admin.email}")

    @app.cli.command("grant-credit")
    @click.argument("tenant_id", type=int)
    @click.argument("amount", type=click.IntRange(min=1))
    def grant_credit(tenant_id, amount):
        tenant = db.session.get(Tenant, tenant_id)
        if tenant is None:
            raise click.ClickException(f"no tenant {tenant_id}")
        tenant.credit_balance += amount
        db.session.commit()
        click.echo(f"tenant {tenant_id} balance is now {tenant.credit_balance}")

from . import auth, credits, invoices, receipts, templates, users, webhook_receiver, webhooks


def register_blueprints(app):
    for module in (auth, invoices, templates, receipts, users, webhooks, webhook_receiver, credits):
        app.register_blueprint(module.bp)

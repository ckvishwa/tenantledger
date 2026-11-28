from flask import abort, g

from .extensions import db


def scoped(model):
    return db.select(model).where(model.tenant_id == g.user.tenant_id)


def find_owned(model, object_id):
    return db.session.scalar(scoped(model).where(model.id == object_id))


def get_owned(model, object_id):
    obj = find_owned(model, object_id)
    if obj is None:
        abort(404)
    return obj

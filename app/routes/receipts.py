import os
import uuid
from pathlib import Path
from urllib.parse import unquote

from flask import Blueprint, abort, current_app, g, jsonify, request, send_from_directory
from werkzeug.utils import secure_filename

from ..auth import login_required
from ..extensions import db
from ..models import Receipt

bp = Blueprint("receipts", __name__, url_prefix="/receipts")

EXTENSIONS = {"application/pdf": ".pdf", "image/png": ".png", "image/jpeg": ".jpg"}


def _tenant_dir(tenant_id):
    return Path(current_app.config["UPLOAD_DIR"]) / str(tenant_id)


@bp.post("")
@login_required
def upload_receipt():
    upload = request.files.get("file")
    if upload is None or not upload.filename:
        abort(400, "file is required")
    extension = EXTENSIONS.get(upload.mimetype)
    if extension is None:
        abort(415, "receipts must be PDF, PNG or JPEG")

    folder = _tenant_dir(g.user.tenant_id)
    folder.mkdir(parents=True, exist_ok=True)
    stored_name = uuid.uuid4().hex + extension
    upload.save(folder / stored_name)

    receipt = Receipt(
        tenant_id=g.user.tenant_id,
        stored_name=stored_name,
        original_name=secure_filename(upload.filename)[:255] or "receipt" + extension,
        content_type=upload.mimetype,
    )
    db.session.add(receipt)
    db.session.commit()
    return jsonify(id=receipt.id, name=receipt.stored_name, original_name=receipt.original_name), 201


@bp.get("/<name>")
@login_required
def download_receipt(name):
    if ".." in name:
        abort(400, "invalid receipt name")
    relative = unquote(name)
    full_path = os.path.join(str(_tenant_dir(g.user.tenant_id)), relative)
    if not os.path.isfile(full_path):
        abort(404)
    directory, filename = os.path.split(full_path)
    return send_from_directory(directory, filename, as_attachment=True)
